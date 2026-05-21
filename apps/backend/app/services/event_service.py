"""Event-Service — CRUD und Status-Transitions für Ereignisse und Maßnahmen."""

from __future__ import annotations

from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.event import Event, EventAction
from app.repositories import event_repository
from app.repositories.user_repository import get_user_by_id
from app.services import audit_service


def _validate_responsible_user(db: Session, org_id: int, responsible_user_id: int | None) -> None:
    """Stellt sicher, dass ein gesetzter Verantwortlicher zur selben Org gehört
    (verhindert Referenzen auf fremde User-IDs)."""
    if responsible_user_id is None:
        return
    user = get_user_by_id(db, responsible_user_id)
    if user is None or user.org_id != org_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Verantwortliche Person nicht gefunden",
        )


# ─── Events ──────────────────────────────────────────────────────────────────


def create_event(
    db: Session,
    *,
    org_id: int,
    actor_user_id: int,
    event_type: str,
    severity: str,
    occurred_at: datetime,
    title: str,
    description: str,
    sample_person_ref: str | None = None,
    qb_key: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> Event:
    event = event_repository.create_event(
        db,
        org_id=org_id,
        event_type=event_type,
        severity=severity,
        occurred_at=occurred_at,
        title=title,
        description=description,
        sample_person_ref=sample_person_ref,
        qb_key=qb_key,
        reported_by_user_id=actor_user_id,
    )

    audit_service.log(
        db,
        user_id=actor_user_id,
        org_id=org_id,
        action="event.create",
        entity_type="event",
        entity_id=event.id,
        ip_address=ip_address,
        user_agent=user_agent,
        payload={
            "event_type": event_type,
            "severity": severity,
            "qb_key": qb_key,
        },
    )

    return event


def get_event_or_404(db: Session, org_id: int, event_id: int) -> Event:
    event = event_repository.get_event(db, org_id, event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ereignis nicht gefunden",
        )
    return event


def update_event(
    db: Session,
    *,
    org_id: int,
    event_id: int,
    actor_user_id: int,
    fields: dict,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> Event:
    """Aktualisiert ein Ereignis; behandelt Status-Transitions (closed_at) und Audit."""
    # Vor der Änderung: aktuellen Status laden (für Audit-Vergleich)
    existing = event_repository.get_event(db, org_id, event_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ereignis nicht gefunden",
        )

    old_status = existing.status
    new_status = fields.get("status")

    # Status-Transition: closed_at setzen/löschen
    if new_status is not None and new_status != old_status:
        if new_status == "erledigt":
            fields["closed_at"] = datetime.utcnow()
        else:
            # Reaktivierung (z.B. erledigt → offen/in_bearbeitung)
            fields["closed_at"] = None

    event = event_repository.update_event(db, org_id, event_id, **fields)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ereignis nicht gefunden",
        )

    # Basis-Audit
    audit_service.log(
        db,
        user_id=actor_user_id,
        org_id=org_id,
        action="event.update",
        entity_type="event",
        entity_id=event_id,
        ip_address=ip_address,
        user_agent=user_agent,
        # Nur Feldnamen + unkritische Statuswerte loggen — KEINE Freitext-/
        # Pseudonym-Felder (description, title, sample_person_ref) ins Audit.
        payload={"changed_fields": sorted(k for k in fields if k != "closed_at")},
    )

    # Zusätzliches Status-Änderungs-Audit
    if new_status is not None and new_status != old_status:
        audit_service.log(
            db,
            user_id=actor_user_id,
            org_id=org_id,
            action="event.status_change",
            entity_type="event",
            entity_id=event_id,
            ip_address=ip_address,
            user_agent=user_agent,
            payload={"old_status": old_status, "new_status": new_status},
        )

    return event


# ─── EventActions ─────────────────────────────────────────────────────────────


def create_action(
    db: Session,
    *,
    org_id: int,
    event_id: int,
    actor_user_id: int,
    action_text: str,
    responsible_user_id: int | None = None,
    due_date: object = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> EventAction:
    # Sicherstellen, dass das Ereignis zur Org gehört
    get_event_or_404(db, org_id, event_id)
    _validate_responsible_user(db, org_id, responsible_user_id)

    action = event_repository.create_action(
        db,
        org_id=org_id,
        event_id=event_id,
        action_text=action_text,
        responsible_user_id=responsible_user_id,
        due_date=due_date,
    )

    audit_service.log(
        db,
        user_id=actor_user_id,
        org_id=org_id,
        action="event_action.create",
        entity_type="event_action",
        entity_id=action.id,
        ip_address=ip_address,
        user_agent=user_agent,
        payload={"event_id": event_id},
    )

    return action


def update_action(
    db: Session,
    *,
    org_id: int,
    event_id: int,
    action_id: int,
    actor_user_id: int,
    fields: dict,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> EventAction:
    # Sicherstellen, dass das Ereignis zur Org gehört
    get_event_or_404(db, org_id, event_id)
    if "responsible_user_id" in fields:
        _validate_responsible_user(db, org_id, fields["responsible_user_id"])

    action = event_repository.update_action(
        db, org_id, event_id, action_id, **fields
    )
    if action is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Maßnahme nicht gefunden",
        )

    audit_service.log(
        db,
        user_id=actor_user_id,
        org_id=org_id,
        action="event_action.update",
        entity_type="event_action",
        entity_id=action_id,
        ip_address=ip_address,
        user_agent=user_agent,
        # Keine Freitext-Werte (action_text/result_text) ins Audit — nur Feldnamen.
        payload={"event_id": event_id, "changed_fields": sorted(fields.keys())},
    )

    return action
