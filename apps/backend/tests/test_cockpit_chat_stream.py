"""Tests fuer SSE-Streaming-Chat (POST /api/chat/message/stream).

Strategie
---------
Wir mocken ``anthropic.AsyncAnthropic.messages.stream(...)`` mit einem
``asynccontextmanager``, der eine handgemachte Event-Sequenz liefert. So
testen wir den SSE-Code-Pfad ohne echtes Netz und ohne Anthropic-Key.

Abgedeckt:
* Text-Only-Stream (kein Tool-Call) — SSE-Format korrekt, Events in
  richtiger Reihenfolge, Assistant-Message am Ende in DB.
* Tool-Use-Stream — tool_call_started + tool_call_finished + text_delta
  + done, Tool-Result im naechsten Round konsumiert.
* Rate-Limit → error-Event.
* Tenant-Isolation → fremde conversation_id liefert error-Event.
* Client-Abort (CancelledError) → User-Message + partielle Assistant-
  Message in DB.
"""
from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.core.settings import settings
from app.models.chat_conversation import ChatConversation, ChatMessage
from app.models.organization import Organization
from app.models.user import User
from app.services import cockpit_chat


# ─── Helpers / Stubs (ueberlappen bewusst mit test_cockpit_chat.py, ──
# damit der Stream-Test eigenstaendig lesbar bleibt) ─────────────────


def _org_user_ids(db, onboarded_org):
    user = db.query(User).filter(User.email == onboarded_org["email"]).one()
    org = db.query(Organization).filter(Organization.id == user.org_id).one()
    return org.id, user.id


class _StubAtlasRepo:
    def __init__(self):
        from datetime import date

        from app.atlas.models import (
            Geltungsbereich, Pflicht, PflichtArt, PflichtInhalt, Quelle,
        )

        p1 = Pflicht(
            id="P-051",
            titel="Brandschutz-Aushang",
            kategorie="Arbeitssicherheit",
            quelle=Quelle(
                gesetz="ArbStaettV", paragraph="4",
                link="https://example.test/arbstaettv-4",
                abgerufen=date(2026, 1, 1),
            ),
            geltungsbereich=Geltungsbereich(branche=[]),
            pflicht=PflichtInhalt(
                art=PflichtArt.AUSHANG,
                beschreibung="Aushang Brandschutzordnung jaehrlich.",
                verantwortlich=["inhaber"],
                frequenz="jaehrlich",
            ),
            cross_refs=[],
        )
        self._by_id = {"P-051": p1}

    @property
    def pflichten(self):
        return list(self._by_id.values())

    @property
    def master_pflichten(self):
        return list(self._by_id.values())

    def get(self, pflicht_id):
        return self._by_id.get(pflicht_id)

    def by_kategorie(self, kategorie):
        return [p for p in self._by_id.values() if p.kategorie == kategorie]

    def get_tier(self, pflicht_id):
        return "kern"


def _force_atlas(client, repo=None):
    repo = repo or _StubAtlasRepo()
    client.app.state.atlas_repo = repo
    return repo


# ─── Fake Async Anthropic Stream ─────────────────────────────────────


class _FakeEvent(SimpleNamespace):
    pass


class _FakeStreamCtx:
    """asynccontextmanager-aequivalent: liefert async-iterable + get_final_message()."""

    def __init__(self, events: list, final_message):
        self._events = events
        self._final = final_message

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    def __aiter__(self):
        events = self._events

        async def gen():
            for e in events:
                await asyncio.sleep(0)  # simuliert Network-Yield
                yield e

        return gen()

    async def get_final_message(self):
        return self._final


class _FakeAsyncAnthropic:
    """Spielt eine Sequenz von Stream-Kontexten ab — einer pro round."""

    def __init__(self, stream_ctxs: list[_FakeStreamCtx]):
        self._ctxs = list(stream_ctxs)
        self.calls = []
        outer = self

        class _Messages:
            def stream(self_inner, **kwargs):
                outer.calls.append(kwargs)
                if not outer._ctxs:
                    raise AssertionError(
                        "FakeAsyncAnthropic: keine Stream-Ctxs mehr im Vorrat",
                    )
                return outer._ctxs.pop(0)

        self.messages = _Messages()


