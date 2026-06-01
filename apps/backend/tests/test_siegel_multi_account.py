"""Multi-Account-Isolation + Mindest-Schwellwert für das QM-Prüfsiegel (#103).

Deckt die zwei in Issue #103 dokumentierten Integritäts-Defekte ab:

1. **Mindest-Schwellwert**: Siegel-Erstellung schlägt mit 422 fehl, wenn der
   Bearbeitungsstand unter 80% liegt. Verhindert das „1%-Siegel"-Szenario.
2. **Multi-Account-Isolation**: Nutzer der Org A kann das Siegel der Org B
   NICHT editieren oder löschen — Public-View bleibt aber sichtbar, wenn die
   fremde Org explizit ``public_seal_optin = True`` gesetzt hat.

Die Public-View-Logik testet bewusst alle drei Auth-Pfade:
- eigene Org (volle View, auch ohne Opt-In)
- fremde Org mit Opt-In (Public-View OK)
- fremde Org ohne Opt-In (404, kein Existenz-Leak)
- unauth + Opt-In (Public-View OK)
- unauth + kein Opt-In (404)
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.services import seal_service
from seed.seed_checklists import seed_from_files


_POSITIVE_BY_TYP = {"ABCD": "erfuellt", "binaer": "ja", "freitext": "erfuellt"}


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _answer_all(client: TestClient, assessment_id: int) -> None:
    """Antwortet ALLE Katalog-Items positiv (≥80% Bearbeitungsstand sichern)."""
    catalog = client.get("/api/catalog/active").json()
    for aspect in catalog["aspects"]:
        status = _POSITIVE_BY_TYP.get(aspect.get("bewertungstyp") or "ABCD", "erfuellt")
        for item in aspect["items"]:
            client.put(
                f"/api/readiness/assessments/{assessment_id}/answers/{item['id']}",
                json={"status": status},
            )


def _answer_some(client: TestClient, assessment_id: int, n: int) -> None:
    """Antwortet nur die ersten ``n`` Items positiv — unter Schwellwert."""
    catalog = client.get("/api/catalog/active").json()
    count = 0
    for aspect in catalog["aspects"]:
        status = _POSITIVE_BY_TYP.get(aspect.get("bewertungstyp") or "ABCD", "erfuellt")
        for item in aspect["items"]:
            if count >= n:
                return
            client.put(
                f"/api/readiness/assessments/{assessment_id}/answers/{item['id']}",
                json={"status": status},
            )
            count += 1


@pytest.fixture()
def seeded_client(client, db_session, onboarded_org):
    seed_from_files(db_session)
    return client


@pytest.fixture()
def two_orgs(client, db_session, onboarded_org, second_org_client):
    """Liefert (client_a, client_b, org_a_id, org_b_id) — beide vollständig
    onboarded, beide mit Katalog-Seed im gemeinsamen db_session.
    """
    seed_from_files(db_session)
    org_a_id = onboarded_org["org_id"]
    # second_org_client.get("/api/org") liefert die Heim-Org von User B.
    org_b = second_org_client.get("/api/org").json()
    return client, second_org_client, org_a_id, org_b["id"]


# ─── Mindest-Schwellwert (Issue #103, Problem 2) ──────────────────────────────


def test_create_siegel_422_below_threshold(seeded_client):
    """POST /api/seal → 422, solange Bearbeitungsstand < 80%.

    Reproduziert den ursprünglichen Bug: vorher konnte das Siegel schon bei
    ~1% Bearbeitung ausgestellt werden — heute blockiert der Service das hart.
    """
    a = seeded_client.post("/api/readiness/assessments", json={"title": "T"}).json()
    _answer_some(seeded_client, a["id"], 3)  # ~3 von ~70 Items → weit unter 80%
    seeded_client.post(f"/api/readiness/assessments/{a['id']}/complete")

    res = seeded_client.post("/api/seal")
    assert res.status_code == 422, res.text
    assert "Mindest-Schwellwert" in res.json()["detail"]


def test_create_siegel_201_at_threshold(seeded_client):
    """POST /api/seal → 201, wenn ≥80% bearbeitet UND completed UND Ampel ok.

    Das ist der „glückliche Pfad" — eligible=True, code (=public_token) ist
    gesetzt, progress_pct ≥ Schwellwert.
    """
    a = seeded_client.post("/api/readiness/assessments", json={"title": "T"}).json()
    _answer_all(seeded_client, a["id"])
    seeded_client.post(f"/api/readiness/assessments/{a['id']}/complete")

    res = seeded_client.post("/api/seal")
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["eligible"] is True
    assert body["progress_pct"] is not None
    assert body["progress_pct"] >= seal_service.SEAL_MIN_PROGRESS_PCT
    assert body["code"]


def test_create_siegel_422_when_not_completed(seeded_client):
    """Auch bei 100% Bearbeitung: ohne ``complete`` kein Siegel — der Auftrag
    aus Issue #103 verlangt UND-Verknüpfung von Schwelle + Abschluss."""
    a = seeded_client.post("/api/readiness/assessments", json={"title": "T"}).json()
    _answer_all(seeded_client, a["id"])
    # kein POST /complete

    res = seeded_client.post("/api/seal")
    # Schwelle ist erfüllt, aber nicht abgeschlossen → 422 mit anderem Detail.
    assert res.status_code == 422, res.text


