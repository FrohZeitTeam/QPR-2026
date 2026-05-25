"""Intake-Endpunkte — objektive Bestandsaufnahme (Redesign), prefix /api/intake.

Additiv neben /api/readiness: Katalog der Fragen je Assessment, Antwort-Upsert
(System leitet das Signal ab) und der daraus abgeleitete Plan (Stärken +
priorisierte Maßnahmen mit Vorlagen-/Prozess-/Nachweis-Aktionen).

Alle Endpunkte sind org-scoped; fremde IDs → 404.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_usable_org
from app.db.session import get_db
from app.repositories import intake_repository, readiness_repository
from app.schemas.intake import (
    IntakeCatalogResponse,
    IntakePlanResponse,
    IntakeResponseOut,
    IntakeResponseUpsertRequest,
)
from app.services import facts_service, intake_pdf, intake_service

router = APIRouter(prefix="/api/intake", tags=["intake"])


def _resolve_assessment(db: Session, org_id: int, ref: str):
    """public_token ODER numerische id, tenant-gebunden → fremde Org = 404."""
    a = None
    if ref.isdigit():
        a = readiness_repository.get_assessment(db, org_id, int(ref))
    if a is None:
        a = readiness_repository.get_assessment_by_token(db, org_id, ref)
    if a is None:
        raise HTTPException(status_code=404, detail="Assessment nicht gefunden")
    return a


@router.get(
    "/assessments/{assessment_ref}/catalog",
    response_model=IntakeCatalogResponse,
)
def get_intake_catalog(
    assessment_ref: str,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Fragen (QB → Items → Optionen + Aktionen) + bisherige Antworten der Org."""
    assessment = _resolve_assessment(db, ctx.org_id, assessment_ref)
    data = intake_service.build_catalog(db, ctx.org_id, assessment)
    return IntakeCatalogResponse(**data)


@router.put(
    "/assessments/{assessment_ref}/responses/{question_id}",
    response_model=IntakeResponseOut,
)
def upsert_intake_response(
    assessment_ref: str,
    question_id: int,
    payload: IntakeResponseUpsertRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    assessment = _resolve_assessment(db, ctx.org_id, assessment_ref)
    if assessment.status in ("completed", "archived"):
        raise HTTPException(
            status_code=422,
            detail="Assessment ist abgeschlossen und kann nicht mehr bearbeitet werden",
        )

    question = intake_repository.get_question(db, question_id)
    if question is None or not intake_repository.question_in_version(
        db, question_id, assessment.version_id
    ):
        raise HTTPException(status_code=404, detail="Frage nicht gefunden")

    # Gewählte Optionen müssen zu DIESER Frage gehören (sonst 422).
    valid_ids = {o.id for o in intake_repository.list_options_for_question(db, question_id)}
    unknown = [i for i in payload.selected_option_ids if i not in valid_ids]
    if unknown:
        raise HTTPException(
            status_code=422,
            detail=f"Option(en) {unknown} gehören nicht zu dieser Frage",
        )
    if question.input_kind == "single" and len(payload.selected_option_ids) > 1:
        raise HTTPException(
            status_code=422, detail="Diese Frage erlaubt nur eine Auswahl"
        )

    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    response = intake_service.save_response(
        db,
        org_id=ctx.org_id,
        assessment=assessment,
        question=question,
        selected_option_ids=payload.selected_option_ids,
        scale_value=payload.scale_value,
        freetext=payload.freetext,
        user_id=ctx.user.id,
        ip_address=ip,
        user_agent=ua,
    )
    # P1: intake-Antwort → Profil-Fakt propagieren (Architektur §3.4, idempotent).
    facts_service.facts_from_intake(db, ctx.org_id, assessment.id)
    return IntakeResponseOut.model_validate(response)


@router.get(
    "/assessments/{assessment_ref}/plan",
    response_model=IntakePlanResponse,
)
def get_intake_plan(
    assessment_ref: str,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Abgeleiteter Plan: Stärken + priorisierte Maßnahmen (severe→offen→teil)."""
    assessment = _resolve_assessment(db, ctx.org_id, assessment_ref)
    data = intake_service.build_plan(db, ctx.org_id, assessment)
    return IntakePlanResponse(**data)


@router.get("/assessments/{assessment_ref}/plan.pdf")
def get_intake_plan_pdf(
    assessment_ref: str,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Maßnahmenplan als PDF (priorisierte nächste Schritte + Stärken)."""
    assessment = _resolve_assessment(db, ctx.org_id, assessment_ref)
    pdf_bytes = intake_pdf.build_plan_pdf(db, ctx.org_id, assessment.id)
    filename = f"massnahmenplan-{assessment.public_token or assessment.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )
