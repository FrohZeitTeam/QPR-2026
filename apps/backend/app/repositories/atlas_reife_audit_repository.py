"""Repository fuer ``atlas_reife_audit`` (Sprint 3).

Beschraenkt sich bewusst auf ``append`` und Read-Helpers — der Audit-Trail
ist append-only (siehe Service-Layer). Schreibt UND committed NICHT, damit
der Service den Commit-Zeitpunkt steuern kann (Bulk-Sync legt z. B. viele
Audit-Zeilen in einer Transaktion an).
"""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.atlas_reife_audit import AtlasReifeAudit


def append(
    db: Session,
    *,
    pflicht_id: str,
    alt_reife: str | None,
    neu_reife: str,
    geaendert_durch: int | None,
    grund: str | None,
    atlas_version_sha: str | None,
) -> AtlasReifeAudit:
    """Append-only-Insert. Flush passiert sofort (damit ``id`` verfuegbar ist).

    Commit ist Sache des Aufrufers — Bulk-Pfad (Atlas-Sync) macht ein
    einziges Commit am Ende, der API-Pfad committed pro Aenderung.
    """
    entry = AtlasReifeAudit(
        pflicht_id=pflicht_id,
        alt_reife=alt_reife,
        neu_reife=neu_reife,
        geaendert_durch=geaendert_durch,
        grund=grund,
        atlas_version_sha=atlas_version_sha,
    )
    db.add(entry)
    db.flush()
    return entry


def list_for_pflicht(
    db: Session, *, pflicht_id: str, limit: int = 500,
) -> list[AtlasReifeAudit]:
    """Liefert die History einer Pflicht — neueste zuerst.

    ``limit`` ist defensiv gesetzt (500): selbst bei einem pathologischen
    Atlas-Sync sind 500 Wechsel pro Pflicht ein Spam-Indikator, nicht
    legitimer Bedarf. Frontend paginiert ggf. ueber created_at-Filter.
    """
    rows = (
        db.query(AtlasReifeAudit)
        .filter(AtlasReifeAudit.pflicht_id == pflicht_id)
        .order_by(AtlasReifeAudit.created_at.desc(), AtlasReifeAudit.id.desc())
        .limit(limit)
        .all()
    )
    return rows


def latest_reife_by_pflicht(db: Session) -> dict[str, str]:
    """Liefert pro pflicht_id den zuletzt eingetragenen ``neu_reife``-Wert.

    Wird vom Atlas-Sync benutzt, um die Vorstands-Wahrheit ("was hat unser
    Audit zuletzt als Wert dieser Pflicht gespeichert?") gegen den
    aktuellen Atlas zu diffen.
    """
    # Subquery: max(id) pro pflicht_id — id ist monoton, daher proxy fuer
    # "zuletzt geschrieben". Wir bevorzugen id ueber created_at, weil id
    # in SQLite/PG immer eindeutig steigt und keine Zeitstempel-Kollisionen
    # bei Bulk-Sync produziert.
    sub = (
        select(
            AtlasReifeAudit.pflicht_id,
            func.max(AtlasReifeAudit.id).label("max_id"),
        )
        .group_by(AtlasReifeAudit.pflicht_id)
        .subquery()
    )
    rows = (
        db.query(AtlasReifeAudit.pflicht_id, AtlasReifeAudit.neu_reife)
        .join(sub, AtlasReifeAudit.id == sub.c.max_id)
        .all()
    )
    return {pid: reife for pid, reife in rows}


__all__ = [
    "append",
    "list_for_pflicht",
    "latest_reife_by_pflicht",
]