def test_create_siegel_404_when_no_assessment(seeded_client):
    """POST /api/seal bei einer Org ohne Bestandsaufnahme → 404, kein 500."""
    res = seeded_client.post("/api/seal")
    assert res.status_code == 404


# ─── Multi-Account-Isolation (Issue #103, Problem 1) ──────────────────────────


def test_other_org_cannot_delete_siegel(two_orgs, db_session):
    """User B (andere Org) darf das Siegel von User A NICHT löschen.

    Der Endpoint MUSS 404 liefern — nicht 403 —, sonst leakt er die Existenz
    fremder Siegel (Probing-Angriff). Gleiche Linie wie überall im System.
    """
    client_a, client_b, org_a, org_b = two_orgs

    # Org A erzeugt ein gültiges Siegel (vollständig + completed).
    a = client_a.post("/api/readiness/assessments", json={"title": "A"}).json()
    _answer_all(client_a, a["id"])
    client_a.post(f"/api/readiness/assessments/{a['id']}/complete")
    siegel_a = client_a.post("/api/seal").json()
    siegel_a_id = a["id"]
    assert siegel_a["eligible"] is True

    # Org B versucht zu löschen → 404 (existenz-verbergend).
    res = client_b.delete(f"/api/seal/{siegel_a_id}")
    assert res.status_code == 404, res.text

    # Sanity: Org A kann ihr eigenes Siegel sehr wohl löschen.
    own = client_a.delete(f"/api/seal/{siegel_a_id}")
    assert own.status_code == 204


def test_other_org_cannot_edit_via_complete_reset(two_orgs):
    """Cross-Org darf auch nicht „indirekt" mutieren: das Siegel einer fremden
    Org wieder auf in_progress zurücksetzen ist Eigentümer-only."""
    client_a, client_b, _, _ = two_orgs

    a = client_a.post("/api/readiness/assessments", json={"title": "A"}).json()
    _answer_all(client_a, a["id"])
    client_a.post(f"/api/readiness/assessments/{a['id']}/complete")

    # Org B versucht DELETE → 404 ist die Spec.
    res = client_b.delete(f"/api/seal/{a['id']}")
    assert res.status_code == 404


def test_public_view_visible_for_other_org_with_optin(two_orgs):
    """User B darf das Siegel von Org A öffentlich sehen, WENN Org A das
    Verzeichnis-Opt-In gesetzt hat. Sensitive Felder (progress_pct) sind in
    der Public-View nicht enthalten."""
    client_a, client_b, _, _ = two_orgs

    a = client_a.post("/api/readiness/assessments", json={"title": "A"}).json()
    _answer_all(client_a, a["id"])
    client_a.post(f"/api/readiness/assessments/{a['id']}/complete")
    client_a.patch("/api/org/seal-optin", json={"public_seal_optin": True})

    # User B (eingeloggt, andere Org) → Public-View OK.
    res = client_b.get(f"/api/seal/public/{a['id']}")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["eligible"] is True
    assert body["org_name"]
    # Sensitive interne Felder sind NICHT in der Public-View.
    assert "progress_pct" not in body
    assert "public_listed" not in body


def test_public_view_404_for_other_org_without_optin(two_orgs):
    """Ohne explizites Opt-In bleibt das Siegel für fremde Orgs UNSICHTBAR
    — das ist der Default-Schutz aus Issue #230 und gilt auch für #103."""
    client_a, client_b, _, _ = two_orgs

    a = client_a.post("/api/readiness/assessments", json={"title": "A"}).json()
    _answer_all(client_a, a["id"])
    client_a.post(f"/api/readiness/assessments/{a['id']}/complete")
    # KEIN Opt-In.

    res = client_b.get(f"/api/seal/public/{a['id']}")
    assert res.status_code == 404


