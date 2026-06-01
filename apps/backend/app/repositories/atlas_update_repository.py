"""Repository fuer ``atlas_updates`` und ``org_update_notifications`` (Issue #276).

Alle ``OrgUpdateNotification``-Queries sind hart org-scoped — die ``org_id``
stammt aus ``ctx.org_id`` (Cookie-Session) und wird vom API-Layer
weitergereicht. Niemals aus dem Request-Body.
"""
from __future__ import annotations

from datetime import datetime
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.atlas_update import AtlasUpdate, OrgUpdateNotification
from app.models.organization import Organization


# ── AtlasUpdate ─────────────────────────────────────────────────────────────


def list_atlas_versions(db: Session) -> set[str]:
    """Liefert alle bereits getrackten Atlas-Versionen als Set (fuer Diff)."""
    rows = db.execute(select(AtlasUpdate.atlas_version)).all()
    return {r[0] for r in rows}


def get_by_version(db: Session, atlas_version: str) -> AtlasUpdate | None:
    return (
        db.query(AtlasUpdate)
        .filter(AtlasUpdate.atlas_version == atlas_version)
        .one_or_none()
    )


def latest_atlas_update(db: Session) -> AtlasUpdate | None:
    """Neuester AtlasUpdate-Eintrag (oder None, wenn noch keiner)."""
    return (
        db.query(AtlasUpdate)
        .order_by(AtlasUpdate.created_at.desc(), AtlasUpdate.id.desc())
        .first()
    )


def create_update(
    db: Session, *, atlas_version: str, neu_hinzugefuegt: list[str],
) -> AtlasUpdate:
    """Legt einen AtlasUpdate-Eintrag fuer eine Version an.

    Wird vom Service-Layer aufgerufen NACHDEM ein Diff erkannt wurde.
    Wirft IntegrityError, wenn ``atlas_version`` schon existiert
    (uq_atlas_updates_version) — Aufrufer muss vorher pruefen.
    """
    update = AtlasUpdate(
        atlas_version=atlas_version,
        neu_hinzugefuegt=list(neu_hinzugefuegt),
        created_at=datetime.utcnow(),
    )
    db.add(update)
    db.flush()
    return update


# ── OrgUpdateNotification ───────────────────────────────────────────────────


def broadcast_to_all_orgs(
    db: Session, *, atlas_update: AtlasUpdate,
) -> int:
    """Erzeugt fuer jede Org eine ungelesene Notification.

    Idempotent dank ``uq_org_update_notification(org_id, atlas_update_id)``:
    bereits existierende Eintraege werden uebersprungen. Zaehlt die Anzahl
    NEU erzeugter Notifications.

    Skalierung: Bei N Orgs wird ein einziges ``bulk_insert_mappings`` statt
    N einzelner ``db.add`` verwendet — verhindert lange Schreib-Holds, wenn
    der Org-Bestand waechst.
    """
    existing = {
        row[0]
        for row in db.execute(
            select(OrgUpdateNotification.org_id).where(
                OrgUpdateNotification.atlas_update_id == atlas_update.id,
            )
        ).all()
    }
    org_ids = [row[0] for row in db.execute(select(Organization.id)).all()]
    now = datetime.utcnow()
    payload = [
        {
            "org_id": org_id,
            "atlas_update_id": atlas_update.id,
            "gelesen": False,
            "gelesen_am": None,
            "created_at": now,
        }
        for org_id in org_ids
        if org_id not in existing
    ]
    if payload:
        db.bulk_insert_mappings(OrgUpdateNotification, payload)
        db.flush()
    return len(payload)


def list_for_org(
    db: Session, *, org_id: int, nur_ungelesen: bool = True,
) -> list[tuple[OrgUpdateNotification, AtlasUpdate]]:
    """Liefert (Notification, AtlasUpdate)-Paare fuer eine Org.

    Default: nur ungelesene; neueste zuerst.
    """
    q = (
        db.query(OrgUpdateNotification, AtlasUpdate)
        .join(AtlasUpdate, OrgUpdateNotification.atlas_update_id == AtlasUpdate.id)
        .filter(OrgUpdateNotification.org_id == org_id)
    )
    if nur_ungelesen:
        q = q.filter(OrgUpdateNotification.gelesen.is_(False))
    q = q.order_by(
        AtlasUpdate.created_at.desc(), OrgUpdateNotification.id.desc(),
    )
    return list(q.all())


def count_ungelesen(db: Session, *, org_id: int) -> int:
    return (
        db.query(OrgUpdateNotification)
        .filter(
            OrgUpdateNotification.org_id == org_id,
            OrgUpdateNotification.gelesen.is_(False),
        )
        .count()
    )


def get_for_org(
    db: Session, *, notification_id: int, org_id: int,
) -> OrgUpdateNotification | None:
    """Notification, hart org-scoped — fremde Org → None."""
    return (
        db.query(OrgUpdateNotification)
        .filter(
            OrgUpdateNotification.id == notification_id,
            OrgUpdateNotification.org_id == org_id,
        )
        .one_or_none()
    )


def mark_gelesen(
    db: Session, *, notification: OrgUpdateNotification,
) -> OrgUpdateNotification:
    """Setzt ``gelesen=True`` + Zeitstempel. Idempotent."""
    if not notification.gelesen:
        notification.gelesen = True
        notification.gelesen_am = datetime.utcnow()
        db.flush()
    return notification


__all__ = [
    "list_atlas_versions",
    "get_by_version",
    "latest_atlas_update",
    "create_update",
    "broadcast_to_all_orgs",
    "list_for_org",
    "count_ungelesen",
    "get_for_org",
    "mark_gelesen",
]
