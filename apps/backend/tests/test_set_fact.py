"""P1 §10 — set_fact: Upsert, Idempotenz, explizit>abgeleitet, reason persistiert."""

from __future__ import annotations

from app.services import facts_service as fs


def test_set_fact_persists_reason(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    fact = fs.set_fact(
        db_session, org_id, "leistung.medikamentengabe", True,
        source="manuell", confidence=fs.EXPLIZIT, reason="Nutzerangabe im Profil",
    )
    assert fact.reason == "Nutzerangabe im Profil"
    facts = fs.build_facts(db_session, org_id)
    assert facts.provenance("leistung.medikamentengabe").reason == "Nutzerangabe im Profil"


def test_set_fact_idempotent_keeps_valid_at(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    f1 = fs.set_fact(db_session, org_id, "leistung.x", True, source="manuell", reason="r")
    valid_at_1 = f1.valid_at
    f2 = fs.set_fact(db_session, org_id, "leistung.x", True, source="manuell", reason="r")
    # Identischer Stand → keine Mutation, valid_at unverändert.
    assert f2.id == f1.id
    assert f2.valid_at == valid_at_1


def test_set_fact_upsert_single_row(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    fs.set_fact(db_session, org_id, "leistung.x", "a", source="manuell")
    fs.set_fact(db_session, org_id, "leistung.x", "b", source="manuell")
    rows = (
        db_session.query(fs.OrgFact)
        .filter(fs.OrgFact.org_id == org_id, fs.OrgFact.fact_key == "leistung.x")
        .all()
    )
    assert len(rows) == 1
    assert rows[0].value_json == "b"


def test_set_fact_explizit_not_overwritten_by_abgeleitet(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    fs.set_fact(db_session, org_id, "leistung.med", True,
                source="manuell", confidence=fs.EXPLIZIT)
    fs.set_fact(db_session, org_id, "leistung.med", False,
                source="inferiert", confidence=fs.ABGELEITET)
    facts = fs.build_facts(db_session, org_id)
    assert facts.get("leistung.med") is True


def test_apply_derived_facts_respects_explizit(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    fs.set_fact(db_session, org_id, "leistung.a", True,
                source="manuell", confidence=fs.EXPLIZIT)
    written = fs.apply_derived_facts(
        db_session, org_id,
        [
            {"fact_key": "leistung.a", "value": False, "reason": "Regel A"},   # blockiert
            {"fact_key": "leistung.b", "value": True, "reason": "Regel B"},    # neu
            {"value": 1, "reason": "ohne key"},                               # übersprungen
        ],
    )
    assert len(written) == 2  # nur a und b (ohne-key übersprungen)
    facts = fs.build_facts(db_session, org_id)
    assert facts.get("leistung.a") is True          # explizit bleibt
    assert facts.get("leistung.b") is True           # abgeleitet neu gesetzt
    assert facts.provenance("leistung.b").confidence == fs.ABGELEITET
    assert facts.provenance("leistung.b").reason == "Regel B"
