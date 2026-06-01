"""Repository fuer VoiceMemo (Issue #274).

Alle Queries strikt ``org_id``-scoped — die org_id stammt im API-Layer
ausschliesslich aus ``ctx.org_id`` und wird NIE aus dem Body uebernommen.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.voice_memo import VoiceMemo


def list_for_pflicht(
    db: Session, *, org_id: int, pflicht_id: str,
) -> Sequence[VoiceMemo]:
    """Liefert alle Sprachnotizen einer Org fuer eine Pflicht — neuste zuerst."""
    return db.execute(
        select(VoiceMemo)
        .where(
            VoiceMemo.org_id == org_id,
            VoiceMemo.pflicht_id == pflicht_id,
        )
        .order_by(VoiceMemo.created_at.desc(), VoiceMemo.id.desc())
    ).scalars().all()


def count_in_last_hour(db: Session, *, org_id: int) -> int:
    """Zaehlt VoiceMemos der Org der letzten 60 Minuten (Rate-Limit)."""
    cutoff = datetime.utcnow() - timedelta(hours=1)
    result = db.execute(
        select(func.count(VoiceMemo.id))
        .where(
            VoiceMemo.org_id == org_id,
            VoiceMemo.created_at >= cutoff,
        )
    ).scalar_one()
    return int(result or 0)


def create(
    db: Session,
    *,
    org_id: int,
    pflicht_id: str,
    transcript: str,
    audio_path: str | None,
    created_by: int | None,
) -> VoiceMemo:
    """Persistiert eine Sprachnotiz."""
    row = VoiceMemo(
        org_id=org_id,
        pflicht_id=pflicht_id,
        transcript=transcript,
        audio_path=audio_path,
        created_by=created_by,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row
