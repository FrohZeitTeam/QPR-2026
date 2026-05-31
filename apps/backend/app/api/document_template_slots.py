"""Document-Template-Slots (Issue #267) — eigene Absatz-Slots fuer Standard-Templates.

GET /api/cockpit/document-drafts/{template_key}/slots/{slot_key}
PUT /api/cockpit/document-drafts/{template_key}/slots/{slot_key}

Tenant-Isolation
----------------
``ctx.org_id`` stammt IMMER aus dem CurrentContext (Cookie-Session), NIE
aus Body oder Pfad. Der Slot-Zugriff erfolgt ueber den Draft (org_id +
template_key); damit ist Cross-Tenant ausgeschlossen — selbst wenn die
template_key/slot_key-Kombi in einer anderen Org existierte, sieht der
Aufrufer nur die eigenen Slots.

Whitelisting
------------
``template_key`` und ``slot_key`` werden gegen enge Regex-Whitelists
validiert (Path-Traversal-Hygiene und Marker-Sicherheit). Slot-Content
wird nicht erneut als Slot-Marker interpretiert (siehe
``template_slot_render`` — kein Recursive-Render).
"""
from __future__ import annotations

import re
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.db.session import get_db
from app.repositories import (
    document_template_draft_repository as draft_repo,
    document_template_slot_repository as slot_repo,
)
from app.schemas.document_template_slot import (
    DocumentTemplateSlotRead,
    DocumentTemplateSlotWrite,
)
from app.services.html_sanitizer import sanitize_template_html
from app.services.template_slot_render import is_valid_slot_key

router = APIRouter(
    prefix="/api/cockpit/document-drafts",
    tags=["document-template-slots"],
)

# Konsistent zur Validierung in document_drafts.py (Path-Traversal-Hygiene).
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


def _validate_slot_key(slot_key: str) -> str:
    if not is_valid_slot_key(slot_key):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Ungueltiger slot_key — erlaubt sind 1-40 Zeichen aus "
                "[a-z], [0-9] und '-'."
            ),
        )
    return slot_key


def _get_or_create_draft_id(
    db: Session, *, org_id: int, template_key: str, user_id: int,
) -> int:
    """Holt die draft_id fuer (org, template_key); legt bei Bedarf einen
    leeren Draft an, damit der Slot-PUT ohne vorherigen Draft-PUT funktioniert.

    Tenant-Isolation: org_id stammt vom Aufrufer ausschliesslich aus ctx.
    """
    row = draft_repo.get(db, org_id=org_id, template_key=template_key)
    if row is None:
        row = draft_repo.upsert(
            db,
            org_id=org_id,
            template_key=template_key,
            content_html="",
            updated_by=user_id,
        )
    return row.id


@router.get(
    "/{template_key}/slots/{slot_key}",
    response_model=DocumentTemplateSlotRead,
)
def get_slot(
    template_key: str = Path(..., min_length=1, max_length=120),
    slot_key: str = Path(..., min_length=1, max_length=40),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> DocumentTemplateSlotRead:
    """Liest den Slot der aktiven Org. Wenn keiner existiert: leerer Slot
    (kein 404, damit der Editor das Feld direkt befuellen kann)."""
    tkey = _validate_template_key(template_key)
    skey = _validate_slot_key(slot_key)

    draft = draft_repo.get(db, org_id=ctx.org_id, template_key=tkey)
    if draft is None:
        # Noch nie geschriebener Draft -> implizit auch noch nie ein Slot.
        return DocumentTemplateSlotRead(
            template_key=tkey,
            slot_key=skey,
            content_html="",
            updated_at=datetime.utcnow(),
            updated_by=None,
        )

    row = slot_repo.get(db, draft_id=draft.id, slot_key=skey)
    if row is None:
        return DocumentTemplateSlotRead(
            template_key=tkey,
            slot_key=skey,
            content_html="",
            updated_at=datetime.utcnow(),
            updated_by=None,
        )
    return DocumentTemplateSlotRead(
        template_key=tkey,
        slot_key=row.slot_key,
        content_html=row.content_html,
        updated_at=row.updated_at,
        updated_by=row.updated_by,
    )


@router.put(
    "/{template_key}/slots/{slot_key}",
    response_model=DocumentTemplateSlotRead,
)
def put_slot(
    payload: DocumentTemplateSlotWrite,
    template_key: str = Path(..., min_length=1, max_length=120),
    slot_key: str = Path(..., min_length=1, max_length=40),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
) -> DocumentTemplateSlotRead:
    """Schreibt/aktualisiert den Slot (Auto-Save aus dem Sub-Editor).

    Tenant-Isolation: org_id NUR aus ctx, niemals aus Body/Pfad.
    Slot-Content wird beim Render NICHT erneut als Marker interpretiert.

    Rollen-Gate (Welle-2-Review): nur Inhaber:innen und QMBs duerfen
    Slots schreiben.

    HTML-Sanitization: ``content_html`` wird gegen die Tiptap-Allowlist
    gefiltert, bevor er in die DB geht.
    """
    tkey = _validate_template_key(template_key)
    skey = _validate_slot_key(slot_key)
    safe_html = sanitize_template_html(payload.content_html)

    draft_id = _get_or_create_draft_id(
        db, org_id=ctx.org_id, template_key=tkey, user_id=ctx.user.id,
    )
    row = slot_repo.upsert(
        db,
        draft_id=draft_id,
        slot_key=skey,
        content_html=safe_html,
        updated_by=ctx.user.id,
    )
    return DocumentTemplateSlotRead(
        template_key=tkey,
        slot_key=row.slot_key,
        content_html=row.content_html,
        updated_at=row.updated_at,
        updated_by=row.updated_by,
    )
