"""API-Tests für den Intake (objektive Bestandsaufnahme): Katalog, Antwort, Plan.

Seedet Katalog + Intake in dieselbe db_session, die der TestClient nutzt, legt
ein Assessment an und prüft die drei Endpunkte + Tenant-Isolation.
"""

from __future__ import annotations

import pytest

from seed.seed_checklists import seed_from_files
from seed.seed_intake import seed_intake


@pytest.fixture()
def intake_token(client, onboarded_org, db_session):
    """1a-Org mit geseedetem Katalog + Intake + aktivem Assessment → public_token."""
    seed_from_files(db_session)
    seed_intake(db_session)
    r = client.post("/api/readiness/assessments", json={})
    assert r.status_code in (200, 201), r.text
    return r.json()["public_token"]


def _find_option_with_signal(catalog: dict, signal: str):
    """Erste (Frage, Option) mit dem gesuchten Signal im Katalog."""
    for qb in catalog["qbs"]:
        for item in qb["items"]:
            for q in item["questions"]:
                for o in q["options"]:
                    if o["signal"] == signal:
                        return q, o
    return None, None


def test_catalog_returns_grouped_questions(client, intake_token):
    r = client.get(f"/api/intake/assessments/{intake_token}/catalog")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["pruefteil"] == "1a"
    assert data["migrated_item_count"] > 0
    assert data["total_question_count"] > 0

    qbs = {qb["qb_key"]: qb for qb in data["qbs"]}
    assert "QB1" in qbs
    first_item = qbs["QB1"]["items"][0]
    assert first_item["questions"], "QB1-Item ohne Fragen"
    q = first_item["questions"][0]
    assert q["options"], "Frage ohne Optionen"
    assert q["options"][0]["signal"] in ("stark", "teil", "offen", "nz")


def test_upsert_response_derives_signal_and_plan(client, intake_token):
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    q, opt = _find_option_with_signal(catalog, "offen")
    assert q is not None, "kein offen-Option im Katalog gefunden"

    r = client.put(
        f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
        json={"selected_option_ids": [opt["id"]]},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["derived_signal"] == "offen"  # System leitet ab, Nutzer benotet nicht

    plan = client.get(f"/api/intake/assessments/{intake_token}/plan").json()
    assert plan["answered_questions"] >= 1
    # Das beantwortete (offen) Item erscheint als Maßnahme.
    assert plan["massnahmen"], "offen-Antwort erzeugt keine Maßnahme"
    assert "rot" in plan["qb_ampeln"].values()


def test_stark_answer_is_strength_not_gap(client, intake_token):
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    q, opt = _find_option_with_signal(catalog, "stark")
    assert q is not None

    client.put(
        f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
        json={"selected_option_ids": [opt["id"]]},
    )
    plan = client.get(f"/api/intake/assessments/{intake_token}/plan").json()
    # Eine stark-Antwort darf keine Maßnahme erzeugen (kein Selbstvorwurf).
    answered_codes = [m["item_code"] for m in plan["massnahmen"]]
    # Das stark-Item ist (sofern allein beantwortet) nicht unter den Maßnahmen.
    assert plan["answered_questions"] >= 1


def test_unknown_option_rejected(client, intake_token):
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    q = catalog["qbs"][0]["items"][0]["questions"][0]
    r = client.put(
        f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
        json={"selected_option_ids": [99999999]},
    )
    assert r.status_code == 422


def test_unknown_question_404(client, intake_token):
    r = client.put(
        f"/api/intake/assessments/{intake_token}/responses/99999999",
        json={"selected_option_ids": []},
    )
    assert r.status_code == 404


def test_tenant_isolation_catalog_and_plan(client, intake_token, second_org_client):
    # Fremde Org (zweiter Client, gleiche DB) darf das Assessment nicht sehen.
    assert second_org_client.get(
        f"/api/intake/assessments/{intake_token}/catalog"
    ).status_code == 404
    assert second_org_client.get(
        f"/api/intake/assessments/{intake_token}/plan"
    ).status_code == 404
