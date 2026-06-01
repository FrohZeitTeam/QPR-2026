"""Readiness-Endpunkte — prefix /api/readiness.

Alle Endpunkte sind org-scoped; fremde IDs → 404.
"""

from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_usable_org
from app.core.rate_limit import limiter
from app.db.session import get_db
from app.repositories import checklist_repository, readiness_repository
from app.repositories.document_repository import get as get_document
from app.repositories.organization_repository import get_organization_by_id
from app.schemas.readiness import (
    ActionPlanResponse,
    AnswerResponse,
    AnswerUpsertRequest,
    AssessmentCreateRequest,
    AssessmentDetailResponse,
    AssessmentListItem,
    AssessmentPatchRequest,
    EvidenceLinkRequest,
    EvidenceResponse,
    GapsResponse,
    QbScoreDetail,
    VerlaufResponse,
)
from app.services import ki_actions_service, readiness_pdf, readiness_service

router = APIRouter(prefix="/api/readiness", tags=["readiness"])


# Erlaubte Status je Bewertungstyp (kanonisch + Legacy für Alt-Assessments).
_STATUS_BY_TYP = {
    "ABCD": {"A", "B", "C", "D", "entfaellt", "erfuellt", "teilweise", "offen", "nicht_zutreffend"},
    "binaer": {"ja", "nein", "tnz", "offen", "nicht_zutreffend"},
    "freitext": {"erfuellt", "entfaellt", "offen", "nicht_zutreffend"},
}


def _validate_status_for_typ(db: Session, item, status_value: str) -> None:
    from app.models.checklist import ChecklistAspect

    aspect = db.get(ChecklistAspect, item.aspect_id)
    typ = (getattr(aspect, "bewertungstyp", "ABCD") or "ABCD") if aspect else "ABCD"
    allowed = _STATUS_BY_TYP.get(typ, _STATUS_BY_TYP["ABCD"])
    if status_value not in allowed:
        raise HTTPException(
            status_code=422,
            detail=f"Status '{status_value}' ist für diesen Prüfpunkt (Bewertungstyp "
            f"{typ}) nicht zulässig. Erlaubt: {', '.join(sorted(allowed))}.",
        )
    # nz-Gate serverseitig (#3): „entfällt/trifft nicht zu/n.z." nimmt einen Punkt aus
    # dem Score-Nenner — das darf nur bei auftragsabhängigen Prüfpunkten (z. B. nicht
    # beauftragte Wundversorgung), sonst ließe sich der Score durch Wegklicken
    # pflichtiger Punkte schönen. Frontend bietet die Option dort gar nicht erst an.
    if status_value in {"entfaellt", "nicht_zutreffend", "tnz"} and not (
        aspect and getattr(aspect, "auftragsabhaengig", False)
    ):
        raise HTTPException(
            status_code=422,
            detail="„Entfällt/trifft nicht zu“ ist nur bei auftragsabhängigen "
            "Prüfpunkten zulässig — dieser Punkt ist verpflichtend zu bewerten.",
        )


def _req_meta(request: Request) -> tuple[str | None, str | None]:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return ip, ua


def _assessment_or_404(db: Session, org_id: int, assessment_id: int):
    a = readiness_repository.get_assessment(db, org_id, assessment_id)
    if a is None:
        raise HTTPException(status_code=404, detail="Assessment nicht gefunden")
    return a


def _resolve_assessment(db: Session, org_id: int, ref: str):
    """Auflösung über das öffentliche public_token ODER (rückwärtskompatibel) die
    numerische id. In beiden Fällen tenant-gebunden → fremde Org ergibt 404."""
    a = None
    if ref.isdigit():
        a = readiness_repository.get_assessment(db, org_id, int(ref))
    if a is None:
        a = readiness_repository.get_assessment_by_token(db, org_id, ref)
    if a is None:
        raise HTTPException(status_code=404, detail="Assessment nicht gefunden")
    return a


# ─── Assessments ─────────────────────────────────────────────────────────────


