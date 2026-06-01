"""Tests für das QM-Prüfsiegel (app/api/seal.py, #18)."""

from __future__ import annotations

import pytest

from seed.seed_checklists import seed_from_files


@pytest.fixture()
def seeded_client(client, db_session, onboarded_org):
    seed_from_files(db_session)
    return client


_POSITIVE_BY_TYP = {
    "ABCD": "erfuellt",  # → A (volle Erfüllung)
    "binaer": "ja",
    "freitext": "erfuellt",  # akzeptiert, wirkt aber nicht auf den Score
}


def _answer_all_assessable(client, assessment_id: int) -> None:
    """Antwortet ALLE bewertbaren Items eines Assessments positiv.

    Issue #103: Das Siegel verlangt ≥80% Bearbeitungsstand. Tests, die ein
    gültiges Siegel brauchen, müssen also faktisch alle Items beantworten —
    sonst greift das neue Min-Schwellwert-Gate (genau richtig so).

    Der zulässige Status ist je Bewertungstyp unterschiedlich (siehe Engine):
    ABCD → ``erfuellt`` (= A), binaer → ``ja``. Falscher Status liefert 422.
    """
    catalog = client.get("/api/catalog/active").json()
    for aspect in catalog["aspects"]:
        typ = aspect.get("bewertungstyp") or "ABCD"
        status = _POSITIVE_BY_TYP.get(typ, "erfuellt")
        for item in aspect["items"]:
            client.put(
                f"/api/readiness/assessments/{assessment_id}/answers/{item['id']}",
                json={"status": status},
            )


def test_seal_404_without_assessment(client, onboarded_org):
    """Ohne Bestandsaufnahme gibt es noch kein Siegel."""
    assert client.get("/api/seal").status_code == 404


def test_seal_not_eligible_while_in_progress(seeded_client):
    """Eine laufende (nicht abgeschlossene) Bestandsaufnahme ist nicht siegelfähig."""
    a = seeded_client.post("/api/readiness/assessments", json={"title": "T"}).json()
    r = seeded_client.get("/api/seal").json()
    assert r["eligible"] is False
    assert r["code"] == a["public_token"]


def test_seal_eligible_after_complete_and_public_verify(seeded_client):
    """Abgeschlossen + kein roter Bereich + ≥80% Bearbeitungsstand → gültiges
    Siegel, öffentlich verifizierbar (Issue #103-konform)."""
    a = seeded_client.post("/api/readiness/assessments", json={"title": "T"}).json()
    _answer_all_assessable(seeded_client, a["id"])
    assert seeded_client.post(f"/api/readiness/assessments/{a['id']}/complete").status_code == 200

    seal = seeded_client.get("/api/seal").json()
    assert seal["eligible"] is True
    code = seal["code"]

    # Öffentliche Verifikation OHNE Login (frischer Client ohne Cookie):
    pub = seeded_client.get(f"/api/seal/verify/{code}").json()
    assert pub["valid"] is True
    assert pub["org_name"]

    bogus = seeded_client.get("/api/seal/verify/does-not-exist").json()
    assert bogus["valid"] is False


def test_seal_verify_payload_contract_for_metadata(seeded_client):
    """Die öffentliche /api/seal/verify-Antwort muss alle Felder enthalten, die
    die Server-Component-Siegel-Seite (#226) für Title/OG-Tags rendert:
    org_name + pruefteil + stand. Wenn das jemand ändert, knallt es hier statt
    erst beim Crawler."""
    a = seeded_client.post("/api/readiness/assessments", json={"title": "T"}).json()
    _answer_all_assessable(seeded_client, a["id"])
    assert seeded_client.post(f"/api/readiness/assessments/{a['id']}/complete").status_code == 200

    code = seeded_client.get("/api/seal").json()["code"]
    pub = seeded_client.get(f"/api/seal/verify/{code}").json()

    # Vertrag mit dem Frontend (apps/web/lib/types.ts → SealVerify):
    assert set(pub.keys()) >= {"valid", "org_name", "pruefteil", "stand"}
    assert pub["valid"] is True
    assert isinstance(pub["org_name"], str) and pub["org_name"]
    # pruefteil darf null sein (z. B. Mischbetriebe), Stand ist ISO-Datum als String.
    assert pub["pruefteil"] in {None, "1a", "1b"}
    assert pub["stand"] is None or isinstance(pub["stand"], str)
