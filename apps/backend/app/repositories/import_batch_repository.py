"""Repository fuer ImportBatch + ImportItem (Issue #252).

Tenant-Isolation: ``org_id`` stammt im API-Layer ausschliesslich aus
``ctx.org_id`` — niemals aus Body/Path/Query. Item-Queries joinen IMMER
ueber ``import_batches`` gegen die Org.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.import_batch import ImportBatch, ImportItem


def create_batch(
    db: Session,
    *,
    org_id: int,
    created_by: int | None,
    file_count: int,
) -> ImportBatch:
    """Legt einen neuen Batch an — initial Status ``laufend``."""
    row = ImportBatch(
        org_id=org_id,
        status="laufend",
        created_by=created_by,
        file_count=file_count,
        classified_count=0,
        confirmed_count=0,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_batch(
    db: Session, *, batch_id: int, org_id: int,
) -> ImportBatch | None:
    """Lesen mit Tenant-Filter."""
    return db.execute(
        select(ImportBatch).where(
            ImportBatch.id == batch_id,
            ImportBatch.org_id == org_id,
        )
    ).scalar_one_or_none()


def list_items(
    db: Session, *, batch_id: int, org_id: int,
) -> Sequence[ImportItem]:
    """Items eines Batches — Tenant-Filter via JOIN gegen ImportBatch."""
    return db.execute(
        select(ImportItem)
        .join(ImportBatch, ImportItem.batch_id == ImportBatch.id)
        .where(
            ImportBatch.id == batch_id,
            ImportBatch.org_id == org_id,
        )
        .order_by(ImportItem.id.asc())
    ).scalars().all()


def get_item(
    db: Session, *, item_id: int, org_id: int,
) -> ImportItem | None:
    """Einzeln-Lesen mit Tenant-Filter via JOIN."""
    return db.execute(
        select(ImportItem)
        .join(ImportBatch, ImportItem.batch_id == ImportBatch.id)
        .where(
            ImportItem.id == item_id,
            ImportBatch.org_id == org_id,
        )
    ).scalar_one_or_none()


def create_item(
    db: Session,
    *,
    batch_id: int,
    dateiname: str,
    storage_key: str | None,
    content_type: str | None,
    size_bytes: int,
    vorgeschlagene_pflicht_id: str | None,
    confidence: float | None,
    reasoning: str | None,
) -> ImportItem:
    """Legt ein Item an (Status ``vorschlag``)."""
    row = ImportItem(
        batch_id=batch_id,
        dateiname=dateiname,
        storage_key=storage_key,
        content_type=content_type,
        size_bytes=size_bytes,
        vorgeschlagene_pflicht_id=vorgeschlagene_pflicht_id,
        confidence=confidence,
        reasoning=reasoning,
        status="vorschlag",
    )
    db.add(row)
    db.flush()
    return row


def count_batches_in_last_hour(db: Session, *, org_id: int) -> int:
    """Rate-Limit-Counter — wie viele Batches hat die Org in 60 Min angelegt."""
    cutoff = datetime.utcnow() - timedelta(hours=1)
    result = db.execute(
        select(func.count(ImportBatch.id))
        .where(
            ImportBatch.org_id == org_id,
            ImportBatch.created_at >= cutoff,
        )
    ).scalar_one()
    return int(result or 0)


def finalize_batch_status(db: Session, *, batch: ImportBatch) -> None:
    """Setzt den Batch-Status anhand der Items.

    - Wenn alle Items klassifiziert (classified_count == file_count):
      Status ``fertig`` (oder bleibt ``fehler``, falls dort gesetzt).
    """
    if batch.status == "fehler":
        return
    if batch.classified_count >= batch.file_count:
        batch.status = "fertig"
        db.flush()
