"""P1 §10 — prefill_for_question: Personal-/Stammdaten-Vorbefüllung + None-Fall."""

from __future__ import annotations

from app.models.intake import IntakeQuestion
from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.services import facts_service as fs


def _org(db_session, org_id):
    return db_session.query(Organization).filter(Organization.id == org_id).first()


def test_prefill_from_staff_function(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    db_session.add(
        StaffMember(org_id=org_id, first_name="Q", last_name="MB", functions=["qmb"], is_active=True)
    )
    db_session.commit()
    facts = fs.build_facts(db_session, org_id)

    q = IntakeQuestion(item_id=1, question_key="qmb", prompt="QMB?", input_kind="single", fact_key="staff.has_qmb")
    prefill = fs.prefill_for_question(facts, q)
    assert prefill is not None
    assert prefill["option_keys"] == ["ja"]
    assert prefill["source"] == "staff"
    assert prefill["reason"] == "aus Mitarbeiterstamm"


def test_prefill_from_staff_function_negative(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    facts = fs.build_facts(db_session, org_id)  # keine MA
    q = IntakeQuestion(item_id=1, question_key="qmb", prompt="QMB?", input_kind="single", fact_key="staff.has_qmb")
    prefill = fs.prefill_for_question(facts, q)
    assert prefill["option_keys"] == ["nein"]


def test_prefill_from_org_value(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    _org(db_session, org_id).pflegesoftware = "Vivendi"
    db_session.commit()
    facts = fs.build_facts(db_session, org_id)

    q = IntakeQuestion(item_id=1, question_key="sw", prompt="SW?", input_kind="freetext_struct", fact_key="org.pflegesoftware")
    prefill = fs.prefill_for_question(facts, q)
    assert prefill["value"] == "Vivendi"
    assert prefill["reason"] == "aus Stammdaten"


def test_prefill_none_when_no_rule(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    facts = fs.build_facts(db_session, org_id)
    q = IntakeQuestion(item_id=1, question_key="x", prompt="X?", input_kind="single", fact_key="unbekannt.key")
    assert fs.prefill_for_question(facts, q) is None
    # Frage ganz ohne fact_key → ebenfalls None.
    q2 = IntakeQuestion(item_id=1, question_key="y", prompt="Y?", input_kind="single", fact_key=None)
    assert fs.prefill_for_question(facts, q2) is None


def test_prefill_org_value_none_when_unset(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    facts = fs.build_facts(db_session, org_id)  # pflegesoftware nicht gesetzt
    q = IntakeQuestion(item_id=1, question_key="sw", prompt="SW?", input_kind="freetext_struct", fact_key="org.pflegesoftware")
    assert fs.prefill_for_question(facts, q) is None
