"""Atlas-Update-Service — Diff + Broadcast bei Atlas-Reload (Issue #276).

Workflow
--------
1. Bei jedem Atlas-(Re)Load wird ``detect_and_broadcast`` aufgerufen.
2. Service vergleicht die aktuelle Pflicht-ID-Menge des Atlas-Repos mit
   den ``neu_hinzugefuegt``-Listen aller bisherigen ``atlas_updates``.
3. Sind NEUE Pflicht-IDs dabei und ist die aktuelle ``atlas_version``
   (qm-research-Commit-SHA) noch nicht getrackt, wird:
     a. ein neuer ``AtlasUpdate``-Eintrag erstellt,
     b. fuer jede Org eine ungelesene ``OrgUpdateNotification`` erzeugt.

Edge Cases
----------
* Erster Boot (keine atlas_updates in DB): wir betrachten die aktuelle
  Atlas-Pflichten-Menge als BASELINE und legen einen ersten Eintrag MIT
  LEERER ``neu_hinzugefuegt``-Liste an. So weiss der Diff beim naechsten
  Reload, welche IDs als "bereits bekannt" gelten. Es entsteht keine
  Notification-Welle fuer Bestands-Pflichten.
* Atlas ohne Version (``version == "unknown"``): kein Update — wir wollen
  keine Phantom-Eintraege ohne SHA-Pin.
* Version schon getrackt aber Pflicht-Menge gewachsen: wir vertrauen der
  Version (Atlas-Snapshots sind unveraenderlich pro SHA) und tun NICHTS.
* Reloads mit unveraenderter Pflicht-Menge erzeugen keinen Eintrag.

Tenant-Isolation
----------------
``broadcast_to_all_orgs`` fan-outed auf ALLE Orgs — das ist der Sinn des
Features. Die Notifications selbst sind danach hart per ``org_id`` gefiltert
(siehe API-Layer + ``atlas_update_repository``).
"""
from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from app.atlas.loader import AtlasRepository
from app.repositories import atlas_update_repository

logger = logging.getLogger(__name__)


def _current_pflicht_ids(atlas_repo: AtlasRepository) -> set[str]:
    """Pflicht-IDs des aktuellen Atlas (Master + Alias — Aliases sind aus
    Sicht der Org auch neu sichtbar)."""
    return set(atlas_repo.pflichten_by_id.keys())


def _bekannte_pflicht_ids(db: Session) -> set[str]:
    """Vereinigung aller bisher beobachteten Pflicht-IDs ueber alle Updates."""
    from app.models.atlas_update import AtlasUpdate
    known: set[str] = set()
    for update in db.query(AtlasUpdate).all():
        neu = update.neu_hinzugefuegt or []
        if isinstance(neu, list):
            known.update(str(x) for x in neu)
    return known


def detect_and_broadcast(
    db: Session, *, atlas_repo: AtlasRepository,
) -> dict[str, Any]:
    """Vergleicht Atlas-Stand mit DB-Updates; erzeugt ggf. Eintrag + Broadcast.

    Returns:
        Dict mit ``status``, ``atlas_version``, ``neu`` (Anzahl neuer IDs),
        ``benachrichtigt`` (Anzahl Orgs).
    """
    version = (atlas_repo.version or "").strip()
    if not version or version == "unknown":
        return {
            "status": "skipped",
            "reason": "kein-version-pin",
            "atlas_version": version,
        }

    aktuell = _current_pflicht_ids(atlas_repo)
    bereits_getrackt = atlas_update_repository.list_atlas_versions(db)
    if version in bereits_getrackt:
        return {
            "status": "skipped",
            "reason": "version-bekannt",
            "atlas_version": version,
        }

    bekannte = _bekannte_pflicht_ids(db)
    if not bekannte:
        # Erster Lauf — Baseline mit leerer neu_hinzugefuegt-Liste.
        # Damit erzeugen wir KEINEN Push fuer Bestands-Pflichten.
        atlas_update_repository.create_update(
            db,
            atlas_version=version,
            neu_hinzugefuegt=sorted(aktuell),
        )
        db.commit()
        logger.info(
            "atlas_update_baseline",
            extra={"version": version, "pflichten_count": len(aktuell)},
        )
        return {
            "status": "baseline",
            "atlas_version": version,
            "neu": 0,
            "benachrichtigt": 0,
        }

    neue_ids = sorted(aktuell - bekannte)
    if not neue_ids:
        # Version neu, aber keine neuen Pflichten — wir legen trotzdem einen
        # Eintrag an, damit der Diff beim naechsten Reload effizient bleibt
        # (kein Re-Vergleich gegen alle Pflichten), aber OHNE Broadcast.
        atlas_update_repository.create_update(
            db, atlas_version=version, neu_hinzugefuegt=[],
        )
        db.commit()
        return {
            "status": "no-new-pflichten",
            "atlas_version": version,
            "neu": 0,
            "benachrichtigt": 0,
        }

    update = atlas_update_repository.create_update(
        db, atlas_version=version, neu_hinzugefuegt=neue_ids,
    )
    benachrichtigt = atlas_update_repository.broadcast_to_all_orgs(
        db, atlas_update=update,
    )
    db.commit()
    logger.info(
        "atlas_update_broadcast",
        extra={
            "version": version,
            "neu": len(neue_ids),
            "benachrichtigt": benachrichtigt,
        },
    )
    return {
        "status": "broadcast",
        "atlas_version": version,
        "neu": len(neue_ids),
        "benachrichtigt": benachrichtigt,
    }


__all__ = ["detect_and_broadcast"]
