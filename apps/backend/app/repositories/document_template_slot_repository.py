"""Repository fuer DocumentTemplateSlot (Issue #267).

Alle Queries sind strikt org-scoped — der Aufrufer muss den Draft selbst
via (org_id, template_key) aufloesen und die draft_id hier rein reichen.
So bleibt die Tenant-Isolation am API-Layer prueffbar (ctx.org_id nie aus
Body/Pfad gelesen).

UNIQUE(draft_id, slot_key) sorgt fuer ein Eintrag pro Slot; upsert() ist
idempotent.
"""
from __future__ import annotations

from datetime import datetime
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document_template_slot import DocumentTemplateSlot


def get(
    db: Session, *, draft_id: int, slot_key: str,
) -> DocumentTemplateSlot | None:
    """Gibt den Slot fuer (draft_id, slot_key) zurueck — oder None."""
    return db.execute(
        select(DocumentTemplateSlot).where(
            DocumentTemplateSlot.draft_id == draft_id,
            DocumentTemplateSlot.slot_key == slot_key,
        )
    ).scalar_one_or_none()


def list_for_draft(
    db: Session, *, draft_id: int,
) -> Sequence[DocumentTemplateSlot]:
    """Liefert alle Slots eines Drafts (fuer Render-Pipeline)."""
    return db.execute(
        select(DocumentTemplateSlot).where(
            DocumentTemplateSlot.draft_id == draft_id,
        )
    ).scalars().all()


def upsert(
    db: Session,
    *,
    draft_id: int,
    slot_key: str,
    content_html: str,
    updated_by: int | None,
) -> DocumentTemplateSlot:
    """Erstellt oder aktualisiert den Slot.

    UNIQUE(draft_id, slot_key) garantiert max. einen Eintrag pro Slot.
    """
    existing = get(db, draft_id=draft_id, slot_key=slot_key)
    if existing is None:
        row = DocumentTemplateSlot(
            draft_id=draft_id,
            slot_key=slot_key,
            content_html=content_html,
            updated_by=updated_by,
        )
        db.add(row)
    else:
        existing.content_html = content_html
        existing.updated_by = updated_by
        existing.updated_at = datetime.utcnow()
        row = existing
    db.commit()
    db.refresh(row)
    return row
