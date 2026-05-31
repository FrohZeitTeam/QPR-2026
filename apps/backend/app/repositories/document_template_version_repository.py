"""Repository fuer DocumentTemplateVersion (Issue #266).

Tenant-Isolation: alle Queries gehen ueber den Parent-Draft mit org_id.
Reine draft_id-Queries sind verboten (Cross-Tenant-Leak waere moeglich).
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document_template_draft import DocumentTemplateDraft
from app.models.document_template_version import DocumentTemplateVersion


def get_draft_for_org(
    db: Session, *, org_id: int, draft_id: int
) -> DocumentTemplateDraft | None:
    """Holt den Draft NUR wenn er dieser Org gehoert. Sonst None (=> 404)."""
    return db.execute(
        select(DocumentTemplateDraft).where(
            DocumentTemplateDraft.id == draft_id,
            DocumentTemplateDraft.org_id == org_id,
        )
    ).scalar_one_or_none()


def list_versions(
    db: Session, *, draft_id: int
) -> list[DocumentTemplateVersion]:
    """Alle Versionen eines Drafts, neueste zuerst."""
    return list(
        db.execute(
            select(DocumentTemplateVersion)
            .where(DocumentTemplateVersion.draft_id == draft_id)
            .order_by(DocumentTemplateVersion.version_nr.desc())
        ).scalars()
    )


def get_version(
    db: Session, *, draft_id: int, version_nr: int
) -> DocumentTemplateVersion | None:
    return db.execute(
        select(DocumentTemplateVersion).where(
            DocumentTemplateVersion.draft_id == draft_id,
            DocumentTemplateVersion.version_nr == version_nr,
        )
    ).scalar_one_or_none()


def get_latest(
    db: Session, *, draft_id: int
) -> DocumentTemplateVersion | None:
    return db.execute(
        select(DocumentTemplateVersion)
        .where(DocumentTemplateVersion.draft_id == draft_id)
        .order_by(DocumentTemplateVersion.version_nr.desc())
        .limit(1)
    ).scalar_one_or_none()


def count_versions(db: Session, *, draft_id: int) -> int:
    from sqlalchemy import func

    return int(
        db.execute(
            select(func.count(DocumentTemplateVersion.id)).where(
                DocumentTemplateVersion.draft_id == draft_id
            )
        ).scalar()
        or 0
    )


def delete_oldest(db: Session, *, draft_id: int, keep: int) -> int:
    """Schneidet alte Versionen ab, wenn mehr als `keep` existieren.

    Behaelt die neuesten `keep` Versionen und loescht den Rest.
    Gibt die Anzahl geloeschter Versionen zurueck.
    """
    total = count_versions(db, draft_id=draft_id)
    if total <= keep:
        return 0
    # Loesche alle Versionen, die NICHT in den top-`keep` sind.
    top_ids_subq = (
        select(DocumentTemplateVersion.id)
        .where(DocumentTemplateVersion.draft_id == draft_id)
        .order_by(DocumentTemplateVersion.version_nr.desc())
        .limit(keep)
        .subquery()
    )
    to_delete = list(
        db.execute(
            select(DocumentTemplateVersion).where(
                DocumentTemplateVersion.draft_id == draft_id,
                DocumentTemplateVersion.id.notin_(select(top_ids_subq.c.id)),
            )
        ).scalars()
    )
    for row in to_delete:
        db.delete(row)
    db.flush()
    return len(to_delete)


def create(
    db: Session,
    *,
    draft_id: int,
    version_nr: int,
    content_html: str,
    created_by: int | None,
) -> DocumentTemplateVersion:
    row = DocumentTemplateVersion(
        draft_id=draft_id,
        version_nr=version_nr,
        content_html=content_html,
        created_by=created_by,
    )
    db.add(row)
    db.flush()
    return row


def overwrite_latest_content(
    db: Session,
    *,
    version: DocumentTemplateVersion,
    content_html: str,
    created_by: int | None,
) -> DocumentTemplateVersion:
    """Merge-Update: existierende Version bekommt neuen Inhalt (Bloat-Schutz
    fuer winzige Edits). created_by/created_at werden aktualisiert, damit
    nachvollziehbar bleibt, wer zuletzt geschrieben hat."""
    from datetime import datetime

    version.content_html = content_html
    version.created_by = created_by
    version.created_at = datetime.utcnow()
    db.flush()
    return version
