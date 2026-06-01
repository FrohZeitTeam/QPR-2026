"""Tests für das öffentliche Siegel-Verzeichnis (Issue #230).

Deckt ab:
- Migration 0030: Spalte ``organizations.public_seal_optin`` existiert mit
  Default ``false`` und ist im Model verfügbar.
- Opt-In Mutation: PATCH /api/org/seal-optin schaltet sichtbar/unsichtbar.
- Endpoint /api/seal/directory: ohne Auth, listet NUR opt-in + gültige Siegel,
  ist tenant-übergreifend und liefert die für die Listenansicht nötigen Felder.
- PLZ→Bundesland-Heuristik (Filter im Verzeichnis).
- /api/seal liefert ``public_listed`` für die Konto-Tab-Anzeige.
"""

from __future__ import annotations

import pytest

from app.models.organization import Organization
from app.services import seal_service
from seed.seed_checklists import seed_from_files


# ─── Fixtures / Helpers ───────────────────────────────────────────────────────


@pytest.fixture()
def seeded_client(client, db_session, onboarded_org):
    seed_from_files(db_session)
    return client


_POSITIVE_BY_TYP = {"ABCD": "erfuellt", "binaer": "ja", "freitext": "erfuellt"}


def _complete_assessment(client) -> str:
    """Onboardete Org → Assessment anlegen, alle Items grün, abschließen.

    Issue #103: Das Siegel verlangt ≥80% Bearbeitungsstand. Wir antworten daher
    ALLE Katalog-Items positiv — sonst greift das Min-Schwellwert-Gate und das
    Verzeichnis bliebe selbst bei opt-in leer. Der zulässige Status ist je
    Bewertungstyp unterschiedlich (ABCD → ``erfuellt``, binaer → ``ja``).

    Liefert den public_token (= seal_code) zurück.
    """
    a = client.post("/api/readiness/assessments", json={"title": "T"}).json()
    catalog = client.get("/api/catalog/active").json()
    for aspect in catalog["aspects"]:
        status = _POSITIVE_BY_TYP.get(aspect.get("bewertungstyp") or "ABCD", "erfuellt")
        for item in aspect["items"]:
            client.put(
                f"/api/readiness/assessments/{a['id']}/answers/{item['id']}",
                json={"status": status},
            )
    assert client.post(f"/api/readiness/assessments/{a['id']}/complete").status_code == 200
    return a["public_token"]


# ─── Migration / Modell ────────────────────────────────────────────────────────


def test_migration_0030_column_exists_with_default_false(db_session):
    """``public_seal_optin`` existiert, ist NOT NULL und defaultet auf False.

    Wir nutzen die Onboard-API NICHT, sondern legen die Org direkt an, damit
    klar ist: die Migration/das Modell setzt den Default — nicht der Service.
    """
    org = Organization(name="Direkt-Org", pruefteil="1a")
    db_session.add(org)
    db_session.commit()
    db_session.refresh(org)

    # Default kommt aus dem Model (server_default + python default).
    assert org.public_seal_optin is False


# ─── Opt-In Mutation ──────────────────────────────────────────────────────────


def test_seal_optin_default_false_after_onboard(seeded_client):
    """Nach Onboarding ist die Org NICHT öffentlich gelistet — Issue #230 verlangt
    explizites Opt-In, nicht Opt-Out."""
    # Wir müssen erst ein Assessment haben, damit /api/seal nicht 404 liefert —
    # der public_listed-Wert kommt aber unabhängig davon aus der Org.
    a = seeded_client.post("/api/readiness/assessments", json={"title": "T"})
    assert a.status_code in (200, 201), a.text

    seal = seeded_client.get("/api/seal").json()
    assert seal["public_listed"] is False


def test_patch_seal_optin_toggles(seeded_client):
    """PATCH /api/org/seal-optin schaltet sichtbar/unsichtbar und liefert den
    aktuellen Wert zurück. Idempotent: zweimal True bleibt True."""
    r1 = seeded_client.patch("/api/org/seal-optin", json={"public_seal_optin": True})
    assert r1.status_code == 200, r1.text
    assert r1.json()["public_seal_optin"] is True

    # Idempotent
    r2 = seeded_client.patch("/api/org/seal-optin", json={"public_seal_optin": True})
    assert r2.status_code == 200
    assert r2.json()["public_seal_optin"] is True

    # Abschalten
    r3 = seeded_client.patch("/api/org/seal-optin", json={"public_seal_optin": False})
    assert r3.status_code == 200
    assert r3.json()["public_seal_optin"] is False


def test_seal_status_reflects_optin(seeded_client):
    """Wenn die Org gerade opt-in geschaltet wurde, muss /api/seal das in
    ``public_listed`` widerspiegeln — sonst flackert die Konto-Tab-Anzeige."""
    seeded_client.post("/api/readiness/assessments", json={"title": "T"})
    assert seeded_client.get("/api/seal").json()["public_listed"] is False
    seeded_client.patch("/api/org/seal-optin", json={"public_seal_optin": True})
    assert seeded_client.get("/api/seal").json()["public_listed"] is True


# ─── Verzeichnis-Endpoint ─────────────────────────────────────────────────────


def test_directory_requires_no_auth_and_is_empty_initially(client):
    """Ohne Login erreichbar. Frische DB → leere Liste (kein 401, kein 500)."""
    res = client.get("/api/seal/directory")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["items"] == []
    assert body["total"] == 0
    assert body["page"] == 1


