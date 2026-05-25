"""Integration-/API-Tests für den Fachgespräch-Simulator (Projekt P8).

KI wird über fachgespraech_service.ki_service gemockt — kein echter Key nötig.
Geprüft: Start→Antwort→Abschluss-Flow, Disclaimer-Präsenz, Tenant-404,
DSGVO-Löschung, und der harte Gate „kein Schreibpfad nach readiness_*/org_facts".
"""

from __future__ import annotations

import pytest

from app.services import fachgespraech_service as fg


@pytest.fixture()
def seed_catalog(db_session):
    from seed.seed_checklists import seed_from_files

    seed_from_files(db_session)
    return db_session


def _fake_chat(monkeypatch, scripted):
    """Mockt ki_service.chat_structured mit einer Sequenz von Roh-Antworten.

    Setzt zudem is_configured → True, damit der 503-Pfad nicht greift.
    """
    calls = {"n": 0}

    def _chat(**kwargs):
        i = min(calls["n"], len(scripted) - 1)
        calls["n"] += 1
        return dict(scripted[i])

    monkeypatch.setattr(fg.ki_service, "is_configured", lambda: True)
    monkeypatch.setattr(fg.ki_service, "chat_structured", _chat)
    return calls


def _first_item_code(db, pruefteil="1a", qb="QB1"):
    ex = fg.load_catalog_excerpt(db, pruefteil, qb)
    return ex.items[0]["item_code"]


def test_full_flow_start_answer_finish(seed_catalog, client, onboarded_org, monkeypatch):
    code = _first_item_code(seed_catalog)
    _fake_chat(
        monkeypatch,
        [
            {"naechste_frage": "Wie erfassen Sie das Sturzrisiko?", "frage_item_code": code},
            {"naechste_frage": "Und welche Maßnahmen leiten Sie ab?",
             "frage_item_code": code, "bewertung": "B",
             "begruendung": "Grundlagen vorhanden, Details fehlen.",
             "quelle_item_code": code, "luecken": ["Maßnahmenableitung"],
             "staerken": ["Erfassung"]},
        ],
    )

    # Start
    r = client.post("/api/fachgespraech/sessions", json={"qb_key": "QB1", "mode": "standard"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["disclaimer"]
    assert body["frage"]["frage"] or body["frage"]["item_code"] == code
    sid = body["session"]["id"]

    # Antwort
    r2 = client.post(
        f"/api/fachgespraech/sessions/{sid}/antwort",
        json={"antwort": "Wir erfassen das Sturzrisiko strukturiert bei Aufnahme und im Verlauf."},
    )
    assert r2.status_code == 200, r2.text
    a = r2.json()
    assert a["bewerteter_turn"]["bewertung"] == "B"
    assert a["bewerteter_turn"]["feedback_json"]["quelle_item_code"] == code
    assert a["disclaimer"]

    # Abschluss
    r3 = client.post(f"/api/fachgespraech/sessions/{sid}/abschluss")
    assert r3.status_code == 200, r3.text
    s = r3.json()
    assert s["summary"]["qb_key"] == "QB1"
    assert s["disclaimer"]


def test_no_write_to_readiness_or_orgfacts(seed_catalog, client, onboarded_org, monkeypatch):
    """Höchstes Gate: ein Übungs-Turn darf NICHTS in readiness_*/org_facts schreiben."""
    from app.models.readiness import ReadinessAnswer
    from app.models.intake import OrgFact

    code = _first_item_code(seed_catalog)
    _fake_chat(
        monkeypatch,
        [
            {"naechste_frage": "Frage 1?", "frage_item_code": code},
            {"naechste_frage": "Frage 2?", "frage_item_code": code,
             "bewertung": "C", "begruendung": "Defizit X", "quelle_item_code": code},
        ],
    )

    answers_before = seed_catalog.query(ReadinessAnswer).count()
    facts_before = seed_catalog.query(OrgFact).count()

    r = client.post("/api/fachgespraech/sessions", json={"qb_key": "QB1", "mode": "standard"})
    sid = r.json()["session"]["id"]
    client.post(
        f"/api/fachgespraech/sessions/{sid}/antwort",
        json={"antwort": "Eine fachlich gehaltvolle Antwort über unser Vorgehen."},
    )

    assert seed_catalog.query(ReadinessAnswer).count() == answers_before
    assert seed_catalog.query(OrgFact).count() == facts_before


def test_tenant_isolation_foreign_session_404(
    seed_catalog, client, onboarded_org, second_org_client, monkeypatch
):
    code = _first_item_code(seed_catalog)
    _fake_chat(monkeypatch, [{"naechste_frage": "Frage?", "frage_item_code": code}])

    r = client.post("/api/fachgespraech/sessions", json={"qb_key": "QB1", "mode": "standard"})
    sid = r.json()["session"]["id"]

    # Fremde Org darf die Session nicht sehen.
    r2 = second_org_client.get(f"/api/fachgespraech/sessions/{sid}")
    assert r2.status_code == 404
    r3 = second_org_client.delete(f"/api/fachgespraech/sessions/{sid}")
    assert r3.status_code == 404


def test_delete_session_dsgvo(seed_catalog, client, onboarded_org, monkeypatch):
    code = _first_item_code(seed_catalog)
    _fake_chat(monkeypatch, [{"naechste_frage": "Frage?", "frage_item_code": code}])

    r = client.post("/api/fachgespraech/sessions", json={"qb_key": "QB1", "mode": "standard"})
    sid = r.json()["session"]["id"]

    r2 = client.delete(f"/api/fachgespraech/sessions/{sid}")
    assert r2.status_code == 204
    r3 = client.get(f"/api/fachgespraech/sessions/{sid}")
    assert r3.status_code == 404


def test_start_session_503_via_api(seed_catalog, client, onboarded_org, monkeypatch):
    monkeypatch.setattr(fg.ki_service, "is_configured", lambda: False)
    r = client.post("/api/fachgespraech/sessions", json={"qb_key": "QB1", "mode": "standard"})
    assert r.status_code == 503


def test_evasive_answer_via_api_not_graded_green(
    seed_catalog, client, onboarded_org, monkeypatch
):
    """End-to-end: selbst wenn die (gemockte) KI 'A' liefert, darf eine leere/
    ausweichende Antwort nie A/B werden."""
    code = _first_item_code(seed_catalog)
    _fake_chat(
        monkeypatch,
        [
            {"naechste_frage": "Frage 1?", "frage_item_code": code},
            {"naechste_frage": "Frage 2?", "frage_item_code": code,
             "bewertung": "A", "begruendung": "angeblich super",
             "quelle_item_code": code},
        ],
    )
    r = client.post("/api/fachgespraech/sessions", json={"qb_key": "QB1", "mode": "standard"})
    sid = r.json()["session"]["id"]
    r2 = client.post(
        f"/api/fachgespraech/sessions/{sid}/antwort",
        json={"antwort": "weiß ich nicht"},
    )
    assert r2.json()["bewerteter_turn"]["bewertung"] == "offen"


def test_optionen_endpoint(seed_catalog, client, onboarded_org):
    r = client.get("/api/fachgespraech/optionen")
    assert r.status_code == 200
    body = r.json()
    assert body["pruefteil"] == "1a"
    assert {q["qb_key"] for q in body["qbs"]} == {"QB1", "QB2", "QB3", "QB4", "QB5"}
    assert body["disclaimer"]
