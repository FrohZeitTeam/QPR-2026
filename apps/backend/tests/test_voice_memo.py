"""Tests fuer Voice-Memo-Endpoints (Issue #274).

Deckt:
  - POST /api/voice-memo/transcribe mit gemocktem Whisper-Service
  - 503 wenn weder OPENAI_API_KEY noch ANTHROPIC_API_KEY gesetzt
  - 415 bei nicht unterstuetztem MIME-Typ
  - 413 bei zu grossem Upload
  - 429 bei Rate-Limit (20/h pro Org)
  - POST /api/voice-memo/attach speichert Memo + haengt an org_pflicht_status.notiz
  - Erst-Anhang legt OrgPflichtStatus an
  - Folge-Anhang appendiert Bullet
  - Tenant-Isolation: Org B sieht/aendert Memos von Org A nicht
  - Role-Gate: Nicht-Inhaber/QMB darf kein transcribe/attach
"""
from __future__ import annotations

import io

import pytest

from app.core.settings import settings
from app.models.org_pflicht_status import OrgPflichtStatus
from app.models.voice_memo import VoiceMemo
from app.services import voice_memo_service


# ── Helpers ────────────────────────────────────────────────────────────────


@pytest.fixture()
def whisper_stub(monkeypatch):
    """Mockt den Whisper-Service so, dass keine echten HTTP-Calls passieren.

    Setzt zusaetzlich einen Dummy-OpenAI-Key, damit is_enabled() True liefert
    und der Service-Pfad ueber den primaeren Branch laeuft.
    """
    monkeypatch.setattr(settings, "openai_api_key", "sk-test-stub", raising=False)
    monkeypatch.setattr(settings, "anthropic_api_key", "", raising=False)

    calls = {"count": 0, "last_bytes": None, "last_mime": None}

    def _fake_transcribe(audio_bytes: bytes, content_type: str):
        calls["count"] += 1
        calls["last_bytes"] = audio_bytes
        calls["last_mime"] = content_type
        return voice_memo_service.TranscriptionResult(
            text="Heute MD-Vorbesprechung gemacht, Hygienestandards noch offen.",
            engine="whisper",
        )

    monkeypatch.setattr(voice_memo_service, "transcribe", _fake_transcribe)
    return calls


def _audio_bytes(size: int = 1024) -> bytes:
    """Simulierte audio/webm-Bytes (Inhalt egal, da gemockt)."""
    return b"WEBM" + b"\x00" * (size - 4)


def _upload_audio(client, *, mime="audio/webm", data=None):
    if data is None:
        data = _audio_bytes()
    return client.post(
        "/api/voice-memo/transcribe",
        files={"audio": ("memo.webm", io.BytesIO(data), mime)},
    )


# ── Transcribe ─────────────────────────────────────────────────────────────


