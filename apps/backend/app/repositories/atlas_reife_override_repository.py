"""Repository fuer ``atlas_reife_override`` — Admin-Toggle der Pflicht-Reife.

Pro Pflicht hoechstens EIN Eintrag (UNIQUE auf ``pflicht_id``). Daher kein
echtes "update" — wir machen Upsert (vorhandener Override wird auf neuen
Wert/Grund/User gehoben). Audit-Spur fliesst separat in ``audit_logs``.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.atlas_reife_override import (
    REIFE_OVERRIDE_VALUES,
    AtlasReifeOverride,
)


def get(db: Session, pflicht_id: str) -> AtlasReifeOverride | None:
    """Liefert den Override-Eintrag oder ``None``."""
    return (
        db.query(AtlasReifeOverride)
        .filter(AtlasReifeOverride.pflicht_id == pflicht_id)
        .one_or_none()
    )


def upsert(
    db: Session,
    *,
    pflicht_id: str,
    override_reife: str,
    user_id: int | None,
    grund: str,
) -> tuple[AtlasReifeOverride, str | None]:
    """Setzt/aendert den Override fuer eine Pflicht.

    Returns:
        (entry, alt_reife) — ``alt_reife`` ist der vorherige Override-Wert
        oder ``None``, wenn vorher kein Override existierte. Wird vom
        API-Layer fuer den Audit-Eintrag genutzt.
    """
    if override_reife not in REIFE_OVERRIDE_VALUES:
        raise ValueError(
            f"override_reife muss in {REIFE_OVERRIDE_VALUES} liegen, "
            f"war: {override_reife!r}"
        )
    existing = get(db, pflicht_id)
    if existing is None:
        entry = AtlasReifeOverride(
            pflicht_id=pflicht_id,
            override_reife=override_reife,
            geaendert_durch=user_id,
            grund=grund,
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry, None

    alt = existing.override_reife
    existing.override_reife = override_reife
    existing.geaendert_durch = user_id
    existing.grund = grund
    existing.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(existing)
    return existing, alt


def delete(db: Session, pflicht_id: str) -> AtlasReifeOverride | None:
    """Loescht den Override (Fallback auf YAML-Wert). Idempotent.

    Returns:
        Den geloeschten Eintrag (vor dem Delete-Refresh) oder ``None``,
        wenn nichts zu loeschen war. Caller braucht den Wert fuer den
        Audit-Eintrag (``alt_reife``).
    """
    existing = get(db, pflicht_id)
    if existing is None:
        return None
    # Snapshot fuer den Caller, bevor das Objekt detached wird.
    snapshot = AtlasReifeOverride(
        id=existing.id,
        pflicht_id=existing.pflicht_id,
        override_reife=existing.override_reife,
        geaendert_durch=existing.geaendert_durch,
        grund=existing.grund,
        created_at=existing.created_at,
        updated_at=existing.updated_at,
    )
    db.delete(existing)
    db.commit()
    return snapshot


def all_as_map(db: Session) -> dict[str, str]:
    """Snapshot aller Overrides als ``{pflicht_id: override_reife}``.

    Bewusst kein Query-pro-Pflicht — der Loader / die Master-Pflicht-Liste
    ruft das genau einmal pro Request auf und joint dann in-memory.
    """
    return {
        row.pflicht_id: row.override_reife
        for row in db.query(AtlasReifeOverride).all()
    }
