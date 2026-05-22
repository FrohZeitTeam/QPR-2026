"""Ereignis-/Risikolog-Endpunkte — prefix /api/events."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_usable_org
from app.db.session import get_db
from app.repositories import event_repository
from app.schemas.event import (
    EventActionCreateRequest,
    EventActionResponse,
    EventActionUpdateRequest,
    EventCreateRequest,
    EventResponse,
    EventUpdateRequest,
)
from app.services import event_service

router = APIRouter(prefix="/api/events", tags=["events"])


def _req_meta(request: Request) -> tuple[str | None, str | None]:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return ip, ua


def _build_event_response(db: Session, org_id: int, event_id: int) -> EventResponse:
    """Lädt Event + Actions und baut die Response zusammen."""
    event = event_repository.get_event(db, org_id, event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ereignis nicht gefunden",
        )
    actions = event_repository.list_actions(db, org_id, event_id)
    resp = EventResponse.model_validate(event)
    resp.actions = [EventActionResponse.model_validate(a) for a in actions]
    return resp


# ─── LIST ─────────────────────────────────────────────────────────────────────


@router.get("", response_model=list[EventResponse])
def list_events(
    status: str | None = Query(default=None),
    event_type: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    events = event_repository.list_events(
        db,
        ctx.org_id,
        status=status,
        event_type=event_type,
        severity=severity,
    )
    result = []
    for ev in events:
        actions = event_repository.list_actions(db, ctx.org_id, ev.id)
        resp = EventResponse.model_validate(ev)
        resp.actions = [EventActionResponse.model_validate(a) for a in actions]
        result.append(resp)
    return result


# ─── CREATE ───────────────────────────────────────────────────────────────────


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreateRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    ip, ua = _req_meta(request)
    event = event_service.create_event(
        db,
        org_id=ctx.org_id,
        actor_user_id=ctx.user.id,
        event_type=payload.event_type,
        severity=payload.severity,
        occurred_at=payload.occurred_at,
        title=payload.title,
        description=payload.description,
        sample_person_ref=payload.sample_person_ref,
        qb_key=payload.qb_key,
        ip_address=ip,
        user_agent=ua,
    )
    return _build_event_response(db, ctx.org_id, event.id)


# ─── GET ──────────────────────────────────────────────────────────────────────


@router.get("/{event_id}", response_model=EventResponse)
def get_event(
    event_id: int,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    return _build_event_response(db, ctx.org_id, event_id)


# ─── PATCH ────────────────────────────────────────────────────────────────────


@router.patch("/{event_id}", response_model=EventResponse)
def patch_event(
    event_id: int,
    payload: EventUpdateRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    ip, ua = _req_meta(request)
    fields = {
        k: v
        for k, v in payload.model_dump().items()
        if k in payload.model_fields_set
    }
    event_service.update_event(
        db,
        org_id=ctx.org_id,
        event_id=event_id,
        actor_user_id=ctx.user.id,
        fields=fields,
        ip_address=ip,
        user_agent=ua,
    )
    return _build_event_response(db, ctx.org_id, event_id)


# ─── ACTIONS: CREATE ──────────────────────────────────────────────────────────


@router.post(
    "/{event_id}/actions",
    response_model=EventActionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_action(
    event_id: int,
    payload: EventActionCreateRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    ip, ua = _req_meta(request)
    action = event_service.create_action(
        db,
        org_id=ctx.org_id,
        event_id=event_id,
        actor_user_id=ctx.user.id,
        action_text=payload.action_text,
        responsible_user_id=payload.responsible_user_id,
        due_date=payload.due_date,
        ip_address=ip,
        user_agent=ua,
    )
    return action


# ─── ACTIONS: PATCH ───────────────────────────────────────────────────────────


@router.patch("/{event_id}/actions/{action_id}", response_model=EventActionResponse)
def patch_action(
    event_id: int,
    action_id: int,
    payload: EventActionUpdateRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    ip, ua = _req_meta(request)
    fields = {
        k: v
        for k, v in payload.model_dump().items()
        if k in payload.model_fields_set
    }
    action = event_service.update_action(
        db,
        org_id=ctx.org_id,
        event_id=event_id,
        action_id=action_id,
        actor_user_id=ctx.user.id,
        fields=fields,
        ip_address=ip,
        user_agent=ua,
    )
    return action
