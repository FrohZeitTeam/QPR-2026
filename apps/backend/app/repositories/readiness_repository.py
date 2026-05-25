"""Readiness-Repository — alle Queries hart org-scoped, fremd → None (→ 404)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.readiness import (
    ReadinessAnswer,
    ReadinessAnswerEvidence,
    ReadinessAssessment,
)


# ─── Assessments ─────────────────────────────────────────────────────────────


def create_assessment(
    db: Session,
    *,
    org_id: int,
    version_id: int,
    title: str | None,
    created_by_user_id: int | None,
    pruefjahr: int,
) -> ReadinessAssessment:
    assessment = ReadinessAssessment(
        org_id=org_id,
        version_id=version_id,
        title=title,
        status="in_progress",
        created_by_user_id=created_by_user_id,
        pruefjahr=pruefjahr,
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return assessment


def list_completed_assessments(
    db: Session, org_id: int
) -> list[ReadinessAssessment]:
    """Abgeschlossene Checks (für die Verlaufs-/Jahresansicht), neueste zuerst."""
    return (
        db.query(ReadinessAssessment)
        .filter(
            ReadinessAssessment.org_id == org_id,
            ReadinessAssessment.status == "completed",
        )
        .order_by(ReadinessAssessment.completed_at.desc())
        .all()
    )


def get_assessment(
    db: Session, org_id: int, assessment_id: int
) -> ReadinessAssessment | None:
    """Gibt Assessment zurück — None wenn nicht gefunden oder falsche Org."""
    return (
        db.query(ReadinessAssessment)
        .filter(
            ReadinessAssessment.id == assessment_id,
            ReadinessAssessment.org_id == org_id,
        )
        .one_or_none()
    )


def get_assessment_by_token(
    db: Session, org_id: int, token: str
) -> ReadinessAssessment | None:
    """Wie get_assessment, aber über das öffentliche public_token (URL-Kennung)."""
    return (
        db.query(ReadinessAssessment)
        .filter(
            ReadinessAssessment.public_token == token,
            ReadinessAssessment.org_id == org_id,
        )
        .one_or_none()
    )


def get_active_assessment(
    db: Session, org_id: int
) -> ReadinessAssessment | None:
    """Gibt das erste Assessment mit status='in_progress' zurück (oder None)."""
    return (
        db.query(ReadinessAssessment)
        .filter(
            ReadinessAssessment.org_id == org_id,
            ReadinessAssessment.status == "in_progress",
        )
        .first()
    )


def list_assessments(
    db: Session, org_id: int
) -> list[ReadinessAssessment]:
    return (
        db.query(ReadinessAssessment)
        .filter(ReadinessAssessment.org_id == org_id)
        .order_by(ReadinessAssessment.created_at.desc())
        .all()
    )


def update_assessment(
    db: Session,
    assessment: ReadinessAssessment,
    *,
    title: str | None = None,
    status: str | None = None,
    completed_at: datetime | None = None,
) -> ReadinessAssessment:
    if title is not None:
        assessment.title = title
    if status is not None:
        assessment.status = status
    if completed_at is not None:
        assessment.completed_at = completed_at
    assessment.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(assessment)
    return assessment


# ─── Answers ─────────────────────────────────────────────────────────────────


def upsert_answer(
    db: Session,
    *,
    org_id: int,
    assessment_id: int,
    item_id: int,
    status: str,
    note: str | None,
    user_id: int | None,
    negative_folgen: bool | None = None,
) -> ReadinessAnswer:
    """Erstellt oder aktualisiert eine Antwort (uq_answer_assessment_item)."""
    existing = (
        db.query(ReadinessAnswer)
        .filter(
            ReadinessAnswer.assessment_id == assessment_id,
            ReadinessAnswer.item_id == item_id,
        )
        .one_or_none()
    )
    now = datetime.utcnow()
    if existing is not None:
        existing.status = status
        existing.note = note
        existing.negative_folgen = negative_folgen
        existing.answered_by_user_id = user_id
        existing.answered_at = now
        existing.updated_at = now
        db.commit()
        db.refresh(existing)
        return existing

    answer = ReadinessAnswer(
        org_id=org_id,
        assessment_id=assessment_id,
        item_id=item_id,
        status=status,
        note=note,
        negative_folgen=negative_folgen,
        answered_by_user_id=user_id,
        answered_at=now,
    )
    db.add(answer)
    db.commit()
    db.refresh(answer)
    return answer


def get_answer(
    db: Session, org_id: int, answer_id: int
) -> ReadinessAnswer | None:
    return (
        db.query(ReadinessAnswer)
        .filter(
            ReadinessAnswer.id == answer_id,
            ReadinessAnswer.org_id == org_id,
        )
        .one_or_none()
    )


def list_answers(
    db: Session, org_id: int, assessment_id: int
) -> list[ReadinessAnswer]:
    return (
        db.query(ReadinessAnswer)
        .filter(
            ReadinessAnswer.org_id == org_id,
            ReadinessAnswer.assessment_id == assessment_id,
        )
        .all()
    )


# ─── Evidence ────────────────────────────────────────────────────────────────


def add_evidence(
    db: Session, answer_id: int, document_id: int
) -> ReadinessAnswerEvidence:
    # Idempotent: schon vorhanden → zurückgeben
    existing = (
        db.query(ReadinessAnswerEvidence)
        .filter(
            ReadinessAnswerEvidence.answer_id == answer_id,
            ReadinessAnswerEvidence.document_id == document_id,
        )
        .one_or_none()
    )
    if existing is not None:
        return existing

    ev = ReadinessAnswerEvidence(answer_id=answer_id, document_id=document_id)
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev


def remove_evidence(
    db: Session, answer_id: int, document_id: int
) -> bool:
    """Entfernt Evidence-Verknüpfung. Gibt True zurück wenn gelöscht."""
    ev = (
        db.query(ReadinessAnswerEvidence)
        .filter(
            ReadinessAnswerEvidence.answer_id == answer_id,
            ReadinessAnswerEvidence.document_id == document_id,
        )
        .one_or_none()
    )
    if ev is None:
        return False
    db.delete(ev)
    db.commit()
    return True


def list_evidence(
    db: Session, answer_id: int
) -> list[ReadinessAnswerEvidence]:
    return (
        db.query(ReadinessAnswerEvidence)
        .filter(ReadinessAnswerEvidence.answer_id == answer_id)
        .all()
    )