def test_transcribe_503_when_no_keys(client, onboarded_org, monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", "", raising=False)
    monkeypatch.setattr(settings, "anthropic_api_key", "", raising=False)
    response = _upload_audio(client)
    assert response.status_code == 503
    assert "OPENAI_API_KEY" in response.json()["detail"]


def test_transcribe_415_unsupported_mime(client, onboarded_org, whisper_stub):
    response = _upload_audio(client, mime="audio/mpeg")
    assert response.status_code == 415
    assert whisper_stub["count"] == 0


def test_transcribe_413_too_large(client, onboarded_org, whisper_stub, monkeypatch):
    monkeypatch.setattr(settings, "voice_memo_max_bytes", 4096, raising=False)
    response = _upload_audio(client, data=_audio_bytes(8192))
    assert response.status_code == 413
    assert whisper_stub["count"] == 0


def test_transcribe_400_empty_upload(client, onboarded_org, whisper_stub):
    response = _upload_audio(client, data=b"")
    assert response.status_code == 400


def test_transcribe_success(client, onboarded_org, whisper_stub):
    response = _upload_audio(client)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["engine"] == "whisper"
    assert "MD-Vorbesprechung" in body["transcript"]
    assert whisper_stub["count"] == 1
    assert whisper_stub["last_mime"] == "audio/webm"


def test_transcribe_accepts_audio_ogg(client, onboarded_org, whisper_stub):
    response = _upload_audio(client, mime="audio/ogg")
    assert response.status_code == 200
    assert whisper_stub["last_mime"] == "audio/ogg"


def test_transcribe_accepts_codecs_suffix(client, onboarded_org, whisper_stub):
    response = _upload_audio(client, mime="audio/webm;codecs=opus")
    assert response.status_code == 200
    # Codec-Suffix wird im Service abgeschnitten
    assert whisper_stub["last_mime"] == "audio/webm"


def test_transcribe_rate_limit_per_org(
    client, onboarded_org, whisper_stub, db_session, monkeypatch,
):
    """20 Memos in der letzten Stunde -> 429 bei der 21sten Transkription."""
    monkeypatch.setattr(settings, "voice_memo_rate_per_hour", 3, raising=False)

    # Erst 3 Memos via attach-Endpoint anlegen — die zaehlen als "in last hour"
    for i in range(3):
        r = client.post("/api/voice-memo/attach", json={
            "pflicht_id": f"p_{i}",
            "transcript_text": f"memo {i}",
        })
        assert r.status_code == 201, r.text

    # Naechster transcribe-Aufruf muss 429 liefern
    response = _upload_audio(client)
    assert response.status_code == 429
    assert "pro Stunde" in response.json()["detail"]


# ── Attach ─────────────────────────────────────────────────────────────────


def test_attach_creates_memo_and_status(client, onboarded_org, db_session):
    response = client.post("/api/voice-memo/attach", json={
        "pflicht_id": "qm.hygiene.001",
        "transcript_text": "Vorbesprechung MD heute durchgefuehrt.",
    })
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["pflicht_id"] == "qm.hygiene.001"
    assert body["transcript"] == "Vorbesprechung MD heute durchgefuehrt."
    assert body["created_by"] is not None

    # OrgPflichtStatus muss angelegt sein und die Notiz enthalten
    status_row = db_session.query(OrgPflichtStatus).filter_by(
        pflicht_id="qm.hygiene.001",
    ).one()
    assert "Vorbesprechung MD heute" in (status_row.notiz or "")
    assert "[Sprachnotiz" in (status_row.notiz or "")
    assert status_row.status == "klaerung-noetig"
    assert status_row.status_quelle == "manuell"


def test_attach_appends_to_existing_notiz(client, onboarded_org, db_session):
    # 1. Notiz
    r1 = client.post("/api/voice-memo/attach", json={
        "pflicht_id": "qm.hygiene.001",
        "transcript_text": "Erste Notiz.",
    })
    assert r1.status_code == 201
    # 2. Notiz
    r2 = client.post("/api/voice-memo/attach", json={
        "pflicht_id": "qm.hygiene.001",
        "transcript_text": "Zweite Notiz.",
    })
    assert r2.status_code == 201

    status_row = db_session.query(OrgPflichtStatus).filter_by(
        pflicht_id="qm.hygiene.001",
    ).one()
    assert "Erste Notiz" in status_row.notiz
    assert "Zweite Notiz" in status_row.notiz
    # Zwei Bullets, also zwei "[Sprachnotiz"-Tokens
    assert status_row.notiz.count("[Sprachnotiz") == 2

    memos = db_session.query(VoiceMemo).filter_by(
        pflicht_id="qm.hygiene.001",
    ).all()
    assert len(memos) == 2


def test_attach_rejects_empty_inputs(client, onboarded_org):
    r = client.post("/api/voice-memo/attach", json={
        "pflicht_id": "   ",
        "transcript_text": "ok",
    })
    # Pydantic faengt min_length=1 ab -> 422
    assert r.status_code == 422


def test_attach_stores_optional_audio_url(client, onboarded_org, db_session):
    r = client.post("/api/voice-memo/attach", json={
        "pflicht_id": "qm.x",
        "transcript_text": "Mit Audio.",
        "audio_url_optional": "/storage/voice/abc.webm",
    })
    assert r.status_code == 201
    memo = db_session.query(VoiceMemo).filter_by(pflicht_id="qm.x").one()
    assert memo.audio_path == "/storage/voice/abc.webm"


# ── List ───────────────────────────────────────────────────────────────────


def test_list_returns_only_own_org_memos(client, onboarded_org, second_org_client):
    # Org A legt ein Memo an
    r = client.post("/api/voice-memo/attach", json={
        "pflicht_id": "qm.hygiene.001",
        "transcript_text": "Org-A-Notiz",
    })
    assert r.status_code == 201

    # Org B fragt Liste fuer dieselbe pflicht_id -> leer
    r_b = second_org_client.get(
        "/api/voice-memo/list", params={"pflicht_id": "qm.hygiene.001"},
    )
    assert r_b.status_code == 200
    assert r_b.json() == []

    # Org A sieht ihr eigenes Memo
    r_a = client.get(
        "/api/voice-memo/list", params={"pflicht_id": "qm.hygiene.001"},
    )
    assert r_a.status_code == 200
    assert len(r_a.json()) == 1
    assert r_a.json()[0]["transcript"] == "Org-A-Notiz"


def test_list_requires_pflicht_id(client, onboarded_org):
    r = client.get("/api/voice-memo/list", params={"pflicht_id": "   "})
    assert r.status_code == 422


# ── Tenant-Isolation auf attach ────────────────────────────────────────────


def test_attach_tenant_isolated_status(
    client, onboarded_org, second_org_client, db_session,
):
    # Org A: Status anlegen via attach
    r_a = client.post("/api/voice-memo/attach", json={
        "pflicht_id": "qm.hygiene.001",
        "transcript_text": "Org A Inhalt",
    })
    assert r_a.status_code == 201

    # Org B: separate Status-Zeile fuer dieselbe pflicht_id
    r_b = second_org_client.post("/api/voice-memo/attach", json={
        "pflicht_id": "qm.hygiene.001",
        "transcript_text": "Org B Inhalt",
    })
    assert r_b.status_code == 201

    rows = db_session.query(OrgPflichtStatus).filter_by(
        pflicht_id="qm.hygiene.001",
    ).all()
    assert len(rows) == 2
    notes = {r.notiz for r in rows}
    assert any("Org A Inhalt" in (n or "") for n in notes)
    assert any("Org B Inhalt" in (n or "") for n in notes)


# ── Role-Gate ──────────────────────────────────────────────────────────────


def _make_pflegekraft_user(client, db_session):
    """Erzeugt einen 'pflegekraft'-User in der Test-Org (role-Gate-Tests)."""
    from datetime import datetime
    from app.core.security import hash_password
    from app.models.user import User

    u = User(
        email="ma@muster.de",
        password_hash=hash_password("verysecret123"),
        first_name="Pflegekraft",
        last_name="X",
        role="pflegekraft",
        org_id=1,
        is_active=True,
        verified_email_at=datetime.utcnow(),
    )
    db_session.add(u)
    db_session.commit()


def test_attach_forbidden_for_non_inhaber_qmb(
    client, onboarded_org, db_session,
):
    _make_pflegekraft_user(client, db_session)
    # Login als Mitarbeiter -> ueberschreibt Cookie
    r = client.post("/auth/login", json={
        "email": "ma@muster.de",
        "password": "verysecret123",
    })
    assert r.status_code == 200

    r = client.post("/api/voice-memo/attach", json={
        "pflicht_id": "qm.h.001",
        "transcript_text": "darf nicht",
    })
    assert r.status_code == 403


def test_transcribe_forbidden_for_non_inhaber_qmb(
    client, onboarded_org, db_session, whisper_stub,
):
    _make_pflegekraft_user(client, db_session)
    r = client.post("/auth/login", json={
        "email": "ma@muster.de",
        "password": "verysecret123",
    })
    assert r.status_code == 200

    r = _upload_audio(client)
    assert r.status_code == 403


# ── normalize_mime Service-Unit-Tests ──────────────────────────────────────


def test_normalize_mime_allowlist():
    assert voice_memo_service.normalize_mime("audio/webm") == "audio/webm"
    assert voice_memo_service.normalize_mime("audio/ogg") == "audio/ogg"
    assert voice_memo_service.normalize_mime("audio/webm;codecs=opus") == "audio/webm"
    assert voice_memo_service.normalize_mime("AUDIO/OGG") == "audio/ogg"
    assert voice_memo_service.normalize_mime("audio/mpeg") is None
    assert voice_memo_service.normalize_mime(None) is None
    assert voice_memo_service.normalize_mime("") is None


def test_anthropic_only_returns_engine_stub(monkeypatch):
    """Regression #274: Anthropic-Fallback hat keinen echten STT-Call und
    MUSS daher engine='stub' liefern — NICHT 'anthropic-fallback'. Sonst
    glauben Frontend/Tests faelschlich, das Audio sei transkribiert worden.
    """
    monkeypatch.setattr(settings, "openai_api_key", "", raising=False)
    monkeypatch.setattr(settings, "anthropic_api_key", "sk-ant-x", raising=False)
    result = voice_memo_service.transcribe(b"dummy-audio-bytes", "audio/webm")
    assert result.engine == "stub"
    # Stub-Text muss klar als nicht-transkribiert erkennbar sein
    assert "nicht automatisch transkribiert" in result.text


def test_is_enabled_reflects_keys(monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", "", raising=False)
    monkeypatch.setattr(settings, "anthropic_api_key", "", raising=False)
    assert voice_memo_service.is_enabled() is False
    monkeypatch.setattr(settings, "openai_api_key", "sk-x", raising=False)
    assert voice_memo_service.is_enabled() is True
    monkeypatch.setattr(settings, "openai_api_key", "", raising=False)
    monkeypatch.setattr(settings, "anthropic_api_key", "sk-ant", raising=False)
    assert voice_memo_service.is_enabled() is True