@router.get("/assessments", response_model=list[AssessmentListItem])
def list_assessments(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    return readiness_repository.list_assessments(db, ctx.org_id)


@router.get("/verlauf", response_model=VerlaufResponse)
def get_verlauf(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Jahres-Verlauf der abgeschlossenen Checks: je Prüfjahr der zuletzt
    abgeschlossene Stand mit Gesamt-Score, Gesamt-Ampel, QB-Ampeln und der
    Veränderung zum Vorjahr — damit Verbesserungen erkennbar werden."""
    return readiness_service.build_verlauf(db, ctx.org_id)


@router.get("/active", response_model=AssessmentListItem)
def get_active_assessment(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Gibt das aktive (in_progress) Assessment zurück oder 404."""
    active = readiness_repository.get_active_assessment(db, ctx.org_id)
    if active is None:
        raise HTTPException(status_code=404, detail="Kein aktives Assessment gefunden")
    return active


@router.post(
    "/assessments", response_model=AssessmentListItem, status_code=status.HTTP_201_CREATED
)
@limiter.limit("30/minute")
def create_assessment(
    payload: AssessmentCreateRequest,
    request: Request,
    response: Response,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    ip, ua = _req_meta(request)

    # Prüfteil bestimmen: explizit im Request oder aus Org
    if payload.pruefteil:
        pruefteil = payload.pruefteil
    else:
        org = get_organization_by_id(db, ctx.org_id)
        if org is None:
            raise HTTPException(status_code=404, detail="Organisation nicht gefunden")
        pruefteil = org.pruefteil

    cv = checklist_repository.get_active_version(db, pruefteil)
    if cv is None:
        raise HTTPException(
            status_code=422,
            detail=f"Keine aktive Katalogversion für Prüfteil {pruefteil}",
        )

    assessment, created = readiness_service.create_assessment(
        db,
        org_id=ctx.org_id,
        version_id=cv.id,
        title=payload.title,
        user_id=ctx.user.id,
        pruefjahr=payload.pruefjahr,
        ip_address=ip,
        user_agent=ua,
    )
    if not created:
        response.status_code = status.HTTP_200_OK
    return assessment


@router.get("/assessments/{assessment_ref}", response_model=AssessmentDetailResponse)
def get_assessment_detail(
    assessment_ref: str,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    resolved = _resolve_assessment(db, ctx.org_id, assessment_ref)
    detail = readiness_service.build_assessment_detail(db, ctx.org_id, resolved.id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Assessment nicht gefunden")

    assessment = detail["assessment"]
    scores = detail["scores"]
    answers = detail["answers"]

    qb_scores_resp = {
        k: QbScoreDetail(**v) for k, v in scores["qb_scores"].items()
    }

    # P2 (additiv §5.1): objektive Bereitschaft aus der Regel-Engine. Defensiv:
    # Fehler hier dürfen die (rückwärtskompatible) Detail-Antwort NICHT brechen.
    try:
        readiness_struct = readiness_service.build_readiness(db, ctx.org_id, resolved.id)
    except Exception:  # pragma: no cover — additives Feld, nie blockierend
        readiness_struct = None

    return AssessmentDetailResponse(
        id=assessment.id,
        public_token=assessment.public_token,
        org_id=assessment.org_id,
        version_id=assessment.version_id,
        title=assessment.title,
        pruefjahr=assessment.pruefjahr,
        status=assessment.status,
        created_by_user_id=assessment.created_by_user_id,
        completed_at=assessment.completed_at,
        created_at=assessment.created_at,
        updated_at=assessment.updated_at,
        overall_score=scores["overall_score"],
        overall_ampel=scores["overall_ampel"],
        overall_ampel_reason=scores.get("overall_ampel_reason", ""),
        total_items=scores["total_items"],
        total_answered=scores["total_answered"],
        total_excluded=scores["total_excluded"],
        qb_scores=qb_scores_resp,
        readiness=readiness_struct,
        answers=[AnswerResponse.model_validate(a) for a in answers],
    )


@router.patch(
    "/assessments/{assessment_ref}",
    response_model=AssessmentListItem,
)
def patch_assessment(
    assessment_ref: str,
    payload: AssessmentPatchRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    """Benennt ein Assessment um (PATCH title). Behebt 405 (#40)."""
    assessment = _resolve_assessment(db, ctx.org_id, assessment_ref)
    if assessment.status in ("completed", "archived"):
        raise HTTPException(
            status_code=422,
            detail="Abgeschlossene/archivierte Assessments können nicht umbenannt werden",
        )
    if payload.title is not None:
        from app.repositories import readiness_repository as _rr
        assessment = _rr.update_assessment(db, assessment, title=payload.title)
        ip, ua = _req_meta(request)
        from app.services import audit_service as _as
        _as.log(
            db,
            user_id=ctx.user.id,
            org_id=ctx.org_id,
            action="readiness.rename",
            entity_type="readiness_assessment",
            entity_id=assessment.id,
            ip_address=ip,
            user_agent=ua,
            payload={"title": payload.title},
        )
    return AssessmentListItem.model_validate(assessment)


# ─── Answers ─────────────────────────────────────────────────────────────────


@router.put(
    "/assessments/{assessment_ref}/answers/{item_id}",
    response_model=AnswerResponse,
)
def upsert_answer(
    assessment_ref: str,
    item_id: int,
    payload: AnswerUpsertRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    # Assessment der Org prüfen (per Token oder id)
    assessment = _resolve_assessment(db, ctx.org_id, assessment_ref)

    # Abgeschlossene/archivierte Assessments sind revisionssicher — nicht mehr beantwortbar.
    if assessment.status in ("completed", "archived"):
        raise HTTPException(
            status_code=422,
            detail="Assessment ist abgeschlossen und kann nicht mehr bearbeitet werden",
        )

    # Item im Katalog prüfen UND dass es zur Katalogversion des Assessments gehört
    # (verhindert Antworten auf Items eines anderen Prüfteils/einer anderen Version).
    item = checklist_repository.get_item(db, item_id)
    if item is None or not checklist_repository.item_belongs_to_version(
        db, item_id, assessment.version_id
    ):
        raise HTTPException(status_code=404, detail="Prüfpunkt nicht gefunden")

    # Status muss zum Bewertungstyp des Aspekts passen (verhindert z. B. "A" auf
    # einem binären/Freitext-Prüfpunkt). Legacy-Status bleiben kompatibel.
    _validate_status_for_typ(db, item, payload.status)

    ip, ua = _req_meta(request)
    answer = readiness_service.upsert_answer(
        db,
        org_id=ctx.org_id,
        assessment_id=assessment.id,
        item_id=item_id,
        status=payload.status,
        note=payload.note,
        negative_folgen=payload.negative_folgen,
        user_id=ctx.user.id,
        ip_address=ip,
        user_agent=ua,
    )
    return AnswerResponse.model_validate(answer)


# ─── Evidence ────────────────────────────────────────────────────────────────


@router.post(
    "/assessments/{assessment_ref}/answers/{answer_id}/evidence",
    response_model=EvidenceResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_evidence(
    assessment_ref: str,
    answer_id: int,
    payload: EvidenceLinkRequest,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    # Assessment der Org prüfen
    assessment = _resolve_assessment(db, ctx.org_id, assessment_ref)
    if assessment.status in ("completed", "archived"):
        raise HTTPException(
            status_code=422,
            detail="Assessment ist abgeschlossen und kann nicht mehr bearbeitet werden",
        )

    # Answer muss zu dieser Org UND zu genau diesem Assessment gehören
    answer = readiness_repository.get_answer(db, ctx.org_id, answer_id)
    if answer is None or answer.assessment_id != assessment.id:
        raise HTTPException(status_code=404, detail="Antwort nicht gefunden")

    # Dokument muss derselben Org gehören (sonst 404)
    doc = get_document(db, ctx.org_id, payload.document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Dokument nicht gefunden")

    ev = readiness_repository.add_evidence(db, answer_id, payload.document_id)
    return EvidenceResponse.model_validate(ev)


@router.delete(
    "/assessments/{assessment_ref}/answers/{answer_id}/evidence/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_evidence(
    assessment_ref: str,
    answer_id: int,
    document_id: int,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    assessment = _resolve_assessment(db, ctx.org_id, assessment_ref)
    if assessment.status in ("completed", "archived"):
        raise HTTPException(
            status_code=422,
            detail="Assessment ist abgeschlossen und kann nicht mehr bearbeitet werden",
        )

    answer = readiness_repository.get_answer(db, ctx.org_id, answer_id)
    if answer is None or answer.assessment_id != assessment.id:
        raise HTTPException(status_code=404, detail="Antwort nicht gefunden")

    removed = readiness_repository.remove_evidence(db, answer_id, document_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Evidence nicht gefunden")
    return None


# ─── Gaps ────────────────────────────────────────────────────────────────────


@router.get("/assessments/{assessment_ref}/gaps", response_model=GapsResponse)
def get_gaps(
    assessment_ref: str,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    resolved = _resolve_assessment(db, ctx.org_id, assessment_ref)
    gaps = readiness_service.build_gaps(db, ctx.org_id, resolved.id)
    if gaps is None:
        raise HTTPException(status_code=404, detail="Assessment nicht gefunden")
    return GapsResponse(**gaps)


@router.get("/assessments/{assessment_ref}/plan", response_model=ActionPlanResponse)
def get_plan(
    assessment_ref: str,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Maßnahmenplan (P2 §5.2) — Nachfolger von /gaps. Stärken + To-dos je QB
    mit Ein-Klick-Vorlage, aus der objektiven Regel-Engine. /gaps bleibt erhalten."""
    resolved = _resolve_assessment(db, ctx.org_id, assessment_ref)
    plan = readiness_service.build_plan(db, ctx.org_id, resolved.id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Assessment nicht gefunden")
    return ActionPlanResponse(**plan)


@router.get("/assessments/{assessment_ref}/gaps/{gap_id}/ai-actions")
def get_ai_actions_for_gap(
    assessment_ref: str,
    gap_id: str,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """KI-getriebene Maßnahmenvorschläge zu einer konkreten Lücke (Issue #228).

    ``gap_id`` akzeptiert sowohl die numerische item_id der Lücke (aus
    ``GapsResponse.gaps_by_qb[*].item_id``) als auch den item_code (z. B.
    ``QB1.1.1``) — handlicher für Bookmarks/Links.

    Verhalten:
      * Cache-Hit (≤ 7 Tage) ⇒ ``cached: true``, kein KI-Aufruf.
      * Cache-Miss + Anthropic konfiguriert ⇒ 3 konkrete Maßnahmen.
      * Anthropic NICHT konfiguriert ⇒ leere ``actions`` + ``hint``-Text
        (HTTP 200, KEIN 503). Die UI fällt auf statische Vorlagen-Aktionen
        zurück — die Lücken-Liste bleibt auch ohne KI nutzbar.
    """
    resolved = _resolve_assessment(db, ctx.org_id, assessment_ref)
    return ki_actions_service.suggest_actions_for_gap(
        db,
        org_id=ctx.org_id,
        assessment_id=resolved.id,
        gap_id=gap_id,
    )


@router.get("/assessments/{assessment_ref}/gaps.csv")
def get_gaps_csv(
    assessment_ref: str,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Lückenliste als CSV (Excel-tauglich) — Berater-/Arbeitsgrundlage (R6)."""
    resolved = _resolve_assessment(db, ctx.org_id, assessment_ref)
    gaps = readiness_service.build_gaps(db, ctx.org_id, resolved.id)
    if gaps is None:
        raise HTTPException(status_code=404, detail="Assessment nicht gefunden")

    buf = io.StringIO()
    buf.write("﻿")  # UTF-8-BOM → Excel zeigt Umlaute korrekt
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(
        ["QB", "Aspekt-Code", "Aspekt", "Prüfpunkt", "Frage", "Status",
         "Negative Folgen", "Nachweis/Beleg", "Notiz"]
    )
    for qb_key in sorted(gaps.get("gaps_by_qb", {}).keys()):
        for g in gaps["gaps_by_qb"][qb_key]:
            nf = g.get("negative_folgen")
            writer.writerow([
                qb_key,
                g.get("aspect_code", ""),
                g.get("aspect_title", ""),
                g.get("item_code", ""),
                g.get("text", ""),
                g.get("status", ""),
                "ja" if nf is True else ("nein" if nf is False else ""),
                g.get("evidence_hint") or "",
                g.get("note") or "",
            ])
    filename = f"qpr-luecken-{resolved.id}.csv"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ─── Complete ────────────────────────────────────────────────────────────────


@router.post(
    "/assessments/{assessment_ref}/complete",
    response_model=AssessmentListItem,
)
def complete_assessment(
    assessment_ref: str,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    assessment = _resolve_assessment(db, ctx.org_id, assessment_ref)
    if assessment.status == "completed":
        raise HTTPException(status_code=422, detail="Assessment ist bereits abgeschlossen")

    ip, ua = _req_meta(request)
    assessment = readiness_service.complete_assessment(
        db,
        assessment=assessment,
        user_id=ctx.user.id,
        ip_address=ip,
        user_agent=ua,
    )
    return AssessmentListItem.model_validate(assessment)


# ─── PDF-Report ──────────────────────────────────────────────────────────────


@router.get("/assessments/{assessment_ref}/report.pdf")
def get_report_pdf(
    assessment_ref: str,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    resolved = _resolve_assessment(db, ctx.org_id, assessment_ref)

    try:
        pdf_bytes = readiness_pdf.build_report_pdf(db, ctx.org_id, resolved.id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    headers = {
        "Content-Disposition": f'attachment; filename="readiness_report_{resolved.id}.pdf"',
        "Content-Length": str(len(pdf_bytes)),
    }
    return StreamingResponse(
        iter([pdf_bytes]),
        media_type="application/pdf",
        headers=headers,
    )
