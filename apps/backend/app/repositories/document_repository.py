"""Document-Repository — alle Queries sind hart org-scoped."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.document import Document


def count_active(db: Session, org_id: int) -> int:
    """Zählt nicht-soft-deletete Dokumente der Org."""
    return (
        db.query(func.count(Document.id))
        .filter(Document.org_id == org_id, Document.deleted_at.is_(None))
        .scalar()
        or 0
    )


def sum_size_bytes(db: Session, org_id: int) -> int:
    """Summiert size_bytes aller nicht-soft-deleteten Dokumente der Org."""
    return (
        db.query(func.sum(Document.size_bytes))
        .filter(Document.org_id == org_id, Document.deleted_at.is_(None))
        .scalar()
        or 0
    )


def create(
    db: Session,
    *,
    org_id: int,
    qb_key: str | None,
    doc_type: str,
    title: str,
    original_filename: str,
    storage_key: str,
    content_type: str,
    size_bytes: int,
    sha256: str,
    valid_from: date | None,
    valid_until: date | None,
    uploaded_by_user_id: int | None,
    generator_template_id: str | None = None,
    generator_context: dict | None = None,
    slot_key: str | None = None,
    released_at: datetime | None = None,
    status: str = "entwurf",
    version: int = 1,
    document_group_id: int | None = None,
    supersedes_id: int | None = None,
    bound_template_id: str | None = None,
    change_note: str | None = None,
    commit: bool = True,
) -> Document:
    doc = Document(
        org_id=org_id,
        qb_key=qb_key,
        doc_type=doc_type,
        title=title,
        original_filename=original_filename,
        storage_key=storage_key,
        content_type=content_type,
        size_bytes=size_bytes,
        sha256=sha256,
        valid_from=valid_from,
        valid_until=valid_until,
        uploaded_by_user_id=uploaded_by_user_id,
        generator_template_id=generator_template_id,
        generator_context=generator_context,
        slot_key=slot_key,
        released_at=released_at,
        status=status,
        version=version,
        document_group_id=document_group_id,
        supersedes_id=supersedes_id,
        bound_template_id=bound_template_id,
        change_note=change_note,
    )
    db.add(doc)
    db.flush()  # id verfügbar machen
    if doc.document_group_id is None:
        # Erstversion: Group-Anker = eigene id
        doc.document_group_id = doc.id
    if commit:
        db.commit()
        db.refresh(doc)
    return doc


def list_group_versions(db: Session, org_id: int, group_id: int | None) -> list[Document]:
    """Alle Versionen einer Dokument-Group (Versionskette), neueste zuerst."""
    if group_id is None:
        return []
    return (
        db.query(Document)
        .filter(
            Document.org_id == org_id,
            Document.document_group_id == group_id,
            Document.deleted_at.is_(None),
        )
        .order_by(Document.version.desc())
        .all()
    )


def get(db: Session, org_id: int, doc_id: int) -> Document | None:
    """Gibt ein nicht-gelöschtes Dokument zurück — nur innerhalb der Org."""
    return (
        db.query(Document)
        .filter(
            Document.id == doc_id,
            Document.org_id == org_id,
            Document.deleted_at.is_(None),
        )
        .one_or_none()
    )


_QB_KEY_UNSET = object()  # Sentinel für "kein QB-Filter"


def list_docs(
    db: Session,
    org_id: int,
    *,
    qb_key: object = _QB_KEY_UNSET,
    doc_type: str | None = None,
    expiring_before: date | None = None,
    latest_only: bool = True,
) -> list[Document]:
    """Listet nicht-gelöschte Dokumente der Org mit optionalen Filtern.

    qb_key:
      - nicht übergeben (_QB_KEY_UNSET): kein Filter → alle QBs.
      - None: nur Dokumente ohne QB-Schlüssel (IS NULL).
      - str: nur Dokumente mit diesem QB-Schlüssel.
    """
    q = db.query(Document).filter(
        Document.org_id == org_id,
        Document.deleted_at.is_(None),
    )
    if latest_only:
        # Nur die höchste, nicht-archivierte Version je Group anzeigen.
        # coalesce(group_id, id) macht die Logik robust gegen NULL-Gruppen
        # (z. B. direkt erzeugte Test-Dokumente ohne document_group_id).
        gid_expr = func.coalesce(Document.document_group_id, Document.id)
        q = q.filter(Document.status != "archiviert")
        subq = (
            db.query(
                gid_expr.label("gid"),
                func.max(Document.version).label("mx"),
            )
            .filter(
                Document.org_id == org_id,
                Document.deleted_at.is_(None),
                Document.status != "archiviert",
            )
            .group_by(gid_expr)
            .subquery()
        )
        q = q.join(
            subq,
            (gid_expr == subq.c.gid) & (Document.version == subq.c.mx),
        )
    if qb_key is not _QB_KEY_UNSET:
        if qb_key is None:
            q = q.filter(Document.qb_key.is_(None))
        else:
            q = q.filter(Document.qb_key == qb_key)
    if doc_type is not None:
        q = q.filter(Document.doc_type == doc_type)
    if expiring_before is not None:
        q = q.filter(
            Document.valid_until.isnot(None),
            Document.valid_until < expiring_before,
        )
    return q.order_by(Document.created_at.desc()).all()


def soft_delete(db: Session, org_id: int, doc_id: int) -> Document | None:
    """Setzt deleted_at — gibt None zurück wenn nicht gefunden (falsche Org eingeschlossen)."""
    doc = get(db, org_id, doc_id)
    if doc is None:
        return None
    doc.deleted_at = datetime.utcnow()
    db.commit()
    db.refresh(doc)
    return doc


_UNSET = object()  # Sentinel für "Feld wurde nicht übergeben"


def update_metadata(
    db: Session,
    org_id: int,
    doc_id: int,
    *,
    qb_key: object = _UNSET,
    doc_type: object = _UNSET,
    title: object = _UNSET,
    valid_from: object = _UNSET,
    valid_until: object = _UNSET,
    slot_key: object = _UNSET,
    bound_template_id: object = _UNSET,
    responsible_user_id: object = _UNSET,
    review_date: object = _UNSET,
) -> Document | None:
    """Aktualisiert Metadaten — gibt None zurück wenn nicht gefunden.

    Nur explizit übergebene Felder (nicht _UNSET) werden geschrieben.
    Status/Version/Freigabe werden hier NICHT verändert (nur Workflow-Endpunkte).
    """
    doc = get(db, org_id, doc_id)
    if doc is None:
        return None
    if qb_key is not _UNSET:
        doc.qb_key = qb_key  # type: ignore[assignment]
    if doc_type is not _UNSET:
        doc.doc_type = doc_type  # type: ignore[assignment]
    if title is not _UNSET:
        doc.title = title  # type: ignore[assignment]
    if valid_from is not _UNSET:
        doc.valid_from = valid_from  # type: ignore[assignment]
    if valid_until is not _UNSET:
        doc.valid_until = valid_until  # type: ignore[assignment]
    if slot_key is not _UNSET:
        doc.slot_key = slot_key  # type: ignore[assignment]
    if bound_template_id is not _UNSET:
        doc.bound_template_id = bound_template_id  # type: ignore[assignment]
    if responsible_user_id is not _UNSET:
        doc.responsible_user_id = responsible_user_id  # type: ignore[assignment]
    if review_date is not _UNSET:
        doc.review_date = review_date  # type: ignore[assignment]
    doc.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(doc)
    return doc