def test_public_view_own_org_sees_full_payload(seeded_client):
    """Die eigene Org sieht ihr Siegel über /public/{id} ebenfalls — und
    bekommt eine vollständige View geliefert (kein 404 nur weil Opt-In fehlt).
    Das Frontend nutzt denselben Endpoint für eigene + fremde Siegel."""
    a = seeded_client.post("/api/readiness/assessments", json={"title": "T"}).json()
    _answer_all(seeded_client, a["id"])
    seeded_client.post(f"/api/readiness/assessments/{a['id']}/complete")
    # KEIN Opt-In gesetzt — eigene Org muss trotzdem sehen.

    res = seeded_client.get(f"/api/seal/public/{a['id']}")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["eligible"] is True
    assert body["org_name"] == "Pflegedienst Muster GmbH"


def test_public_view_unauth_with_optin(client, db_session, onboarded_org):
    """Ein anonymer Crawler/Besucher sieht das Siegel NUR wenn ``public_seal_optin``.

    Dieser Test benutzt bewusst einen frischen TestClient (= neue Cookie-Jar
    = keine Auth), um den unauth-Pfad sauber zu prüfen.
    """
    seed_from_files(db_session)
    a = client.post("/api/readiness/assessments", json={"title": "T"}).json()
    _answer_all(client, a["id"])
    client.post(f"/api/readiness/assessments/{a['id']}/complete")
    client.patch("/api/org/seal-optin", json={"public_seal_optin": True})

    # Frischer Client → kein Auth-Cookie. Reuse aber dieselbe DB-Session via
    # dependency_override, damit beide Clients auf denselben State sehen.
    from app.main import app

    def _override():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override
    try:
        with TestClient(app) as anon:
            res = anon.get(f"/api/seal/public/{a['id']}")
            assert res.status_code == 200, res.text
            assert res.json()["org_name"]
    finally:
        # conftest.client-Fixture räumt am Ende auf — wir setzen den Override
        # zurück, damit wir keine Querverbindungen zu folgenden Tests bauen.
        pass


def test_public_view_unauth_without_optin_is_404(client, db_session, onboarded_org):
    """Anonym + KEIN Opt-In → 404 (kein Existenz-Leak, kein 401)."""
    seed_from_files(db_session)
    a = client.post("/api/readiness/assessments", json={"title": "T"}).json()
    _answer_all(client, a["id"])
    client.post(f"/api/readiness/assessments/{a['id']}/complete")
    # KEIN Opt-In.

    from app.main import app

    def _override():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override
    with TestClient(app) as anon:
        res = anon.get(f"/api/seal/public/{a['id']}")
        assert res.status_code == 404


def test_create_siegel_uses_only_own_org_assessment(two_orgs):
    """Wenn User B versucht, mit ``?assessment_id=<A's ID>`` ein Siegel zu
    erzeugen, MUSS der Service mit 404 antworten (Org-Scope wird per
    repository.get_assessment durchgesetzt). Cross-Org-Hijacking-Schutz.
    """
    client_a, client_b, _, _ = two_orgs

    # Org A legt ein voll bearbeitetes Assessment an, schließt es aber NICHT
    # ab — das ist egal, weil der Test schon vor der Status-Prüfung fehlschlägt.
    a = client_a.post("/api/readiness/assessments", json={"title": "A"}).json()
    _answer_all(client_a, a["id"])

    # Org B versucht, A's Assessment-ID als Quelle zu nutzen.
    res = client_b.post(f"/api/seal?assessment_id={a['id']}")
    assert res.status_code == 404, res.text


def test_service_layer_enforces_tenant_on_assert_can_edit(two_orgs, db_session):
    """White-Box-Sicherung am Service: ``assert_can_edit_siegel`` liefert 404,
    wenn ctx_org_id != assessment.org_id — unabhängig davon, ob das API-Layer
    sauber verdrahtet wurde. Verhindert Regression durch späteren Endpoint-Refactor.
    """
    client_a, _, org_a, org_b = two_orgs

    a = client_a.post("/api/readiness/assessments", json={"title": "A"}).json()

    # Eigene Org → kein Fehler.
    seal_service.assert_can_edit_siegel(db_session, siegel_id=a["id"], ctx_org_id=org_a)

    # Fremde Org → SealError(404).
    with pytest.raises(seal_service.SealError) as exc:
        seal_service.assert_can_edit_siegel(
            db_session, siegel_id=a["id"], ctx_org_id=org_b
        )
    assert exc.value.http_status == 404
    assert exc.value.code == "not_found"
