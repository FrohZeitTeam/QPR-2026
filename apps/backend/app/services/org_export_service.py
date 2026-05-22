"""DSGVO-Datenexport (Art. 15/20) für eine Organisation.

Baut ein vollständiges, org-scopiertes JSON-Dict aller Daten zusammen.
Keine sensiblen Secrets (password_hash, token_hash) werden exportiert.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.document import Document
from app.models.event import Event, EventAction
from app.models.organization import Organization
from app.models.readiness import ReadinessAnswer, ReadinessAnswerEvidence, ReadinessAssessment
from app.models.user import User


def _dt(v: datetime | date | None) -> str | None:
    return v.isoformat() if v is not None else None


def _export_organization(org: Organization) -> dict[str, Any]:
    return {
        "id": org.id,
        "name": org.name,
        "pruefteil": org.pruefteil,
        "ik_number": org.ik_number,
        "street": org.street,
        "postal_code": org.postal_code,
        "city": org.city,
        "country": org.country,
        "contact_email": org.contact_email,
        "subscription_tier": org.subscription_tier,
        "is_active": org.is_active,
        "created_at": _dt(org.created_at),
        "updated_at": _dt(org.updated_at),
        "deleted_at": _dt(org.deleted_at),
    }


def _export_user(u: User) -> dict[str, Any]:
    """Exportiert User-Daten OHNE password_hash."""
    return {
        "id": u.id,
        "org_id": u.org_id,
        "email": u.email,
        "phone": u.phone,
        "first_name": u.first_name,
        "last_name": u.last_name,
        "role": u.role,
        "is_active": u.is_active,
        "created_at": _dt(u.created_at),
        "updated_at": _dt(u.updated_at),
        "deleted_at": _dt(u.deleted_at),
    }


def _export_document(d: Document) -> dict[str, Any]:
    """Exportiert Dokument-Metadaten (KEIN Dateiinhalt, KEIN storage_key)."""
    return {
        "id": d.id,
        "org_id": d.org_id,
        "qb_key": d.qb_key,
        "doc_type": d.doc_type,
        "title": d.title,
        "original_filename": d.original_filename,
        # storage_key wird nicht exportiert (interne Implementierungsdetail)
        "content_type": d.content_type,
        "size_bytes": d.size_bytes,
        "sha256": d.sha256,
        "valid_from": _dt(d.valid_from),
        "valid_until": _dt(d.valid_until),
        "uploaded_by_user_id": d.uploaded_by_user_id,
        "deleted_at": _dt(d.deleted_at),
        "created_at": _dt(d.created_at),
        "updated_at": _dt(d.updated_at),
    }


def _export_event(e: Event) -> dict[str, Any]:
    return {
        "id": e.id,
        "org_id": e.org_id,
        "event_type": e.event_type,
        "severity": e.severity,
        "occurred_at": _dt(e.occurred_at),
        "sample_person_ref": e.sample_person_ref,
        "qb_key": e.qb_key,
        "title": e.title,
        "description": e.description,
        "status": e.status,
        "reported_by_user_id": e.reported_by_user_id,
        "closed_at": _dt(e.closed_at),
        "created_at": _dt(e.created_at),
        "updated_at": _dt(e.updated_at),
    }


def _export_event_action(a: EventAction) -> dict[str, Any]:
    return {
        "id": a.id,
        "org_id": a.org_id,
        "event_id": a.event_id,
        "action_text": a.action_text,
        "responsible_user_id": a.responsible_user_id,
        "due_date": _dt(a.due_date),
        "done_at": _dt(a.done_at),
        "result_text": a.result_text,
        "created_at": _dt(a.created_at),
        "updated_at": _dt(a.updated_at),
    }


def _export_assessment(a: ReadinessAssessment) -> dict[str, Any]:
    return {
        "id": a.id,
        "org_id": a.org_id,
        "version_id": a.version_id,
        "title": a.title,
        "status": a.status,
        "created_by_user_id": a.created_by_user_id,
        "completed_at": _dt(a.completed_at),
        "created_at": _dt(a.created_at),
        "updated_at": _dt(a.updated_at),
    }


def _export_answer(a: ReadinessAnswer) -> dict[str, Any]:
    return {
        "id": a.id,
        "org_id": a.org_id,
        "assessment_id": a.assessment_id,
        "item_id": a.item_id,
        "status": a.status,
        "note": a.note,
        "answered_by_user_id": a.answered_by_user_id,
        "answered_at": _dt(a.answered_at),
        "created_at": _dt(a.created_at),
        "updated_at": _dt(a.updated_at),
    }


def _export_evidence(e: ReadinessAnswerEvidence) -> dict[str, Any]:
    return {
        "id": e.id,
        "answer_id": e.answer_id,
        "document_id": e.document_id,
    }


def _export_audit_log(a: AuditLog) -> dict[str, Any]:
    """Exportiert Audit-Log-Einträge — KEIN token_hash oder password_hash."""
    return {
        "id": a.id,
        "user_id": a.user_id,
        "org_id": a.org_id,
        "action": a.action,
        "entity_type": a.entity_type,
        "entity_id": a.entity_id,
        "ip_address": a.ip_address,
        "created_at": _dt(a.created_at),
        # payload_json wird exportiert, enthält aber laut Architektur keine Secrets
        "payload": a.payload_json,
    }


def build_export(db: Session, org_id: int) -> dict[str, Any]:
    """Erstellt den vollständigen DSGVO-Export für eine Organisation.

    Alle Daten sind strikt org_id-gefiltert. Keine sensiblen Secrets
    (password_hash, token_hash) werden exportiert.
    """
    org = db.get(Organization, org_id)

    # Members (alle, inkl. inaktive — DSGVO-Export muss vollständig sein)
    members = (
        db.query(User)
        .filter(User.org_id == org_id)
        .order_by(User.id)
        .all()
    )

    # Documents (inkl. soft-deleted)
    documents = (
        db.query(Document)
        .filter(Document.org_id == org_id)
        .order_by(Document.id)
        .all()
    )

    # Events
    events = (
        db.query(Event)
        .filter(Event.org_id == org_id)
        .order_by(Event.id)
        .all()
    )

    # Event-Actions (org-scoped)
    event_actions = (
        db.query(EventAction)
        .filter(EventAction.org_id == org_id)
        .order_by(EventAction.id)
        .all()
    )

    # Readiness Assessments
    assessments = (
        db.query(ReadinessAssessment)
        .filter(ReadinessAssessment.org_id == org_id)
        .order_by(ReadinessAssessment.id)
        .all()
    )

    # Readiness Answers (org-scoped)
    answers = (
        db.query(ReadinessAnswer)
        .filter(ReadinessAnswer.org_id == org_id)
        .order_by(ReadinessAnswer.id)
        .all()
    )

    # Readiness Answer Evidence (via assessment_id → answer_id)
    answer_ids = [a.id for a in answers]
    evidence_list = []
    if answer_ids:
        evidence_list = (
            db.query(ReadinessAnswerEvidence)
            .filter(ReadinessAnswerEvidence.answer_id.in_(answer_ids))
            .order_by(ReadinessAnswerEvidence.id)
            .all()
        )

    # Audit Logs (org-scoped)
    audit_logs = (
        db.query(AuditLog)
        .filter(AuditLog.org_id == org_id)
        .order_by(AuditLog.id)
        .all()
    )

    return {
        "export_version": "1.0",
        "exported_at": datetime.utcnow().isoformat(),
        "org_id": org_id,
        "organization": _export_organization(org) if org else None,
        "members": [_export_user(u) for u in members],
        "documents": [_export_document(d) for d in documents],
        "events": [_export_event(e) for e in events],
        "event_actions": [_export_event_action(a) for a in event_actions],
        "readiness_assessments": [_export_assessment(a) for a in assessments],
        "readiness_answers": [_export_answer(a) for a in answers],
        "readiness_answer_evidence": [_export_evidence(e) for e in evidence_list],
        "audit_logs": [_export_audit_log(a) for a in audit_logs],
    }