def _text_only_stream(text: str):
    """Baut einen Stream-Ctx fuer eine reine Text-Antwort."""
    events = [
        _FakeEvent(
            type="content_block_start",
            index=0,
            content_block=_FakeEvent(type="text", text=""),
        ),
        _FakeEvent(
            type="content_block_delta",
            index=0,
            delta=_FakeEvent(type="text_delta", text=text[: len(text) // 2]),
        ),
        _FakeEvent(
            type="content_block_delta",
            index=0,
            delta=_FakeEvent(type="text_delta", text=text[len(text) // 2 :]),
        ),
        _FakeEvent(
            type="message_delta",
            delta=_FakeEvent(stop_reason="end_turn"),
        ),
        _FakeEvent(type="message_stop"),
    ]
    final = SimpleNamespace(
        stop_reason="end_turn",
        content=[SimpleNamespace(type="text", text=text)],
    )
    return _FakeStreamCtx(events, final)


def _tool_use_stream(call_id: str, tool_name: str, tool_input: dict):
    """Baut einen Stream-Ctx fuer eine Tool-Use-Antwort."""
    raw_json = json.dumps(tool_input)
    events = [
        _FakeEvent(
            type="content_block_start",
            index=0,
            content_block=_FakeEvent(
                type="tool_use", id=call_id, name=tool_name,
            ),
        ),
        _FakeEvent(
            type="content_block_delta",
            index=0,
            delta=_FakeEvent(type="input_json_delta", partial_json=raw_json),
        ),
        _FakeEvent(
            type="message_delta",
            delta=_FakeEvent(stop_reason="tool_use"),
        ),
        _FakeEvent(type="message_stop"),
    ]
    final = SimpleNamespace(
        stop_reason="tool_use",
        content=[
            SimpleNamespace(
                type="tool_use", id=call_id, name=tool_name, input=tool_input,
            ),
        ],
    )
    return _FakeStreamCtx(events, final)


# ─── Helper: SSE parsen ──────────────────────────────────────────────


def _parse_sse(body: str) -> list[dict]:
    """Parst einen SSE-Body in Liste von {event, data}-Dicts."""
    out: list[dict] = []
    for chunk in body.split("\n\n"):
        if not chunk.strip():
            continue
        ev = None
        data = None
        for line in chunk.splitlines():
            if line.startswith("event:"):
                ev = line[len("event:"):].strip()
            elif line.startswith("data:"):
                data = line[len("data:"):].strip()
        if ev is not None and data is not None:
            out.append({"event": ev, "data": json.loads(data)})
    return out


# ─── Service-Level: stream_chat_turn (kein HTTP) ─────────────────────


class TestStreamServiceLevel:
    @pytest.mark.asyncio
    async def test_text_only_stream_persistiert_assistant(
        self, db_session, onboarded_org,
    ):
        org_id, user_id = _org_user_ids(db_session, onboarded_org)
        fake = _FakeAsyncAnthropic([_text_only_stream("Hallo Welt!")])

        events = []
        async for ev in cockpit_chat.stream_chat_turn(
            db=db_session,
            org_id=org_id,
            user_id=user_id,
            atlas_repo=_StubAtlasRepo(),
            user_message="Hi",
            client=fake,
        ):
            events.append(ev)

        types = [e["type"] for e in events]
        assert types[0] == "conversation_started"
        assert "text_delta" in types
        assert types[-1] == "done"

        # Texte gesammelt
        deltas = "".join(e["delta"] for e in events if e["type"] == "text_delta")
        assert deltas == "Hallo Welt!"

        done = events[-1]
        assert done["total_text"] == "Hallo Welt!"

        # DB: User + Assistant Message persistiert
        msgs = db_session.query(ChatMessage).all()
        assert len(msgs) == 2
        roles = sorted(m.role for m in msgs)
        assert roles == ["assistant", "user"]
        assistant = [m for m in msgs if m.role == "assistant"][0]
        assert assistant.content == "Hallo Welt!"

    @pytest.mark.asyncio
    async def test_tool_use_loop_emits_tool_events(
        self, db_session, onboarded_org,
    ):
        org_id, user_id = _org_user_ids(db_session, onboarded_org)
        fake = _FakeAsyncAnthropic([
            # Round 1: Modell ruft get_pflicht_detail
            _tool_use_stream("tu_1", "get_pflicht_detail", {"pflicht_id": "P-051"}),
            # Round 2: Text-Antwort
            _text_only_stream("P-051 ist ArbStaettV §4."),
        ])

        events = []
        async for ev in cockpit_chat.stream_chat_turn(
            db=db_session,
            org_id=org_id,
            user_id=user_id,
            atlas_repo=_StubAtlasRepo(),
            user_message="Was zu Brandschutz?",
            client=fake,
        ):
            events.append(ev)

        types = [e["type"] for e in events]
        # Erwartete Reihenfolge: started, (evtl. tool_call_started Init,)
        # tool_call_started mit input, tool_call_finished, text_delta..., done
        assert types[0] == "conversation_started"
        assert "tool_call_started" in types
        assert "tool_call_finished" in types
        assert types[-1] == "done"

        # Tool-Call-Records im done-Event
        done = events[-1]
        assert len(done["tool_calls"]) == 1
        assert done["tool_calls"][0]["tool"] == "get_pflicht_detail"

        # Assistant-Message in DB enthaelt finalen Text
        assistant = (
            db_session.query(ChatMessage)
            .filter_by(role="assistant").one()
        )
        assert "ArbStaettV" in assistant.content

    @pytest.mark.asyncio
    async def test_rate_limit_liefert_error_event(
        self, db_session, onboarded_org, monkeypatch,
    ):
        org_id, user_id = _org_user_ids(db_session, onboarded_org)
        monkeypatch.setattr(
            "app.repositories.chat_repository.count_user_messages_since",
            lambda db, oid, since: cockpit_chat.RATE_LIMIT_MAX_PER_HOUR,
        )
        fake = _FakeAsyncAnthropic([])  # darf nie aufgerufen werden

        events = []
        async for ev in cockpit_chat.stream_chat_turn(
            db=db_session,
            org_id=org_id,
            user_id=user_id,
            atlas_repo=_StubAtlasRepo(),
            user_message="Test",
            client=fake,
        ):
            events.append(ev)

        assert len(events) == 1
        assert events[0]["type"] == "error"
        assert "Limit" in events[0]["detail"]
        # KEINE User-Message persistiert (Rate-Limit greift vor Persist)
        assert db_session.query(ChatMessage).count() == 0

    @pytest.mark.asyncio
    async def test_fremde_conversation_id_liefert_error(
        self, db_session, onboarded_org,
    ):
        org_id, user_id = _org_user_ids(db_session, onboarded_org)
        fake = _FakeAsyncAnthropic([])

        events = []
        async for ev in cockpit_chat.stream_chat_turn(
            db=db_session,
            org_id=org_id,
            user_id=user_id,
            atlas_repo=_StubAtlasRepo(),
            user_message="Frage",
            conversation_id=999999,
            client=fake,
        ):
            events.append(ev)

        assert events[-1]["type"] == "error"
        assert "nicht gefunden" in events[-1]["detail"]

    @pytest.mark.asyncio
    async def test_abort_persistiert_user_msg_und_partial(
        self, db_session, onboarded_org,
    ):
        """Client disconnected mid-stream → User-Message ist da, Assistant-
        Message wurde mit dem bis-dahin gesammelten Text + '(Stream
        abgebrochen)'-Marker geschrieben."""
        org_id, user_id = _org_user_ids(db_session, onboarded_org)
        fake = _FakeAsyncAnthropic([_text_only_stream("teilweise antwort")])

        agen = cockpit_chat.stream_chat_turn(
            db=db_session,
            org_id=org_id,
            user_id=user_id,
            atlas_repo=_StubAtlasRepo(),
            user_message="Frage",
            client=fake,
        )

        # 2 Events konsumieren (conversation_started + erstes text_delta)
        ev1 = await agen.__anext__()
        assert ev1["type"] == "conversation_started"
        ev2 = await agen.__anext__()
        assert ev2["type"] == "text_delta"

        # Jetzt abort simulieren — generator.aclose() loest CancelledError im Yield aus
        await agen.aclose()

        # User-Message muss persistiert sein (synchron vor Stream-Start commited)
        user_msgs = db_session.query(ChatMessage).filter_by(role="user").all()
        assert len(user_msgs) == 1
        assert user_msgs[0].content == "Frage"

        # Assistant-Message: partiell + Abbruch-Marker
        assistant_msgs = (
            db_session.query(ChatMessage).filter_by(role="assistant").all()
        )
        assert len(assistant_msgs) == 1
        assert "Stream abgebrochen" in assistant_msgs[0].content


# ─── API-Level: HTTP-Endpoint /api/chat/message/stream ───────────────


class TestStreamApi:
    def test_sse_endpoint_text_only(
        self, client, db_session, onboarded_org, monkeypatch,
    ):
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        _force_atlas(client)

        fake = _FakeAsyncAnthropic([_text_only_stream("Antwort")])
        with patch(
            "app.services.cockpit_chat._require_async_anthropic_client",
            return_value=fake,
        ):
            r = client.post(
                "/api/chat/message/stream",
                json={"message": "Frage"},
            )
        assert r.status_code == 200, r.text
        assert r.headers["content-type"].startswith("text/event-stream")
        assert r.headers.get("cache-control") == "no-cache"
        assert r.headers.get("x-accel-buffering") == "no"

        parsed = _parse_sse(r.text)
        types = [p["event"] for p in parsed]
        assert types[0] == "conversation_started"
        assert "text_delta" in types
        assert types[-1] == "done"

        # SSE-Format-Check: "event: <name>\ndata: {...}\n\n"
        assert "event: conversation_started" in r.text
        assert "\n\n" in r.text

    def test_sse_endpoint_tenant_isolation(
        self,
        client,
        db_session,
        onboarded_org,
        second_org_client,
        monkeypatch,
    ):
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        _force_atlas(client)
        _force_atlas(second_org_client)

        # Zweite Org erstellt Conversation via NICHT-Stream-Endpoint
        from tests.test_cockpit_chat import (
            _FakeAnthropic, _FakeBlock, _FakeResponse,
        )
        sync_fake = _FakeAnthropic([
            _FakeResponse(
                content=[_FakeBlock(type="text", text="Org2")],
                stop_reason="end_turn",
            ),
        ])
        with patch(
            "app.services.cockpit_chat._require_anthropic_client",
            return_value=sync_fake,
        ):
            r_other = second_org_client.post(
                "/api/chat/message", json={"message": "Org2 Frage"},
            )
        assert r_other.status_code == 200
        other_conv = r_other.json()["conversation_id"]

        # Org-1 versucht Stream auf fremder conv_id
        fake = _FakeAsyncAnthropic([])
        with patch(
            "app.services.cockpit_chat._require_async_anthropic_client",
            return_value=fake,
        ):
            r = client.post(
                "/api/chat/message/stream",
                json={
                    "message": "Spaeh",
                    "conversation_id": other_conv,
                },
            )
        assert r.status_code == 200  # SSE-Status, Error im Stream
        parsed = _parse_sse(r.text)
        assert parsed[-1]["event"] == "error"
        assert "nicht gefunden" in parsed[-1]["data"]["detail"]

    def test_sse_endpoint_role_gate(
        self, client, db_session, onboarded_org, monkeypatch,
    ):
        """Pflegekraft darf SSE-Endpoint nicht nutzen → 403."""
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        _force_atlas(client)

        user = (
            db_session.query(User)
            .filter(User.email == onboarded_org["email"]).one()
        )
        user.role = "pflegekraft"
        db_session.commit()
        r_login = client.post(
            "/auth/login",
            json={
                "email": onboarded_org["email"],
                "password": "verysecret123",
            },
        )
        assert r_login.status_code == 200

        r = client.post(
            "/api/chat/message/stream", json={"message": "x"},
        )
        assert r.status_code == 403
