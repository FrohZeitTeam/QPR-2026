"""P1 §9.6/§9.7 — API-Tests: GET/PUT /api/org/facts (Allowlist + 422) + Katalog-prefill."""

from __future__ import annotations

import pytest

from app.models.staff_member import StaffMember
from seed.seed_checklists import seed_from_files
from seed.seed_intake import seed_intake


def test_get_org_facts_returns_filtered_view(client, onboarded_org):
    r = client.get("/api/org/facts")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["org_id"] == onboarded_org["org_id"]
    keys = {f["fact_key"] for f in data["facts"]}
    assert "org.name" in keys
    # Allowlist: keine Kontakt-PII über das Nötige hinaus, keine Billing/Stripe-Keys.
    assert "org.contact_email" not in keys
    assert "org.phone" not in keys
    assert not any(k.startswith("billing") or k.startswith("stripe") for k in keys)
    # Provenienz im View vorhanden.
    org_name = next(f for f in data["facts"] if f["fact_key"] == "org.name")
    assert org_name["source"] == "stammdaten"


def test_get_org_facts_prefix_filter(client, onboarded_org):
    r = client.get("/api/org/facts", params={"prefix": "staff."})
    assert r.status_code == 200
    keys = {f["fact_key"] for f in r.json()["facts"]}
    assert keys and all(k.startswith("staff.") for k in keys)


def test_put_org_fact_sets_manuell_explizit(client, onboarded_org):
    r = client.put(
        "/api/org/facts/leistung.medikamentengabe",
        json={"value": True, "reason": "im Profil bestätigt"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["fact_key"] == "leistung.medikamentengabe"
    assert body["value"] is True
    assert body["source"] == "manuell"
    assert body["confidence"] == "explizit"
    assert body["reason"] == "im Profil bestätigt"

    # Persistiert: erscheint in der GET-Sicht.
    facts = client.get("/api/org/facts").json()["facts"]
    assert any(f["fact_key"] == "leistung.medikamentengabe" for f in facts)


def test_put_org_fact_rejects_non_allowlisted_key(client, onboarded_org):
    r = client.put("/api/org/facts/billing.stripe_customer", json={"value": "cus_x"})
    assert r.status_code == 422


def test_put_org_fact_rejects_denylisted_pii_key(client, onboarded_org):
    r = client.put("/api/org/facts/org.contact_email", json={"value": "x@y.de"})
    assert r.status_code == 422


@pytest.fixture()
def seeded_client(client, onboarded_org, db_session):
    seed_from_files(db_session)
    seed_intake(db_session)
    return client


def test_catalog_active_has_prefill_field(seeded_client, onboarded_org, db_session):
    # QMB im Stamm → Vorbefüllung sollte ableitbar sein, falls eine Frage darauf zeigt.
    db_session.add(
        StaffMember(org_id=onboarded_org["org_id"], first_name="Q", last_name="MB",
                    functions=["qmb"], is_active=True)
    )
    db_session.commit()

    r = seeded_client.get("/api/catalog/active")
    assert r.status_code == 200, r.text
    data = r.json()

    # Das prefill-Feld existiert je intake-Frage (additiv), default null.
    found_question = False
    for aspect in data["aspects"]:
        for item in aspect["items"]:
            for q in item.get("intake_questions", []):
                found_question = True
                assert "prefill" in q  # Feld vorhanden (Wert darf null sein)
    assert found_question, "Katalog enthält keine intake-Fragen (Seed?)"
