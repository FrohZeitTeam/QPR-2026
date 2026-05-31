"""Repository fuer DocumentTemplateDraft (Issue #263).

Alle Queries sind strikt org-scoped — die org_id muss aus dem
CurrentContext kommen (nie aus Body/Pfad). UNIQUE(org_id, template_key)
sorgt fuer ein Draft pro Org+Key; upsert() ist idempotent.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document_template_draft import DocumentTemplateDraft


def get(
    db: Session, *, org_id: int, template_key: str
) -> DocumentTemplateDraft | None:
    """Gibt den Draft fuer (org_id, template_key) zurueck — oder None."""
    return db.execute(
        select(DocumentTemplateDraft).where(
            DocumentTemplateDraft.org_id == org_id,
            DocumentTemplateDraft.template_key == template_key,
        )
    ).scalar_one_or_none()


def upsert(
    db: Session,
    *,
    org_id: int,
    template_key: str,
    content_html: str,
    updated_by: int | None,
) -> DocumentTemplateDraft:
    """Erstellt oder aktualisiert den Draft. updated_at wird IMMER gesetzt.

    UNIQUE(org_id, template_key) garantiert, dass es max. einen Eintrag gibt.
    """
    existing = get(db, org_id=org_id, template_key=template_key)
    if existing is None:
        row = DocumentTemplateDraft(
            org_id=org_id,
            template_key=template_key,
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
