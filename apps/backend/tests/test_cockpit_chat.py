"""Tests fuer Conversational-Q&A-Chat mit Anthropic-Tool-Use (Issue #255).

Strategie
---------
Wir mocken den Anthropic-Client komplett (kein Netz, kein echter Key).
Stattdessen liefert ein ``FakeAnthropic``-Client eine vorprogrammierte
Antwort-Sequenz: erst ein tool_use-Block (Modell ruft Tool), dann nach
Tool-Result eine end_turn-Antwort mit Text.

Damit testen wir:
* den Tool-Use-Loop (mehrere Runden, korrekte Re-Injection des
  tool_result-Blocks),
* die Tool-Implementierungen (mit echtem Atlas-Repo, falls verfuegbar —
  sonst mit Stub),
* die Persistenz in chat_conversations/chat_messages,
* Tenant-Isolation (fremde Conversation-ID → 404),
* Role-Gate (POST/GET nur fuer inhaber|qmb),
* Rate-Limit (101. Message → 429),
* 503 wenn Atlas-Repo fehlt oder ANTHROPIC_API_KEY leer.
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.core.settings import settings
from app.models.chat_conversation import ChatConversation, ChatMessage
from app.models.organization import Organization
from app.models.user import User
from app.services import cockpit_chat


ATLAS_PATH = Path(__file__).resolve().parent.parent / "atlas"
HAS_ATLAS = (ATLAS_PATH / "pflichten" / "_schema.json").exists()


# ─── Helpers ────────────────────────────────────────────────────────────────


def _org_user_ids(db, onboarded_org):
    user = db.query(User).filter(User.email == onboarded_org["email"]).one()
    org = db.query(Organization).filter(Organization.id == user.org_id).one()
    return org.id, user.id


class _StubAtlasRepo:
    """Minimaler Atlas-Repo-Stub fuer Service-Tests ohne echten Snapshot."""

    def __init__(self):
        # Wir bauen eine winzige Pflicht-Population mit den Feldern, die
        # die Tools tatsaechlich auslesen.
        from app.atlas.models import (
            Geltungsbereich, Pflicht, PflichtArt, PflichtInhalt, Quelle,
        )
        from datetime import date

        p1 = Pflicht(
            id="P-051",
            titel="Brandschutz-Aushang",
            kategorie="Arbeitssicherheit",
            quelle=Quelle(
                gesetz="ArbStaettV",
                paragraph="4",
                link="https://example.test/arbstaettv-4",
                abgerufen=date(2026, 1, 1),
            ),
            # Leere branche → "alle Branchen" (Filter ueberspringt branche-Check)
            geltungsbereich=Geltungsbereich(branche=[]),
            pflicht=PflichtInhalt(
                art=PflichtArt.AUSHANG,
                beschreibung="Aushang Brandschutzordnung jaehrlich.",
                verantwortlich=["inhaber"],
                frequenz="jaehrlich",
            ),
            cross_refs=[],
        )
        p2 = Pflicht(
            id="P-100",
            titel="Hygieneplan",
            kategorie="Hygiene",
            quelle=Quelle(
                gesetz="IfSG",
                paragraph="36",
                link="https://example.test/ifsg-36",
                abgerufen=date(2026, 1, 1),
            ),
            # Leere branche → "alle Branchen" (Filter ueberspringt branche-Check)
            geltungsbereich=Geltungsbereich(branche=[]),
            pflicht=PflichtInhalt(
                art=PflichtArt.DOKUMENTATION,
                beschreibung="Hygieneplan erstellen und vorhalten.",
                verantwortlich=["qmb"],
                frequenz="jaehrlich",
            ),
            cross_refs=[],
        )
        self._by_id = {"P-051": p1, "P-100": p2}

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
        return "kern" if pflicht_id == "P-051" else "ergaenzend"


def _force_atlas(client, repo=None):
    """Setzt app.state.atlas_repo auf den Stub (oder echten Atlas wenn da)."""
    if repo is None:
        if HAS_ATLAS:
            from app.atlas import load_atlas
            repo = load_atlas(strict=False)
        else:
            repo = _StubAtlasRepo()
    client.app.state.atlas_repo = repo
    return repo


def _force_no_atlas(client):
    client.app.state.atlas_repo = None


# ─── Fake Anthropic Client ──────────────────────────────────────────────────


class _FakeBlock:
    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)


class _FakeResponse:
    def __init__(self, content, stop_reason="end_turn"):
        self.content = content
        self.stop_reason = stop_reason


class _FakeAnthropic:
    """Spielt eine Antwort-Sequenz ab. Jeder Call von client.messages.create
    konsumiert ein Element aus ``responses`` (FIFO).
    """

    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

        outer = self

        class _Messages:
            def create(self_inner, **kwargs):
                outer.calls.append(kwargs)
                if not outer._responses:
                    raise AssertionError("FakeAnthropic: keine Response mehr im Vorrat")
                return outer._responses.pop(0)

        self.messages = _Messages()


# ─── Service-Level: Tool-Implementierungen ─────────────────────────────────


class TestChatServiceTools:
    def test_get_atlas_pflichten_filter_brandschutz(self, db_session, onboarded_org):
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=_StubAtlasRepo(),
        )
        result = svc.run_tool("get_atlas_pflichten", {"filter": "brand"})
        # Mindestens P-051 (Brandschutz) sollte gefunden werden — abhaengig
        # vom Filter (wird der Atlas-Repo nichts zurueck, ist die Liste leer,
        # aber das Tool-Result-Schema bleibt valide).
        assert "items" in result
        assert result.get("total", 0) >= 1
        assert any("brand" in (it["titel"] + it["kategorie"]).lower()
                   for it in result["items"])

    def test_get_pflicht_detail_unbekannte_id(self, db_session, onboarded_org):
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=_StubAtlasRepo(),
        )
        result = svc.run_tool("get_pflicht_detail", {"pflicht_id": "P-XXX"})
        assert "error" in result

    def test_get_pflicht_detail_findet_p051(self, db_session, onboarded_org):
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=_StubAtlasRepo(),
        )
        result = svc.run_tool("get_pflicht_detail", {"pflicht_id": "P-051"})
        assert result["id"] == "P-051"
        assert result["quelle"]["gesetz"] == "ArbStaettV"

    def test_org_id_aus_input_wird_ignoriert(self, db_session, onboarded_org):
        """Selbst wenn das Modell eine fremde org_id im Input setzt, wird
        sie ignoriert — die Service-Instanz haelt die einzig wahre Org."""
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=_StubAtlasRepo(),
        )
        # Versuch: anderen org_id-Wert mitgeben
        svc.run_tool("get_org_profil", {"org_id": 9999})
        # Service-Record dokumentiert, dass org_id NICHT im input liegt:
        last = svc.tool_records[-1]
        assert "org_id" not in last["input"]

    def test_unbekanntes_tool_liefert_error(self, db_session, onboarded_org):
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=_StubAtlasRepo(),
        )
        result = svc.run_tool("evil_tool", {})
        assert "error" in result

    def test_pflicht_detail_with_string_date(self, db_session, onboarded_org):
        """REGRESSIONS-Test fuer Chat-Detail-isoformat-Crash.

        Atlas-YAMLs liefern ``erste_faelligkeit`` haeufig als Freitext
        (z.B. ``"binnen 72 Stunden"`` oder ``"vor erstmaligem Einsatz"``).
        Der Tool-Handler darf darauf NICHT mehr ``.isoformat()`` aufrufen
        — sonst crashed der Chat in Produktion mit AttributeError, was wir
        bei P-051/Brandschutz-Aushang real gesehen haben.
        """
        from datetime import date as _date

        from app.atlas.models import (
            Geltungsbereich, Pflicht, PflichtArt, PflichtInhalt, Quelle,
        )

        p_str = Pflicht(
            id="P-STR",
            titel="Pflicht mit String-Datum",
            kategorie="Hygiene",
            quelle=Quelle(
                gesetz="IfSG",
                paragraph="6",
                link="https://example.test/ifsg-6",
                abgerufen=_date(2026, 1, 1),
            ),
            geltungsbereich=Geltungsbereich(branche=[]),
            pflicht=PflichtInhalt(
                art=PflichtArt.MELDUNG,
                beschreibung="Meldung infektioeser Erkrankungen.",
                verantwortlich=["qmb"],
                frequenz="anlassbezogen",
                # ⚠️ String statt date — Atlas-Schema erlaubt das.
                erste_faelligkeit="binnen 72 Stunden",
            ),
            cross_refs=[],
        )

        repo = _StubAtlasRepo()
        repo._by_id["P-STR"] = p_str  # noqa: SLF001 — Test-Patching

        org_id, _ = _org_user_ids(db_session, onboarded_org)
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=repo,
        )
        # Vor dem Fix: AttributeError → in run_tool als {"error": ...} gefangen.
        # Nach dem Fix: erfolgreicher Detail-Block, String passiert durch.
        result = svc.run_tool("get_pflicht_detail", {"pflicht_id": "P-STR"})
        assert "error" not in result, f"Crashed mit: {result.get('error')}"
        assert result["id"] == "P-STR"
        assert result["pflicht"]["erste_faelligkeit"] == "binnen 72 Stunden"

    def test_pflicht_detail_includes_inferenz_and_recherche(
        self, db_session, onboarded_org,
    ):
        """Detail-Tool muss inferenz (kompakt), recherche_notiz,
        entwurf_disclaimer, md_qpr_aspekt, cross_refs (resolved mit Titel),
        aufbewahrung_jahre, sanktion (komplett), verantwortlich und frequenz
        zurueckliefern — damit die KI WARUM/WIE/WO-Fragen beantworten kann
        und die Atlas-Entwurf-Disclaimer-Pflicht eingehalten wird."""
        from datetime import date as _date

        from app.atlas.models import (
            Geltungsbereich, InferenzRegel, Pflicht, PflichtArt,
            PflichtInhalt, Quelle,
        )

        p_rich = Pflicht(
            id="P-RICH",
            titel="Reiche Pflicht",
            kategorie="Arbeitsschutz",
            quelle=Quelle(
                gesetz="GefStoffV",
                paragraph="§ 6",
                link="https://example.test/gefstoffv-6",
                abgerufen=_date(2026, 1, 1),
            ),
            geltungsbereich=Geltungsbereich(branche=["pflege-ambulant"]),
            pflicht=PflichtInhalt(
                art=PflichtArt.BESTELLUNG,
                beschreibung="Fachkundige Person fuer Gefahrstoffe benennen.",
                verantwortlich=["inhaber", "pdl"],
                frequenz="anlassbezogen",
                erste_faelligkeit="vor erstmaligem Einsatz",
                nachweis={"typ": "bestellung", "aufbewahrung_jahre": 10},
            ),
            inferenz=[
                InferenzRegel(
                    wenn={"branche": {"in": ["pflege-ambulant"]}},
                    dann={
                        "status_vorschlag": "erforderlich",
                        "begruendung": "GefStoffV § 6 greift ab erstem MA.",
                        "next_steps": ["Pflichtenuebertragung aufsetzen"],
                    },
                ),
            ],
            cross_refs=["P-051"],
            # extras (model_extra) via model_config extra="allow":
            tags=["gefahrstoffe", "rolle"],
            sanktion={
                "ordnungswidrigkeit": True,
                "geldbusse_bis_eur": None,
                "freiheitsstrafe_bis_jahre": None,
                "rechtsgrundlage": "GefStoffV § 22 i.V.m. ChemG § 26",
            },
            recherche_notiz=(
                "Recherche ohne Live-Web-Tools — Quellen manuell verifizieren "
                "vor Atlas-Reife review."
            ),
            md_qpr_aspekt={
                "betrifft": ["leitung"],
                "pruefteil": ["7.2"],
            },
        )

        repo = _StubAtlasRepo()
        repo._by_id["P-RICH"] = p_rich  # noqa: SLF001

        org_id, _ = _org_user_ids(db_session, onboarded_org)
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=repo,
        )
        result = svc.run_tool("get_pflicht_detail", {"pflicht_id": "P-RICH"})
        assert "error" not in result, f"Crash: {result.get('error')}"

        # Inferenz: kompakt, 1 Regel
        assert isinstance(result["inferenz"], list)
        assert len(result["inferenz"]) == 1
        regel = result["inferenz"][0]
        assert regel["status_vorschlag"] == "erforderlich"
        assert "GefStoffV" in regel["begruendung"]
        assert "wenn" in regel

        # Recherche-Notiz + Entwurf-Disclaimer (manuell verifizieren → True)
        assert "manuell verifizieren" in result["recherche_notiz"]
        assert result["entwurf_disclaimer"] is True

        # md_qpr_aspekt
        assert result["md_qpr_aspekt"]["betrifft"] == ["leitung"]
        assert result["md_qpr_aspekt"]["pruefteil"] == ["7.2"]

        # cross_refs resolved (mit Titel — P-051 ist im Stub-Repo)
        assert result["cross_refs"] == [
            {"id": "P-051", "titel": "Brandschutz-Aushang"},
        ]

        # aufbewahrung_jahre aus nachweis-Subdict
        assert result["aufbewahrung_jahre"] == 10

        # sanktion komplett
        assert result["sanktion"]["ordnungswidrigkeit"] is True
        assert result["sanktion"]["rechtsgrundlage"].startswith("GefStoffV")

        # verantwortlich + frequenz auf Top-Level (vorher nur in pflicht-Block)
        assert result["verantwortlich"] == ["inhaber", "pdl"]
        assert result["frequenz"] == "anlassbezogen"

    def test_get_pflicht_relevanz_grund_unbekannte_id(
        self, db_session, onboarded_org,
    ):
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=_StubAtlasRepo(),
        )
        result = svc.run_tool(
            "get_pflicht_relevanz_grund", {"pflicht_id": "P-XXX"},
        )
        assert "error" in result

    def test_get_pflicht_relevanz_grund_irrelevant_pfad(
        self, db_session, onboarded_org,
    ):
        """Pflicht mit Geltungsbereich, der nicht zur Org passt → relevant=False."""
        from datetime import date

        from app.atlas.models import (
            Geltungsbereich, Pflicht, PflichtArt, PflichtInhalt, Quelle,
        )

        # Pflicht nur fuer stationaere Pflege → unsere ambulant-Org matcht NICHT.
        p_off = Pflicht(
            id="P-OFF",
            titel="Stationaere-Only-Pflicht",
            kategorie="Test",
            quelle=Quelle(
                gesetz="X", paragraph="1", link="https://example.test/x",
                abgerufen=date(2026, 1, 1),
            ),
            geltungsbereich=Geltungsbereich(branche=["pflege-stationaer"]),
            pflicht=PflichtInhalt(
                art=PflichtArt.DOKUMENTATION,
                beschreibung="Nur stationaer.",
                verantwortlich=["inhaber"],
                frequenz="jaehrlich",
            ),
            cross_refs=[],
        )
        repo = _StubAtlasRepo()
        repo._by_id["P-OFF"] = p_off  # noqa: SLF001 — Test-Patching

        org_id, _ = _org_user_ids(db_session, onboarded_org)
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=repo,
        )
        result = svc.run_tool(
            "get_pflicht_relevanz_grund", {"pflicht_id": "P-OFF"},
        )
        assert result["relevant"] is False
        assert "Geltungsbereich" in result["begruendung"]
        assert result["id"] == "P-OFF"

    def test_get_pflicht_relevanz_grund_relevant_mit_inferenz(
        self, db_session, onboarded_org,
    ):
        """Pflicht im Geltungsbereich + matchende Inferenz-Regel → relevant=True
        mit geltungsbereich_match + inferenz_match (wenn/dann)."""
        from datetime import date

        from app.atlas.models import (
            Geltungsbereich, InferenzRegel, Pflicht, PflichtArt,
            PflichtInhalt, Quelle,
        )

        # Pflicht ohne Branche-Beschraenkung + Inferenz-Regel die immer matcht
        # (org_dienst_kfz=True ist Default im OrgProfil).
        p_rel = Pflicht(
            id="P-REL",
            titel="Pflicht mit Inferenz",
            kategorie="Test",
            quelle=Quelle(
                gesetz="Y", paragraph="2", link="https://example.test/y",
                abgerufen=date(2026, 1, 1),
            ),
            geltungsbereich=Geltungsbereich(branche=[]),
            pflicht=PflichtInhalt(
                art=PflichtArt.DOKUMENTATION,
                beschreibung="Relevante Test-Pflicht.",
                verantwortlich=["inhaber"],
                frequenz="jaehrlich",
            ),
            inferenz=[
                InferenzRegel(
                    wenn={"org.dienst_kfz": True},
                    dann={
                        "status_vorschlag": "erforderlich",
                        "begruendung": "Org hat Dienst-Kfz → UVV-Pruefung Pflicht.",
                        "next_steps": ["Pruefintervall festlegen"],
                    },
                ),
            ],
            cross_refs=[],
        )
        repo = _StubAtlasRepo()
        repo._by_id["P-REL"] = p_rel  # noqa: SLF001 — Test-Patching

        org_id, _ = _org_user_ids(db_session, onboarded_org)
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=repo,
        )
        result = svc.run_tool(
            "get_pflicht_relevanz_grund", {"pflicht_id": "P-REL"},
        )
        assert result["relevant"] is True
        assert result["id"] == "P-REL"
        # Geltungsbereich-Match enthaelt alle erwarteten Schluessel
        gb = result["geltungsbereich_match"]
        assert {"rechtsform", "groesse", "branche", "bundesland", "leistung"} <= gb.keys()
        # Inferenz-Match: wenn-Regel + dann.status_vorschlag + dann.begruendung
        inf = result["inferenz_match"]
        assert inf is not None
        assert inf["wenn"] == {"org.dienst_kfz": True}
        assert inf["dann"]["status_vorschlag"] == "erforderlich"
        assert "Dienst-Kfz" in inf["dann"]["begruendung"]

    def test_get_pflicht_relevanz_grund_ist_in_tool_specs(self):
        """Tool muss in der Spec-Liste auftauchen, damit Anthropic es kennt."""
        specs = cockpit_chat._tool_specs()
        names = [s["name"] for s in specs]
        assert "get_pflicht_relevanz_grund" in names
        spec = next(s for s in specs if s["name"] == "get_pflicht_relevanz_grund")
        assert "pflicht_id" in spec["input_schema"]["required"]
        assert "Inferenz" in spec["description"]


# ─── Service-Level: get_readiness_status (Cross-Link Chat ↔ Readiness) ─────


class TestReadinessStatusTool:
    """Tests fuer das Phase-A-Cross-Link-Tool ``get_readiness_status``.

    Strategie: wir mocken die zwei Helfer-Aufrufe ins ``readiness_repository``
    und ``readiness_service``, damit kein Katalog-Seed noetig ist. Das Tool
    hat genau zwei Pfade (Score-Uebersicht vs. einzelnes Item) — beide werden
    abgedeckt.
    """

    def test_ist_in_tool_specs(self):
        specs = cockpit_chat._tool_specs()
        names = [s["name"] for s in specs]
        assert "get_readiness_status" in names
        spec = next(s for s in specs if s["name"] == "get_readiness_status")
        assert "question_code" in spec["input_schema"]["properties"]
        # required leer — Tool funktioniert auch ohne Argument
        assert spec["input_schema"].get("required") == []

    def test_kein_assessment_liefert_hinweis(
        self, db_session, onboarded_org, monkeypatch,
    ):
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        monkeypatch.setattr(
            "app.repositories.readiness_repository.get_active_assessment",
            lambda db, oid: None,
        )
        monkeypatch.setattr(
            "app.repositories.readiness_repository.list_completed_assessments",
            lambda db, oid: [],
        )
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=_StubAtlasRepo(),
        )
        result = svc.run_tool("get_readiness_status", {})
        assert result["assessment_id"] is None
        assert "noch kein" in result["hinweis"].lower()

    def test_score_uebersicht_liefert_top_gaps_sortiert(
        self, db_session, onboarded_org, monkeypatch,
    ):
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        fake_assessment = SimpleNamespace(
            id=42, version_id=1, pruefjahr=2026,
        )
        monkeypatch.setattr(
            "app.repositories.readiness_repository.get_active_assessment",
            lambda db, oid: fake_assessment,
        )
        monkeypatch.setattr(
            "app.services.readiness_service.build_assessment_detail",
            lambda db, oid, aid: {
                "scores": {
                    "overall_score": 0.6,
                    "overall_ampel": "rot",
                    "overall_ampel_reason": "QB5 ist rot.",
                    "total_items": 10,
                    "total_answered": 6,
                    "qb_scores": {
                        "QB5": {"ampel": "rot", "score": 0.4},
                        "QB6": {"ampel": "gruen", "score": 1.0},
                    },
                },
                "answers": [],
            },
        )
        monkeypatch.setattr(
            "app.services.readiness_service.build_gaps",
            lambda db, oid, aid: {
                "total_gaps": 3,
                "gaps_by_qb": {
                    "QB5": [
                        {
                            "item_code": "5.2.1",
                            "aspect_title": "Pflegeplanung",
                            "text": "Plan vorhanden?",
                            "status": "offen",
                        },
                        {
                            "item_code": "5.2.2",
                            "aspect_title": "Pflegeplanung",
                            "text": "Plan gepflegt?",
                            "status": "D",
                        },
                        {
                            "item_code": "5.2.3",
                            "aspect_title": "Pflegeplanung",
                            "text": "Plan kommuniziert?",
                            "status": "C",
                        },
                    ],
                },
            },
        )
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=_StubAtlasRepo(),
        )
        result = svc.run_tool("get_readiness_status", {})
        assert result["assessment_id"] == 42
        assert result["compliance_score"] == 0.6
        assert result["overall_ampel"] == "rot"
        assert result["total_gaps"] == 3
        # Top-Gaps nach Severity sortiert: D vor C vor offen
        codes = [g["item_code"] for g in result["top_gaps"]]
        assert codes == ["5.2.2", "5.2.3", "5.2.1"]
        # qb_ampeln enthaelt beide QBs
        assert result["qb_ampeln"]["QB5"]["ampel"] == "rot"
        # Compliance-Score-Hinweis ist enthalten (kein Qualitaetsnoten-Missverstaendnis)
        assert "Bearbeitungsstand" in result["hinweis"]

    def test_question_code_liefert_einzelnes_item(
        self, db_session, onboarded_org, monkeypatch,
    ):
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        fake_assessment = SimpleNamespace(
            id=42, version_id=1, pruefjahr=2026,
        )
        # Ein Fake-Item im Tree, das ueber item_code "5.2.1" matcht.
        fake_item = SimpleNamespace(
            id=101,
            item_code="5.2.1",
            text="Ist die individuelle Pflegeplanung dokumentiert?",
            evidence_hint="Pflegeplan im Dokumentationssystem.",
        )
        fake_aspect = SimpleNamespace(
            qb_key="QB5",
            aspect_code="qb5.2",
            aspect_title="Individuelle Pflegeplanung",
            bewertungstyp="ABCD",
            _items=[fake_item],
        )
        fake_answer = SimpleNamespace(
            item_id=101, status="C", note="Plan teilweise gepflegt.",
        )
        monkeypatch.setattr(
            "app.repositories.readiness_repository.get_active_assessment",
            lambda db, oid: fake_assessment,
        )
        monkeypatch.setattr(
            "app.services.readiness_service.build_assessment_detail",
            lambda db, oid, aid: {
                "scores": {
                    "overall_score": 0.6, "overall_ampel": "gelb",
                    "overall_ampel_reason": "",
                    "total_items": 1, "total_answered": 1, "qb_scores": {},
                },
                "answers": [fake_answer],
            },
        )
        monkeypatch.setattr(
            "app.repositories.checklist_repository.get_tree",
            lambda db, vid: [fake_aspect],
        )
        monkeypatch.setattr(
            "app.services.readiness_service._filter_tree",
            lambda db, oid, tree: tree,
        )
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=_StubAtlasRepo(),
        )

        # Akzeptiere beide Schreibweisen: "5.2.1" und "QB5.2.1"
        for code in ("5.2.1", "QB5.2.1"):
            result = svc.run_tool(
                "get_readiness_status", {"question_code": code},
            )
            assert "error" not in result, (
                f"Code {code!r} crashed: {result}"
            )
            assert result["item_code"] == "5.2.1"
            assert result["qb_key"] == "QB5"
            assert result["status"] == "C"
            assert result["aspect_title"] == "Individuelle Pflegeplanung"
            # Hinweis enthaelt deep-link in den Readiness-Wizard
            assert "readiness/" in result["hinweis"]

    def test_question_code_unbekannt_liefert_error(
        self, db_session, onboarded_org, monkeypatch,
    ):
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        fake_assessment = SimpleNamespace(
            id=42, version_id=1, pruefjahr=2026,
        )
        monkeypatch.setattr(
            "app.repositories.readiness_repository.get_active_assessment",
            lambda db, oid: fake_assessment,
        )
        monkeypatch.setattr(
            "app.services.readiness_service.build_assessment_detail",
            lambda db, oid, aid: {
                "scores": {
                    "overall_score": None, "overall_ampel": "grau",
                    "overall_ampel_reason": "", "total_items": 0,
                    "total_answered": 0, "qb_scores": {},
                },
                "answers": [],
            },
        )
        monkeypatch.setattr(
            "app.repositories.checklist_repository.get_tree",
            lambda db, vid: [],
        )
        monkeypatch.setattr(
            "app.services.readiness_service._filter_tree",
            lambda db, oid, tree: tree,
        )
        svc = cockpit_chat.ChatService(
            db=db_session, org_id=org_id, atlas_repo=_StubAtlasRepo(),
        )
        result = svc.run_tool(
            "get_readiness_status", {"question_code": "99.99.99"},
        )
        assert "error" in result


# ─── Service-Level: Tool-Use-Loop ───────────────────────────────────────────


class TestRunChatTurn:
    def test_einfacher_text_ohne_tool_call(self, db_session, onboarded_org):
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        # Anthropic antwortet direkt mit Text — keinerlei Tool-Use.
        fake = _FakeAnthropic([
            _FakeResponse(
                content=[_FakeBlock(type="text", text="Hallo, frag mich was.")],
                stop_reason="end_turn",
            ),
        ])
        text, records = cockpit_chat.run_chat_turn(
            db=db_session,
            org_id=org_id,
            atlas_repo=_StubAtlasRepo(),
            history=[],
            user_message="Hi",
            client=fake,
        )
        assert text == "Hallo, frag mich was."
        assert records == []
        assert len(fake.calls) == 1

    def test_history_truncation_kappt_lange_sessions(
        self, db_session, onboarded_org,
    ):
        """Bei einer History von mehr als _MAX_HISTORY_MESSAGES wird der
        aelteste Kontext gekappt — sonst waechst der Token-Verbrauch pro
        Turn quadratisch (Kosten- und Latenz-Risiko).
        """
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        # Synthetische Riesen-History: 30 alternierende Messages
        big_history = []
        for i in range(30):
            role = "user" if i % 2 == 0 else "assistant"
            big_history.append({"role": role, "content": f"msg-{i}"})

        fake = _FakeAnthropic([
            _FakeResponse(
                content=[_FakeBlock(type="text", text="OK")],
                stop_reason="end_turn",
            ),
        ])
        cockpit_chat.run_chat_turn(
            db=db_session,
            org_id=org_id,
            atlas_repo=_StubAtlasRepo(),
            history=big_history,
            user_message="Folgefrage",
            client=fake,
        )
        sent_msgs = fake.calls[0]["messages"]
        # History gekappt auf _MAX_HISTORY_MESSAGES + 1 neue User-Message
        assert len(sent_msgs) == cockpit_chat._MAX_HISTORY_MESSAGES + 1
        # Aelteste Messages sind verworfen — msg-0 darf nicht mehr vorkommen
        assert not any(
            isinstance(m.get("content"), str) and m["content"] == "msg-0"
            for m in sent_msgs
        )
        # Letzte ist die neue User-Frage
        assert sent_msgs[-1]["content"] == "Folgefrage"

    def test_tool_use_loop_ein_round(self, db_session, onboarded_org):
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        # Round 1: Modell ruft get_pflicht_detail
        # Round 2: Modell antwortet mit Text
        fake = _FakeAnthropic([
            _FakeResponse(
                content=[
                    _FakeBlock(type="text", text="Ich pruefe das."),
                    _FakeBlock(
                        type="tool_use",
                        id="tu_1",
                        name="get_pflicht_detail",
                        input={"pflicht_id": "P-051"},
                    ),
                ],
                stop_reason="tool_use",
            ),
            _FakeResponse(
                content=[_FakeBlock(
                    type="text",
                    text="Pflicht P-051 (Brandschutz-Aushang) ist jaehrlich, ArbStaettV §4.",
                )],
                stop_reason="end_turn",
            ),
        ])
        text, records = cockpit_chat.run_chat_turn(
            db=db_session,
            org_id=org_id,
            atlas_repo=_StubAtlasRepo(),
            history=[],
            user_message="Was muss ich fuer Brandschutz tun?",
            client=fake,
        )
        assert "P-051" in text
        assert len(records) == 1
        assert records[0]["tool"] == "get_pflicht_detail"
        assert records[0]["input"]["pflicht_id"] == "P-051"
        # Zweiter Call enthaelt tool_result-Block
        assert len(fake.calls) == 2
        second_msgs = fake.calls[1]["messages"]
        # Letzte Message ist user mit tool_result
        last_role = second_msgs[-1]["role"]
        assert last_role == "user"


# ─── Settings/Atlas-Guards ──────────────────────────────────────────────────


class TestGuards:
    def test_503_wenn_atlas_fehlt(self, client, onboarded_org, monkeypatch):
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        _force_no_atlas(client)
        r = client.post(
            "/api/chat/message",
            json={"message": "Was gilt fuer Brandschutz?"},
        )
        assert r.status_code == 503

    def test_503_wenn_anthropic_key_leer(self, client, onboarded_org, monkeypatch):
        monkeypatch.setattr(settings, "anthropic_api_key", "")
        _force_atlas(client)
        r = client.post(
            "/api/chat/message",
            json={"message": "Was gilt fuer Brandschutz?"},
        )
        assert r.status_code == 503


# ─── API-Level mit gemocktem Anthropic ──────────────────────────────────────


class TestChatApi:
    def _mock_anthropic(self, fake_client):
        """Hilfsfunktion: patcht _require_anthropic_client damit der Fake
        ueberall ankommt — auch in run_chat_turn (Default-Branch)."""
        return patch(
            "app.services.cockpit_chat._require_anthropic_client",
            return_value=fake_client,
        )

    def test_post_message_legt_conversation_an(
        self, client, db_session, onboarded_org, monkeypatch,
    ):
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        _force_atlas(client)

        fake = _FakeAnthropic([
            _FakeResponse(
                content=[_FakeBlock(
                    type="text",
                    text="Pflicht P-051 ist relevant fuer Brandschutz.",
                )],
                stop_reason="end_turn",
            ),
        ])
        with self._mock_anthropic(fake):
            r = client.post(
                "/api/chat/message",
                json={"message": "Was gilt fuer Brandschutz?"},
            )
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["response"].startswith("Pflicht")
        assert "conversation_id" in body
        # Persistenz: zwei Messages (user + assistant)
        msgs = db_session.query(ChatMessage).all()
        assert len(msgs) == 2
        assert {m.role for m in msgs} == {"user", "assistant"}

    def test_followup_haengt_an_conversation(
        self, client, db_session, onboarded_org, monkeypatch,
    ):
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        _force_atlas(client)

        fake1 = _FakeAnthropic([
            _FakeResponse(
                content=[_FakeBlock(type="text", text="Erste Antwort.")],
                stop_reason="end_turn",
            ),
        ])
        with self._mock_anthropic(fake1):
            r1 = client.post(
                "/api/chat/message", json={"message": "Erste Frage"},
            )
        conv_id = r1.json()["conversation_id"]

        fake2 = _FakeAnthropic([
            _FakeResponse(
                content=[_FakeBlock(type="text", text="Zweite Antwort.")],
                stop_reason="end_turn",
            ),
        ])
        with self._mock_anthropic(fake2):
            r2 = client.post(
                "/api/chat/message",
                json={"message": "Folgefrage", "conversation_id": conv_id},
            )
        assert r2.status_code == 200, r2.text
        assert r2.json()["conversation_id"] == conv_id

        # History-Aufbau pruefen: fake2 muss History mit User-Msg-1 +
        # Assistant-Msg-1 + User-Msg-2 bekommen haben (mindestens 3 messages).
        assert len(fake2.calls) == 1
        msgs_in = fake2.calls[0]["messages"]
        assert len(msgs_in) >= 3

    def test_fremde_conversation_id_liefert_404(
        self, client, db_session, onboarded_org, second_org_client, monkeypatch,
    ):
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        _force_atlas(client)

        # Zweite Org legt eine Conversation an
        fake = _FakeAnthropic([
            _FakeResponse(
                content=[_FakeBlock(type="text", text="Antwort 2")],
                stop_reason="end_turn",
            ),
        ])
        _force_atlas(second_org_client)
        with self._mock_anthropic(fake):
            r_other = second_org_client.post(
                "/api/chat/message", json={"message": "Frage Org-2"},
            )
        other_conv_id = r_other.json()["conversation_id"]

        # Org-1 versucht auf fremde Conversation zuzugreifen → 404
        r = client.get(f"/api/chat/conversations/{other_conv_id}")
        assert r.status_code == 404

        # Und ein POST mit fremder conv_id ebenfalls 404
        fake2 = _FakeAnthropic([
            _FakeResponse(
                content=[_FakeBlock(type="text", text="X")],
                stop_reason="end_turn",
            ),
        ])
        with self._mock_anthropic(fake2):
            r2 = client.post(
                "/api/chat/message",
                json={
                    "message": "Spaehversuch",
                    "conversation_id": other_conv_id,
                },
            )
        assert r2.status_code == 404

    def test_list_conversations_org_scoped(
        self, client, db_session, onboarded_org, second_org_client, monkeypatch,
    ):
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        _force_atlas(client)
        _force_atlas(second_org_client)

        # Beide Orgs legen je eine Conversation an
        fake1 = _FakeAnthropic([
            _FakeResponse(
                content=[_FakeBlock(type="text", text="A")],
                stop_reason="end_turn",
            ),
        ])
        with self._mock_anthropic(fake1):
            client.post("/api/chat/message", json={"message": "Org1 Frage"})

        fake2 = _FakeAnthropic([
            _FakeResponse(
                content=[_FakeBlock(type="text", text="B")],
                stop_reason="end_turn",
            ),
        ])
        with self._mock_anthropic(fake2):
            second_org_client.post(
                "/api/chat/message", json={"message": "Org2 Frage"},
            )

        # Jede Org sieht nur ihre eigene Liste
        r1 = client.get("/api/chat/conversations")
        assert r1.status_code == 200
        items1 = r1.json()
        assert len(items1) == 1
        assert items1[0]["titel"] == "Org1 Frage"

        r2 = second_org_client.get("/api/chat/conversations")
        items2 = r2.json()
        assert len(items2) == 1
        assert items2[0]["titel"] == "Org2 Frage"

    def test_html_sanitization_strippt_script(
        self, client, db_session, onboarded_org, monkeypatch,
    ):
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        _force_atlas(client)

        fake = _FakeAnthropic([
            _FakeResponse(
                content=[_FakeBlock(type="text", text="OK")],
                stop_reason="end_turn",
            ),
        ])
        with self._mock_anthropic(fake):
            r = client.post(
                "/api/chat/message",
                json={
                    "message": "Brandschutz<script>alert(1)</script>frage",
                },
            )
        assert r.status_code == 200
        # Persistierte User-Msg darf KEIN <script> enthalten
        user_msg = db_session.query(ChatMessage).filter_by(role="user").first()
        assert "<script>" not in user_msg.content
        assert "alert" not in user_msg.content or "alert(1)" not in user_msg.content
        # "Brandschutz" + "frage" sollten erhalten bleiben
        assert "Brandschutz" in user_msg.content
        assert "frage" in user_msg.content

    def test_leere_message_nach_sanitisierung_422(
        self, client, db_session, onboarded_org, monkeypatch,
    ):
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        _force_atlas(client)
        # Reine Tags → nach Strip leer
        r = client.post(
            "/api/chat/message",
            json={"message": "<script></script>"},
        )
        # 422 weil sanitized → leer; oder Pydantic 422 wenn min_length nicht erreicht.
        assert r.status_code in (400, 422)

    def test_rate_limit_429_nach_100_messages(
        self, client, db_session, onboarded_org, monkeypatch,
    ):
        """Wir simulieren das Erreichen des Limits, ohne 100 echte Requests
        zu fahren, indem wir den Count-Helper monkeypatchen."""
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        _force_atlas(client)
        monkeypatch.setattr(
            "app.repositories.chat_repository.count_user_messages_since",
            lambda db, org_id, since: cockpit_chat.RATE_LIMIT_MAX_PER_HOUR,
        )
        r = client.post(
            "/api/chat/message", json={"message": "Test"},
        )
        assert r.status_code == 429
        assert "Limit" in r.json()["detail"]

    def test_get_conversation_detail_liefert_messages(
        self, client, db_session, onboarded_org, monkeypatch,
    ):
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        _force_atlas(client)
        fake = _FakeAnthropic([
            _FakeResponse(
                content=[_FakeBlock(type="text", text="Antwort A")],
                stop_reason="end_turn",
            ),
        ])
        with self._mock_anthropic(fake):
            r = client.post(
                "/api/chat/message", json={"message": "Frage A"},
            )
        conv_id = r.json()["conversation_id"]

        r2 = client.get(f"/api/chat/conversations/{conv_id}")
        assert r2.status_code == 200
        body = r2.json()
        assert len(body["messages"]) == 2
        assert body["messages"][0]["role"] == "user"
        assert body["messages"][1]["role"] == "assistant"


# ─── Role-Gate ──────────────────────────────────────────────────────────────


class TestRoleGate:
    def test_pflegekraft_darf_chat_nicht_nutzen(
        self, client, db_session, onboarded_org, monkeypatch,
    ):
        """Wir aendern die Rolle des onboarded Inhabers tempraer auf 'pflegekraft'
        und erzwingen ein Re-Login (Token-Konsistenz-Check)."""
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        _force_atlas(client)

        # Inhaber zu Pflegekraft machen + neu einloggen
        user = (
            db_session.query(User)
            .filter(User.email == onboarded_org["email"]).one()
        )
        user.role = "pflegekraft"
        db_session.commit()

        # Cookies neu setzen via Login (JSON-Body, kein OAuth2-Form)
        r_login = client.post(
            "/auth/login",
            json={
                "email": onboarded_org["email"],
                "password": "verysecret123",
            },
        )
        assert r_login.status_code == 200

        r = client.post(
            "/api/chat/message", json={"message": "Brandschutz?"},
        )
        assert r.status_code == 403
