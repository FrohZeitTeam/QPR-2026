"""Atlas-Reifegrad-Audit-Service (Sprint 3).

Schreibt jeden Wechsel des ``atlas_reife``-Werts einer Pflicht in den
Audit-Trail (Tabelle ``atlas_reife_audit``). Wird aufgerufen:

1. Von der Admin-API, wenn ein R&D-Reviewer manuell einen Reifegrad bumped
   (z. B. ``entwurf`` -> ``review`` nach juristischer Pruefung).
2. Vom Atlas-Sync-Hook, wenn ein neuer qm-research-Snapshot Reifegrad-Werte
   in den YAMLs aendert — der Audit-Trail dokumentiert dann den
   System-Wechsel mit ``geaendert_durch=None`` und ``grund="atlas-sync"``.

Idempotenz
----------
``record_reife_change`` ist NICHT no-op-idempotent: ein gleicher (alt, neu)-
Eintrag waere ein legitimer zweiter Wechsel und gehoert geloggt. Der
Sync-Hook ``sync_reife_changes`` ist NUR fuer ECHTE Diffs idempotent — wir
schreiben dort nur, wenn alt != neu.
"""
from __future__ import annotations

import logging
from typing import Iterable

from sqlalchemy.orm import Session

from app.atlas.loader import AtlasRepository, _reife_of
from app.models.atlas_reife_audit import REIFE_VALUES, AtlasReifeAudit
from app.repositories import atlas_reife_audit_repository as repo

logger = logging.getLogger(__name__)


SYSTEM_GRUND = "atlas-sync"


def record_reife_change(
    db: Session,
    *,
    pflicht_id: str,
    alt: str | None,
    neu: str,
    user_id: int | None,
    grund: str | None,
    atlas_version: str | None,
) -> AtlasReifeAudit:
    """Schreibt einen Audit-Eintrag und committed.

    Wirft ``ValueError``, wenn ``neu`` nicht im erlaubten Werteset liegt —
    fail-fast, weil ein falscher Wert eine Korruption der Reife-Stats nach
    sich ziehen wuerde. ``alt`` darf None sein (erster Audit-Eintrag) oder
    den Vorzustand tragen.
    """
    if neu not in REIFE_VALUES:
        raise ValueError(
            f"Ungueltiger Ziel-Reifegrad: {neu!r}. Erlaubt: {REIFE_VALUES}",
        )
    if alt is not None and alt not in REIFE_VALUES:
        raise ValueError(
            f"Ungueltiger Vor-Reifegrad: {alt!r}. Erlaubt: None oder {REIFE_VALUES}",
        )

    entry = repo.append(
        db,
        pflicht_id=pflicht_id,
        alt_reife=alt,
        neu_reife=neu,
        geaendert_durch=user_id,
        grund=grund,
        atlas_version_sha=atlas_version,
    )
    db.commit()
    return entry


def get_history(db: Session, pflicht_id: str) -> list[AtlasReifeAudit]:
    """History einer Pflicht — neueste zuerst, hartes Limit im Repository."""
    return repo.list_for_pflicht(db, pflicht_id=pflicht_id)


def sync_reife_changes(
    db: Session, *, atlas_repo: AtlasRepository,
) -> dict[str, int]:
    """Vergleicht die aktuelle Atlas-Reife mit dem letzten Audit-Stand und
    schreibt Audit-Eintraege fuer alle echten Wechsel.

    Wird beim Atlas-(Re-)Load gerufen (App-Boot oder ``sync_atlas.sh`` ->
    Reload). Eintraege bekommen ``user_id=None`` und ``grund='atlas-sync'``.

    Bei ``alt == neu`` passiert nichts (kein Spam-Eintrag bei jedem Reload).
    Beim ALLER-ersten Lauf (Audit-Tabelle leer) gehen wir DEFENSIV vor und
    schreiben fuer jede Pflicht den aktuellen Wert mit ``alt=None`` — so wird
    der Audit-Trail zur Quelle der Wahrheit ab Sprint 3. Spaetere Reloads
    diffen dann nur noch echte Aenderungen.

    Returns:
        Dict mit ``written`` (Anzahl Audit-Zeilen), ``baseline`` (True beim
        Erstlauf), ``atlas_version``.
    """
    aktuelle: dict[str, str] = {}
    for p in atlas_repo.get_all_including_entwurf():
        # Atlas erlaubt theoretisch unbekannte Reife-Werte; wir loggen die,
        # nehmen sie aber NICHT in den Audit-Trail auf — der CHECK-Constraint
        # wuerde sonst werfen und den Boot brechen.
        r = _reife_of(p)
        if r not in REIFE_VALUES:
            logger.warning(
                "atlas_reife_audit_skip_unbekannter_wert",
                extra={"pflicht_id": p.id, "atlas_reife": r},
            )
            continue
        aktuelle[p.id] = r

    last = repo.latest_reife_by_pflicht(db)
    is_baseline = not last
    atlas_version = (atlas_repo.version or None) if atlas_repo.version != "unknown" else None

    written = 0
    for pid, neu in aktuelle.items():
        alt = last.get(pid)
        if alt == neu:
            continue
        repo.append(
            db,
            pflicht_id=pid,
            alt_reife=alt,  # None beim Baseline-Lauf, sonst Vorzustand
            neu_reife=neu,
            geaendert_durch=None,
            grund=SYSTEM_GRUND,
            atlas_version_sha=atlas_version,
        )
        written += 1

    if written:
        db.commit()
        logger.info(
            "atlas_reife_audit_sync",
            extra={
                "written": written,
                "baseline": is_baseline,
                "atlas_version": atlas_version,
            },
        )

    return {
        "written": written,
        "baseline": int(is_baseline),
        "atlas_version": atlas_version or "",
    }


def kategorie_breakdown(atlas_repo: AtlasRepository) -> dict[str, dict[str, int]]:
    """Reife-Verteilung pro Kategorie — fuer das R&D-Dashboard.

    Liefert ``{kategorie: {entwurf:N, review:M, freigegeben:K}}``. Aliase
    werden wie in ``reife_stats`` ausgelassen.
    """
    out: dict[str, dict[str, int]] = {}
    for p in atlas_repo.get_all_including_entwurf():
        r = _reife_of(p)
        if r not in REIFE_VALUES:
            continue
        bucket = out.setdefault(
            p.kategorie, {"entwurf": 0, "review": 0, "freigegeben": 0},
        )
        bucket[r] += 1
    return out


__all__ = [
    "record_reife_change",
    "get_history",
    "sync_reife_changes",
    "kategorie_breakdown",
    "SYSTEM_GRUND",
]
