"""Dokument-Generierung — prefix /api/generator.

Erzeugt aus einheitlichen Vorlagen + Org-Stammdaten ENTWURFS-Dokumente und legt
sie in der Prüfungsmappe ab (optional als Nachweis an einer Readiness-Antwort).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_usable_org
from app.core.rate_limit import limiter
from app.db.session import get_db
from app.repositories.organization_repository import get_organization_with_staff
from app.schemas.document import DocumentResponse
from app.schemas.generator import GenerateRequest, GeneratorTemplateResponse, GeneratorVariantInfo
from app.services import document_generator, preview_cache

router = APIRouter(prefix="/api/generator", tags=["generator"])


def _req_meta(request: Request) -> tuple[str | None, str | None]:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return ip, ua


@router.get("/library")
def list_library_resources(
    item_code: str | None = None,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Leitlinien-/Expertenstandard-Bibliothek (QM-Konzept Prinzip 4).
    Mit `item_code` werden die für die Frage relevanten Ressourcen geliefert."""
    from app.repositories.organization_repository import get_organization_by_id
    from app.services.leitlinien_library import LIBRARY_RESOURCES, resources_for_item

    if item_code:
        org = get_organization_by_id(db, ctx.org_id)
        pruefteil = org.pruefteil if org else None
        return resources_for_item(item_code, pruefteil)
    return LIBRARY_RESOURCES


@router.get("/templates", response_model=list[GeneratorTemplateResponse])
def list_generator_templates(
    item_code: str | None = None,
    qb_key: str | None = None,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Generator-Vorlagen für die Org — vollständig serverseitig gefiltert.

    Priorität: (1) `item_code` mit explizitem Mapping → NUR passende Vorlagen
    (QM-Konzept: Mapping pro Frage). (2) sonst `qb_key` → Vorlagen des
    Qualitätsbereichs. (3) sonst volle Liste. Das Frontend übernimmt das
    Ergebnis direkt (keine Client-Filterung mehr nötig).
    """
    from app.repositories.organization_repository import get_organization_by_id
    from app.services.item_template_map import template_ids_for_item

    org = get_organization_by_id(db, ctx.org_id)
    pruefteil = org.pruefteil if org else None

    templates = document_generator.list_templates(pruefteil)

    mapped_ids = template_ids_for_item(item_code, pruefteil)
    if mapped_ids is not None:
        by_id = {t.id: t for t in templates}
        templates = [by_id[tid] for tid in mapped_ids if tid in by_id]
    elif qb_key:
        templates = [t for t in templates if t.qb_key == qb_key]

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
        for t in templates
    ]


@router.get("/templates/{template_id}/preview")
def get_template_preview(
    template_id: str,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Vorab-Vorschau einer Vorlage als PNG (erste Seite, Demo-Render).

    Issue #233 — der Nutzer sieht VOR dem Generieren, was rauskommt. Damit das
    Klick-Risiko sinkt und Vertrauen entsteht, rendert dieser Endpoint die
    Vorlage on-demand mit den Org-Stammdaten (ohne Extra-Felder) und liefert
    die ERSTE Seite als PNG mit eingebranntem Demo-Wasserzeichen zurück.

    Best-effort: schlägt der WeasyPrint-/PyMuPDF-Render fehl, antwortet der
    Endpoint mit 503 + JSON — das Frontend zeigt dann den freundlichen
    Fallback-Hinweis im Modal. Kein Exception-Stacktrace nach außen.

    Caching: org_id × template_id, LRU+TTL via preview_cache. Der Render ist
    teuer (WeasyPrint → PDF → PyMuPDF → PNG), die Vorschau ist read-only und
    je Org/Template stabil — Cache-Hit ist hier deutlich häufiger als Miss.
    """
    tdef = document_generator.get_template(template_id)
    if tdef is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vorlage nicht gefunden.",
        )

    # Prüfteil-Gate (1a vs. 1b) — verhindert, dass eine 1b-Org eine 1a-only-
    # Vorlage vorab anschaut, die sie ohnehin nicht erzeugen darf.
    org = get_organization_with_staff(db, ctx.org_id)
    pruefteil = org.pruefteil if org else None
    if not document_generator._template_for_pruefteil(tdef, pruefteil):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vorlage für diesen Prüfteil nicht verfügbar.",
        )

    cached = preview_cache.get_template_preview(ctx.org_id, template_id)
    if cached is not None:
        png_bytes = cached
        cache_status = "HIT"
    else:
        try:
            context = document_generator._build_context(org, tdef, extra=None)
            png_bytes = document_generator.render_preview_page_png(
                tdef, context, page_index=0
            )
        except HTTPException:
            raise
        except Exception as exc:
            # Best-effort: KEIN 500 nach außen — Modal zeigt freundlichen Hinweis.
            # 503 = "gerade nicht verfügbar", siehe Frontend-Fallback.
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Vorschau gerade nicht verfügbar.",
            ) from exc
        preview_cache.put_template_preview(ctx.org_id, template_id, png_bytes)
        cache_status = "MISS"

    headers = {
        "Content-Disposition": "inline",
        # Wie bei der Doku-Vorschau: KEIN Browser-/Proxy-Cache (Watermark, Auth).
        "Cache-Control": "no-store",
        "Content-Length": str(len(png_bytes)),
        "X-Preview-Cache": cache_status,
    }
    return Response(content=png_bytes, media_type="image/png", headers=headers)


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
        overwrite=payload.overwrite,
        ip_address=ip,
        user_agent=ua,
    )
    return doc