def test_directory_lists_only_opted_in_orgs_with_valid_seal(seeded_client, db_session):
    """Org ohne Opt-In erscheint NICHT, auch wenn das Siegel gültig ist."""
    _complete_assessment(seeded_client)
    # Kein Opt-In gesetzt → Verzeichnis bleibt leer.
    assert seeded_client.get("/api/seal/directory").json()["items"] == []

    # Opt-In an → Eintrag erscheint.
    seeded_client.patch("/api/org/seal-optin", json={"public_seal_optin": True})
    body = seeded_client.get("/api/seal/directory").json()
    assert body["total"] == 1
    item = body["items"][0]
    assert item["name"] == "Pflegedienst Muster GmbH"
    assert item["pruefteil"] == "1a"
    assert item["ampel"] in {"gruen", "gelb"}
    assert item["seal_code"]  # Deep-Link nach /siegel/[code]
    assert item["slug"] == "pflegedienst-muster-gmbh"


def test_directory_excludes_orgs_without_valid_seal(seeded_client):
    """Opt-In allein reicht NICHT — ohne abgeschlossenes, grünes/gelbes Siegel
    bleibt die Org unsichtbar. Sonst stünden „leere" Einträge im SEO-Verzeichnis."""
    # Opt-In an, aber KEIN Assessment komplett → Summary fehlt → nicht listen.
    seeded_client.post("/api/readiness/assessments", json={"title": "T"})
    seeded_client.patch("/api/org/seal-optin", json={"public_seal_optin": True})

    body = seeded_client.get("/api/seal/directory").json()
    assert body["items"] == []


def test_directory_filter_by_pruefteil(seeded_client, second_org_client, db_session):
    """Filter ``pruefteil=1b`` darf NUR stationäre Orgs liefern."""
    # Org 1 (1a): opt-in + gültiges Siegel
    _complete_assessment(seeded_client)
    seeded_client.patch("/api/org/seal-optin", json={"public_seal_optin": True})

    # Org 2 (1b): opt-in + gültiges Siegel
    seed_from_files(db_session)  # zweiter Aufruf ist idempotent
    _complete_assessment(second_org_client)
    second_org_client.patch("/api/org/seal-optin", json={"public_seal_optin": True})

    # Voller Lauf: beide Orgs.
    all_items = seeded_client.get("/api/seal/directory").json()["items"]
    pruefteile = {it["pruefteil"] for it in all_items}
    assert pruefteile == {"1a", "1b"}

    # Filter 1a
    only_1a = seeded_client.get("/api/seal/directory?pruefteil=1a").json()["items"]
    assert {it["pruefteil"] for it in only_1a} == {"1a"}

    # Filter 1b
    only_1b = seeded_client.get("/api/seal/directory?pruefteil=1b").json()["items"]
    assert {it["pruefteil"] for it in only_1b} == {"1b"}


def test_directory_filter_by_bundesland(seeded_client, db_session):
    """PLZ-Heuristik: 80331 (München) → Bayern."""
    _complete_assessment(seeded_client)
    seeded_client.patch("/api/org/seal-optin", json={"public_seal_optin": True})

    # PLZ an die Org schreiben — über das Modell direkt, kein Onboard-Reset.
    org = db_session.query(Organization).filter_by(name="Pflegedienst Muster GmbH").first()
    org.postal_code = "80331"
    org.city = "München"
    db_session.commit()

    bayern = seeded_client.get("/api/seal/directory?bundesland=Bayern").json()
    assert bayern["total"] == 1
    assert bayern["items"][0]["bundesland"] == "Bayern"

    hessen = seeded_client.get("/api/seal/directory?bundesland=Hessen").json()
    assert hessen["items"] == []


def test_bundesland_from_postal_code_robust():
    """Reine Funktion, keine DB — sichert die Heuristik gegen Whitespace,
    leere/zu-kurze Eingaben und liefert für Standard-PLZ richtige Länder."""
    assert seal_service.bundesland_from_postal_code(None) is None
    assert seal_service.bundesland_from_postal_code("") is None
    assert seal_service.bundesland_from_postal_code("1") is None
    assert seal_service.bundesland_from_postal_code(" 10115 ") == "Berlin"
    assert seal_service.bundesland_from_postal_code("80331") == "Bayern"
    assert seal_service.bundesland_from_postal_code("20095") == "Hamburg"
    assert seal_service.bundesland_from_postal_code("28195") == "Bremen"


def test_directory_pagination(seeded_client, db_session):
    """``page_size`` wird respektiert; ``total`` zählt VOR der Page-Cut-Anwendung."""
    _complete_assessment(seeded_client)
    seeded_client.patch("/api/org/seal-optin", json={"public_seal_optin": True})

    body = seeded_client.get("/api/seal/directory?page=1&page_size=1").json()
    assert body["page"] == 1
    assert body["page_size"] == 1
    assert body["total"] == 1
    assert len(body["items"]) == 1


def test_directory_does_not_leak_when_optin_revoked(seeded_client):
    """Nach Abschalten des Opt-In verschwindet die Org SOFORT aus dem Verzeichnis."""
    _complete_assessment(seeded_client)
    seeded_client.patch("/api/org/seal-optin", json={"public_seal_optin": True})
    assert seeded_client.get("/api/seal/directory").json()["total"] == 1

    seeded_client.patch("/api/org/seal-optin", json={"public_seal_optin": False})
    assert seeded_client.get("/api/seal/directory").json()["total"] == 0
