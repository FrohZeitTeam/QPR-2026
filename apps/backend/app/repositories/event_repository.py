"""Event-Repository — alle Queries sind hart org-scoped."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.event import Event, EventAction

_UNSET = object()  # Sentinel für "Feld nicht übergeben"


# ─── Events ──────────────────────────────────────────────────────────────────


def create_event(
    db: Session,
    *,
    org_id: int,
    event_type: str,
    severity: str,
    occurred_at: datetime,
    title: str,
    description: str,
    sample_person_ref: str | None = None,
    qb_key: str | None = None,
    reported_by_user_id: int | None = None,
) -> Event:
    event = Event(
        org_id=org_id,
        event_type=event_type,
        severity=severity,
        occurred_at=occurred_at,
        title=title,
        description=description,
        sample_person_ref=sample_person_ref,
        qb_key=qb_key,
        status="offen",
        reported_by_user_id=reported_by_user_id,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def get_event(db: Session, org_id: int, event_id: int) -> Event | None:
    """Gibt ein Ereignis zurück — nur innerhalb der Org."""
    return (
        db.query(Event)
        .filter(
            Event.id == event_id,
            Event.org_id == org_id,
        )
        .one_or_none()
    )


def list_events(
    db: Session,
    org_id: int,
    *,
    status: str | None = None,
    event_type: str | None = None,
    severity: str | None = None,
) -> list[Event]:
    """Listet Ereignisse der Org mit optionalen Filtern."""
    q = db.query(Event).filter(Event.org_id == org_id)
    if status is not None:
        q = q.filter(Event.status == status)
    if event_type is not None:
        q = q.filter(Event.event_type == event_type)
    if severity is not None:
        q = q.filter(Event.severity == severity)
    return q.order_by(Event.occurred_at.desc()).all()


def update_event(
    db: Session,
    org_id: int,
    event_id: int,
    *,
    event_type: object = _UNSET,
    severity: object = _UNSET,
    occurred_at: object = _UNSET,
    title: object = _UNSET,
    description: object = _UNSET,
    sample_person_ref: object = _UNSET,
    qb_key: object = _UNSET,
    status: object = _UNSET,
    closed_at: object = _UNSET,
) -> Event | None:
    """Aktualisiert ein Ereignis — gibt None zurück wenn nicht gefunden."""
    event = get_event(db, org_id, event_id)
    if event is None:
        return None
    if event_type is not _UNSET:
        event.event_type = event_type  # type: ignore[assignment]
    if severity is not _UNSET:
        event.severity = severity  # type: ignore[assignment]
    if occurred_at is not _UNSET:
        event.occurred_at = occurred_at  # type: ignore[assignment]
    if title is not _UNSET:
        event.title = title  # type: ignore[assignment]
    if description is not _UNSET:
        event.description = description  # type: ignore[assignment]
    if sample_person_ref is not _UNSET:
        event.sample_person_ref = sample_person_ref  # type: ignore[assignment]
    if qb_key is not _UNSET:
        event.qb_key = qb_key  # type: ignore[assignment]
    if status is not _UNSET:
        event.status = status  # type: ignore[assignment]
    if closed_at is not _UNSET:
        event.closed_at = closed_at  # type: ignore[assignment]
    event.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(event)
    return event


# ─── EventActions ─────────────────────────────────────────────────────────────


def create_action(
    db: Session,
    *,
    org_id: int,
    event_id: int,
    action_text: str,
    responsible_user_id: int | None = None,
    due_date: object = None,
) -> EventAction:
    action = EventAction(
        org_id=org_id,
        event_id=event_id,
        action_text=action_text,
        responsible_user_id=responsible_user_id,
        due_date=due_date,  # type: ignore[arg-type]
    )
    db.add(action)
    db.commit()
    db.refresh(action)
    return action


def get_action(
    db: Session,
    org_id: int,
    event_id: int,
    action_id: int,
) -> EventAction | None:
    """Gibt eine Maßnahme zurück — org- und event-scoped."""
    return (
        db.query(EventAction)
        .filter(
            EventAction.id == action_id,
            EventAction.event_id == event_id,
            EventAction.org_id == org_id,
        )
        .one_or_none()
    )


def list_actions(
    db: Session,
    org_id: int,
    event_id: int,
) -> list[EventAction]:
    """Listet alle Maßnahmen eines Ereignisses — org-scoped."""
    return (
        db.query(EventAction)
        .filter(
            EventAction.event_id == event_id,
            EventAction.org_id == org_id,
        )
        .order_by(EventAction.created_at.asc())
        .all()
    )


def update_action(
    db: Session,
    org_id: int,
    event_id: int,
    action_id: int,
    *,
    action_text: object = _UNSET,
    responsible_user_id: object = _UNSET,
    due_date: object = _UNSET,
    done_at: object = _UNSET,
    result_text: object = _UNSET,
) -> EventAction | None:
    """Aktualisiert eine Maßnahme — gibt None zurück wenn nicht gefunden."""
    action = get_action(db, org_id, event_id, action_id)
    if action is None:
        return None
    if action_text is not _UNSET:
        action.action_text = action_text  # type: ignore[assignment]
    if responsible_user_id is not _UNSET:
        action.responsible_user_id = responsible_user_id  # type: ignore[assignment]
    if due_date is not _UNSET:
        action.due_date = due_date  # type: ignore[assignment]
    if done_at is not _UNSET:
        action.done_at = done_at  # type: ignore[assignment]
    if result_text is not _UNSET:
        action.result_text = result_text  # type: ignore[assignment]
    action.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(action)
    return action
