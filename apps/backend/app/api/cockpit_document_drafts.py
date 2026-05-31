"""Cockpit-Endpunkte für Dokument-Entwürfe — prefix /api/cockpit/document-drafts.

Aktuell genau ein Endpunkt: Live-PDF-Vorschau bei Tipp-Pause (Issue #268).
Der Editor sendet bei jeder Tipp-Pause (Frontend-Debounce 2 s) den aktuellen
HTML-Stand und erhält das gerenderte PDF zurück.

Performance-/Schutzmaßnahmen:

* In-memory Cache (TTL 60 s) über sha256(content_html) — identische Tipp-Pausen
  rendern nicht zweimal.
* Org-gebundenes Rate-Limit (max. 30 Renders/Std) gegen versehentliches
  Dauerfeuer (z. B. Editor mit auto-poll).
* 5-MB-Body-Limit auf ``content_html`` (Schutz gegen Speicher-Spikes).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field

from app.core.auth import CurrentContext, get_current_context
from app.services import draft_preview_service
from app.services.document_generator import get_template

router = APIRouter(prefix="/api/cockpit/document-drafts", tags=["cockpit-document-drafts"])
_logger = logging.getLogger("app.cockpit.document_drafts")


class PreviewPdfRequest(BaseModel):
    """Body für die Live-PDF-Vorschau.

    ``content_html`` ist der aktuelle Editor-Stand (komplettes HTML-Fragment
    oder -Dokument). Bewusst KEINE Tenant-/Org-ID hier: die Org-Zuordnung
    kommt ausschließlich aus dem Auth-Context (``ctx.org_id``).
    """

    content_html: str = Field(..., description="Roher HTML-Stand aus dem Editor.")


@router.post(
    "/{template_key}/preview-pdf",
    responses={
        200: {"content": {"application/pdf": {}}, "description": "Gerendertes PDF"},
        404: {"description": "Unbekannter template_key"},
        413: {"description": "content_html überschreitet 5 MB"},
        429: {"description": "Vorschau-Rate-Limit pro Org erreicht"},
        503: {"description": "PDF-Engine (WeasyPrint) nicht verfügbar"},
    },
)
def preview_pdf(
    template_key: str,
    body: PreviewPdfRequest,
    ctx: CurrentContext = Depends(get_current_context),
) -> Response:
    """Rendert ``content_html`` mit der Style-Basis von ``template_key`` zu PDF.

    Cache-Header ``X-Preview-Cache: HIT|MISS`` für Debugging/Beobachtbarkeit.
    """
    # 1) Vorlage existiert? — Tenant-Isolation: template_key ist nur ein Lookup,
    #    keine Datenzeile; die Org bleibt aus ctx.org_id.
    if get_template(template_key) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unbekannter template_key: {template_key}",
        )

    # 2) Body-Größe prüfen (5 MB) — wir prüfen über die UTF-8-Bytegröße, damit
    #    Multi-Byte-Zeichen korrekt zählen.
    content_html = body.content_html
    if len(content_html.encode("utf-8")) > draft_preview_service.MAX_CONTENT_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="content_html überschreitet das 5-MB-Limit.",
        )

    # 3) Cache-Lookup (vor Rate-Limit-Erhöhung — ein HIT soll *nicht* zählen,
    #    sonst dreht jeder Cache-Treffer den Counter unnötig hoch).
    #    Welle-2-Review: Cache ist org-gescoped (org_id ist Pflicht-Bestandteil
    #    des Keys), damit Org A nicht aus Versehen ein PDF aus dem Cache von
    #    Org B serviert bekommt.
    cached = draft_preview_service.get_cached_pdf(
        ctx.org_id, template_key, content_html
    )
    if cached is not None:
        return Response(
            content=cached,
            media_type="application/pdf",
            headers={
                "Cache-Control": "no-store",
                "X-Preview-Cache": "HIT",
                "Content-Length": str(len(cached)),
            },
        )

    # 4) Rate-Limit prüfen + erhöhen (nur bei echtem Render).
    draft_preview_service.check_and_increment_rate_limit(ctx.org_id)

    # 5) Render (WeasyPrint, watermark=False).
    pdf_bytes = draft_preview_service.render_html_to_pdf(content_html)
    draft_preview_service.put_cached_pdf(
        ctx.org_id, template_key, content_html, pdf_bytes
    )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Cache-Control": "no-store",
            "X-Preview-Cache": "MISS",
            "Content-Length": str(len(pdf_bytes)),
        },
    )
