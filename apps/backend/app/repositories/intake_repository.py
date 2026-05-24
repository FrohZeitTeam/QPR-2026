"""Intake-Repository — Bestandsaufnahme-Fragen (global) + Antworten (org-scoped).

Die Fragen/Optionen/Aktionen sind Katalog-seitig (global, via Seed). Antworten
(`intake_responses`) sind tenant-scoped; alle org-bezogenen Queries filtern hart
auf org_id, fremde IDs → None (→ 404 in der API).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.checklist import ChecklistAspect, ChecklistItem
from app.models.intake import (
    IntakeOption,
    IntakeOptionAction,
    IntakeQuestion,
    IntakeResponse,
)


# ─── Katalog-Fragen (global) ──────────────────────────────────────────────────


def list_questions_for_items(db: Session, item_ids: list[int]) -> list[IntakeQuestion]:
    """Alle Intake-Fragen für die gegebenen checklist_items (sortiert)."""
    if not item_ids:
        return []
    return (
        db.query(IntakeQuestion)
        .filter(IntakeQuestion.item_id.in_(item_ids))
        .order_by(IntakeQuestion.item_id, IntakeQuestion.sort_order, IntakeQuestion.id)
        .all()
    )


def list_options_for_questions(
    db: Session, question_ids: list[int]
) -> list[IntakeOption]:
    if not question_ids:
        return []
    return (
        db.query(IntakeOption)
        .filter(IntakeOption.question_id.in_(question_ids))
        .order_by(IntakeOption.question_id, IntakeOption.sort_order, IntakeOption.id)
        .all()
    )


def list_actions_for_options(
    db: Session, option_ids: list[int]
) -> list[IntakeOptionAction]:
    if not option_ids:
        return []
    return (
        db.query(IntakeOptionAction)
        .filter(IntakeOptionAction.option_id.in_(option_ids))
        .order_by(IntakeOptionAction.option_id, IntakeOptionAction.sort_order)
        .all()
    )


def get_question(db: Session, question_id: int) -> IntakeQuestion | None:
    return db.get(IntakeQuestion, question_id)


def question_in_version(db: Session, question_id: int, version_id: int) -> bool:
    """True, wenn die Frage zu einem Item der gegebenen Katalogversion gehört.

    Schutz analog zu readiness: verhindert Antworten auf Fragen eines anderen
    Prüfteils/einer anderen Version.
    """
    return (
        db.query(IntakeQuestion.id)
        .join(ChecklistItem, ChecklistItem.id == IntakeQuestion.item_id)
        .join(ChecklistAspect, ChecklistAspect.id == ChecklistItem.aspect_id)
        .filter(
            IntakeQuestion.id == question_id,
            ChecklistAspect.version_id == version_id,
        )
        .first()
        is not None
    )


def list_options_for_question(db: Session, question_id: int) -> list[IntakeOption]:
    return (
        db.query(IntakeOption)
        .filter(IntakeOption.question_id == question_id)
        .order_by(IntakeOption.sort_order, IntakeOption.id)
        .all()
    )


# ─── Antworten (tenant-scoped) ────────────────────────────────────────────────


def list_responses(
    db: Session, org_id: int, assessment_id: int
) -> list[IntakeResponse]:
    return (
        db.query(IntakeResponse)
        .filter(
            IntakeResponse.org_id == org_id,
            IntakeResponse.assessment_id == assessment_id,
        )
        .all()
    )


def upsert_response(
    db: Session,
    *,
    org_id: int,
    assessment_id: int,
    question_id: int,
    selected_option_ids: list[int],
    scale_value: int | None,
    freetext: str | None,
    derived_signal: str | None,
    user_id: int | None,
) -> IntakeResponse:
    """Erstellt/aktualisiert eine Antwort (uq_intake_response_assessment_question)."""
    existing = (
        db.query(IntakeResponse)
        .filter(
            IntakeResponse.assessment_id == assessment_id,
            IntakeResponse.question_id == question_id,
        )
        .one_or_none()
    )
    now = datetime.utcnow()
    if existing is not None:
        existing.selected_option_ids = selected_option_ids
        existing.scale_value = scale_value
        existing.freetext = freetext
        existing.derived_signal = derived_signal
        existing.answered_by_user_id = user_id
        existing.answered_at = now
        existing.updated_at = now
        db.commit()
        db.refresh(existing)
        return existing

    response = IntakeResponse(
        org_id=org_id,
        assessment_id=assessment_id,
        question_id=question_id,
        selected_option_ids=selected_option_ids,
        scale_value=scale_value,
        freetext=freetext,
        derived_signal=derived_signal,
        answered_by_user_id=user_id,
        answered_at=now,
    )
    db.add(response)
    db.commit()
    db.refresh(response)
    return response
