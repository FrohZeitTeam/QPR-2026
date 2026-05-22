"""Dokument-Generierung — prefix /api/generator.

Erzeugt aus einheitlichen Vorlagen + Org-Stammdaten ENTWURFS-Dokumente und legt
sie in der Prüfungsmappe ab (optional als Nachweis an einer Readiness-Antwort).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_usable_org
from app.core.rate_limit import limiter
from app.db.session import get_db
from app.schemas.document import DocumentResponse
from app.schemas.generator import GenerateRequest, GeneratorTemplateResponse, GeneratorVariantInfo
from app.services import document_generator

router = APIRouter(prefix="/api/generator", tags=["generator"])


def _req_meta(request: Request) -> tuple[str | None, str | None]:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return ip, ua


@router.get("/templates", response_model=list[GeneratorTemplateResponse])
def list_generator_templates(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    from app.repositories.organization_repository import get_organization_by_id
    org = get_organization_by_id(db, ctx.org_id)
    pruefteil = org.pruefteil if org else None
    return [
        GeneratorTemplateResponse(
            id=t.id,
            title=t.title,
            doc_type=t.doc_type,
            qb_key=t.qb_key,
            classification=t.classification,
            description=t.description,
            extra_fields=t.extra_fields,
            variants=[
                GeneratorVariantInfo(key=v.key, label=v.label, fillable=v.fillable, docx=v.docx)
                for v in t.variants
            ],
        )
        for t in document_generator.list_templates(pruefteil)
    ]


@router.post("/generate", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def generate_document(
    payload: GenerateRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    ip, ua = _req_meta(request)
    doc = document_generator.generate_and_store(
        db,
        org_id=ctx.org_id,
        template_id=payload.template_id,
        actor_user_id=ctx.user.id,
        extra=payload.context,
        assessment_id=payload.assessment_id,
        answer_id=payload.answer_id,
        ip_address=ip,
        user_agent=ua,
    )
    return doc
