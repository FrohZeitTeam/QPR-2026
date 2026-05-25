"""KI-Fachgespräch-Simulator — prefix /api/fachgespraech (Projekt P8).

Dialogbasiertes Prüfungs-Sparring: die KI stellt prüfungstypische Fachfragen je QB,
bewertet die Antwort gegen den Katalog-Soll-Maßstab und gibt begründetes Feedback.

Alle Endpunkte sind org-scoped (Cross-Tenant → 404). KI-getriebene Endpunkte sind
rate-limitiert. Ohne API-Key liefern sie ein echtes 503 (kein Stub-Gespräch).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, require_usable_org
from app.core.rate_limit import limiter
from app.db.session import get_db
from app.models.fachgespraech import FachgespraechSession
from app.repositories.organization_repository import get_organization_by_id
from app.schemas.fachgespraech import (
    AnswerRequest,
    AnswerResponse,
    FinishResponse,
    OptionsResponse,
    SessionCreateRequest,
    SessionDetailResponse,
    SessionSummary,
    StartSessionResponse,
    TurnResponse,
)
from app.services import fachgespraech_service

router = APIRouter(prefix="/api/fachgespraech", tags=["fachgespraech"])


def _load_session(db: Session, org_id: int, session_id: int) -> FachgespraechSession:
    """Lädt eine Session org-scoped — fremde/nicht existente Org → 404."""
    session = (
        db.query(FachgespraechSession)
        .filter(
            FachgespraechSession.id == session_id,
            FachgespraechSession.org_id == org_id,
        )
        .first()
    )
    if session is None:
        raise HTTPException(status_code=404, detail="Session nicht gefunden")
    return session


def _turns(db: Session, session_id: int) -> list:
    from app.models.fachgespraech import FachgespraechTurn

    return (
        db.query(FachgespraechTurn)
        .filter(FachgespraechTurn.session_id == session_id)
        .order_by(FachgespraechTurn.seq)
        .all()
    )


@router.get("/optionen", response_model=OptionsResponse)
def get_optionen(
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    org = get_organization_by_id(db, ctx.org_id)
    pruefteil = org.pruefteil if org else "1a"
    return fachgespraech_service.list_options(db, pruefteil)


@router.post(
    "/sessions",
    response_model=StartSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("10/minute")
def start_session(
    payload: SessionCreateRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    org = get_organization_by_id(db, ctx.org_id)
    pruefteil = org.pruefteil if org else "1a"
    session, turn = fachgespraech_service.start_session(
        db,
        org_id=ctx.org_id,
        user_id=ctx.user.id,
        pruefteil=pruefteil,
        qb_key=payload.qb_key,
        mode=payload.mode,
    )
    return StartSessionResponse(
        session=SessionSummary.model_validate(session),
        frage=TurnResponse.model_validate(turn),
        disclaimer=fachgespraech_service.DISCLAIMER,
    )


@router.get("/sessions", response_model=list[SessionSummary])
def list_sessions(
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(FachgespraechSession)
        .filter(FachgespraechSession.org_id == ctx.org_id)
        .order_by(FachgespraechSession.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [SessionSummary.model_validate(s) for s in rows]


@router.get("/sessions/{session_id}", response_model=SessionDetailResponse)
def get_session(
    session_id: int,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    session = _load_session(db, ctx.org_id, session_id)
    resp = SessionDetailResponse.model_validate(session)
    resp.turns = [TurnResponse.model_validate(t) for t in _turns(db, session.id)]
    resp.disclaimer = fachgespraech_service.DISCLAIMER
    return resp


@router.post("/sessions/{session_id}/antwort", response_model=AnswerResponse)
@limiter.limit("30/minute")
def submit_answer(
    session_id: int,
    payload: AnswerRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    session = _load_session(db, ctx.org_id, session_id)
    bewerteter_turn, next_turn = fachgespraech_service.submit_answer(
        db, session=session, answer=payload.antwort
    )
    return AnswerResponse(
        bewerteter_turn=TurnResponse.model_validate(bewerteter_turn),
        naechste_frage=TurnResponse.model_validate(next_turn) if next_turn else None,
        abgeschlossen=next_turn is None,
        disclaimer=fachgespraech_service.DISCLAIMER,
    )


@router.post("/sessions/{session_id}/abschluss", response_model=FinishResponse)
def finish_session(
    session_id: int,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    session = _load_session(db, ctx.org_id, session_id)
    summary = fachgespraech_service.finish_session(db, session=session)
    return FinishResponse(summary=summary, disclaimer=fachgespraech_service.DISCLAIMER)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(
    session_id: int,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    """DSGVO-Löschrecht (§12): Session + Turns werden hart gelöscht (CASCADE)."""
    session = _load_session(db, ctx.org_id, session_id)
    db.delete(session)
    db.commit()
    return None
