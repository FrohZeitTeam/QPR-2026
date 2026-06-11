"""Document-Template-Drafts (Issue #263) — Tiptap-Foundation.

GET /api/cockpit/document-drafts/{template_key}
PUT /api/cockpit/document-drafts/{template_key}

Strikt org-scoped: ctx.org_id stammt IMMER aus dem CurrentContext, NIE
aus Body/Pfad. Damit ist Cross-Tenant ausgeschlossen — selbst wenn der
template_key in einer anderen Org genutzt wuerde, sieht der Aufrufer
nur den eigenen Draft.

Template-Key-Validierung: kurzer, kleingeschriebener Slug. Damit der Pfad
nicht zur ungebundenen Free-Form-Eingabe wird (Path-Traversal-Hygiene).
"""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.db.session import get_db
from app.repositories import document_template_draft_repository as draft_repo
from app.schemas.document_template_draft import (
    DocumentTemplateDraftRead,
    DocumentTemplateDraftWrite,
)
from app.services.html_sanitizer import sanitize_template_html

router = APIRouter(prefix="/api/cockpit/document-drafts", tags=["document-drafts"])

# Erlaubte Template-Keys: 1-120 Zeichen, kleinbuchstaben + Ziffern + - / _
_TEMPLATE_KEY_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,119}$")


def _validate_template_key(template_key: str) -> str:
    if not _TEMPLATE_KEY_RE.match(template_key):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Ungueltiger template_key — erlaubt sind kleinbuchstaben, "
                "ziffern, '-' und '_'."
            ),
        )
    return template_key


@router.get("/{template_key}", response_model=DocumentTemplateDraftRead)
def get_draft(
    template_key: str = Path(..., min_length=1, max_length=120),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> DocumentTemplateDraftRead:
    """Liest den Draft der aktiven Org. Wenn keiner existiert: leerer Draft."""
    key = _validate_template_key(template_key)
    row = draft_repo.get(db, org_id=ctx.org_id, template_key=key)
    if row is None:
        # Leerer Draft fuer das Frontend — vermeidet 404-Sonderfall im Editor.
        from datetime import datetime as _dt

        return DocumentTemplateDraftRead(
            template_key=key,
            content_html="",
            updated_at=_dt.utcnow(),
            updated_by=None,
        )
    return DocumentTemplateDraftRead.model_validate(row)


@router.put("/{template_key}", response_model=DocumentTemplateDraftRead)
def put_draft(
    payload: DocumentTemplateDraftWrite,
    template_key: str = Path(..., min_length=1, max_length=120),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
) -> DocumentTemplateDraftRead:
    """Schreibt/aktualisiert den Draft (Auto-Save vom Tiptap-Editor).

    Tenant-Isolation: org_id NUR aus ctx, niemals aus Body/Pfad.

    Rollen-Gate (Welle-2-Review): nur Inhaber:innen und QMBs duerfen
    Drafts schreiben — Pflegekraefte hatten zuvor implizit Schreibrechte,
    weil nur ``get_current_context`` verlangt war.

    HTML-Sanitization: ``content_html`` wird gegen die Tiptap-Allowlist
    gefiltert, bevor er in die DB geht. Damit kann selbst ein bewusst
    manipulierter Client kein ``<script>``/``<iframe>``/``onclick=…``
    persistieren.
    """
    key = _validate_template_key(template_key)
    safe_html = sanitize_template_html(payload.content_html)
    row = draft_repo.upsert(
        db,
        org_id=ctx.org_id,
        template_key=key,
        content_html=safe_html,
        updated_by=ctx.user.id,
    )
    return DocumentTemplateDraftRead.model_validate(row)


@router.get("/{template_key}/start-html")
def get_start_html(
    template_key: str = Path(..., min_length=1, max_length=120),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Befülltes Vorlagen-HTML als Editor-Startinhalt.

    Der Drawer-CTA „Vorlage öffnen & anpassen" führt in den Drafts-Editor —
    ohne diesen Endpoint startete der Editor bei neuem Draft LEER (R17,
    Lucas-Befund). Liefert das mit den Org-Stammdaten gerenderte Template
    (KI-Abschnitte als statische Fallback-Texte, keine KI-Kosten), durch
    denselben Sanitizer wie der PUT-Pfad.
    """
    from app.services import org_service
    from app.services.document_generator import template_start_html

    key = _validate_template_key(template_key)
    org = org_service.get_org(db, ctx.org_id)
    result = template_start_html(org, key)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unbekannter template_key: {key}",
        )
    titel, body_html = result
    return {
        "template_key": key,
        "titel": titel,
        "content_html": sanitize_template_html(body_html),
    }
