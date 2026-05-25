"""P1 §10 — facts_from_intake: Propagation, Fragen ohne fact_key ignoriert, idempotent."""

from __future__ import annotations

from datetime import date

from app.models.checklist import ChecklistAspect, ChecklistItem, ChecklistVersion
from app.models.intake import IntakeQuestion, IntakeResponse, OrgFact
from app.models.readiness import ReadinessAssessment
from app.services import facts_service as fs


def _setup(db_session, org_id):
    cv = ChecklistVersion(pruefteil="1a", version="t", valid_from=date(2026, 1, 1), is_active=True)
    db_session.add(cv)
    db_session.flush()
    aspect = ChecklistAspect(
        version_id=cv.id, qb_key="QB5", qb_title="QB5",
        aspect_code="QB5.3", aspect_title="A", sort_order=0,
    )
    db_session.add(aspect)
    db_session.flush()
    item = ChecklistItem(aspect_id=aspect.id, item_code="QB5.3.1", text="Item", sort_order=0)
    db_session.add(item)
    db_session.flush()
    q_with = IntakeQuestion(
        item_id=item.id, question_key="risk", prompt="Risiko?",
        input_kind="single", fact_key="risikoerfassung",
    )
    q_without = IntakeQuestion(
        item_id=item.id, question_key="frei", prompt="Frei?",
        input_kind="freetext_struct", fact_key=None,
    )
    db_session.add_all([q_with, q_without])
    db_session.flush()
    a = ReadinessAssessment(org_id=org_id, version_id=cv.id, status="in_progress")
    db_session.add(a)
    db_session.flush()
    r_with = IntakeResponse(
        org_id=org_id, assessment_id=a.id, question_id=q_with.id,
        selected_option_ids=[], freetext="vorhanden", derived_signal="stark",
    )
    r_without = IntakeResponse(
        org_id=org_id, assessment_id=a.id, question_id=q_without.id,
        selected_option_ids=[], freetext="text",
    )
    db_session.add_all([r_with, r_without])
    db_session.commit()
    return a, item, q_with, r_with


def test_facts_from_intake_propagates_only_with_fact_key(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    a, item, q_with, r_with = _setup(db_session, org_id)

    written = fs.facts_from_intake(db_session, org_id, a.id)
    assert len(written) == 1  # nur die Frage MIT fact_key

    row = (
        db_session.query(OrgFact)
        .filter(OrgFact.org_id == org_id, OrgFact.fact_key == "intake.risikoerfassung")
        .one()
    )
    assert row.source == "intake"
    assert row.source_ref_id == r_with.id
    assert row.confidence == fs.EXPLIZIT
    assert row.reason == "aus Frage QB5.3.1/risk"

    facts = fs.build_facts(db_session, org_id)
    assert facts.get("intake.risikoerfassung")["signal"] == "stark"


def test_facts_from_intake_idempotent(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    a, *_ = _setup(db_session, org_id)

    fs.facts_from_intake(db_session, org_id, a.id)
    fs.facts_from_intake(db_session, org_id, a.id)  # Re-Trigger

    rows = (
        db_session.query(OrgFact)
        .filter(OrgFact.org_id == org_id, OrgFact.fact_key == "intake.risikoerfassung")
        .all()
    )
    assert len(rows) == 1  # kein Duplikat (UNIQUE + Idempotenz)
