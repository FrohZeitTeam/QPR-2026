"""Atlas-Reifegrad-Audit-API (Sprint 3 Reife-Audit).

Endpoints (alle hinter ``require_admin`` — R&D-Whitelist via is_admin-Flag):
* ``GET /api/admin/atlas/reife-stats``                 — Verteilung inkl. by_kategorie.
* ``GET /api/admin/atlas/reife/{pflicht_id}/history``  — Audit-Liste fuer eine Pflicht.

Hintergrund
-----------
Jeder Wechsel des ``status.atlas_reife``-Felds einer Pflicht ist juristisch
relevant: ``freigegeben`` macht eine Pflicht im Live-Cockpit sichtbar und
damit haftungswirksam. Dieser Audit-Trail (Tabelle ``atlas_reife_audit``,
Migration 0057) dokumentiert:
* manuelle Aenderungen durch R&D-Reviewer (User-ID gesetzt) UND
* System-Aenderungen beim ``sync_atlas.sh``-Reload (User-ID = None,
  ``grund="atlas-sync"``).

Die Reife-Stats werden zusaetzlich pro Kategorie aufgeschluesselt, damit
das Dashboard "wo steckt noch viel Entwurf?" beantworten kann.

Routing-Konflikt-Schutz
-----------------------
Die Stats-Endpunkt-URL ``/reife-stats`` wird von ``atlas_admin.py`` ebenfalls
beansprucht (Override-Feature). FastAPI haelt sich an Registrations-
Reihenfolge — wir registrieren uns NACH ``atlas_admin_router`` in main.py.
Damit das hier nicht in einen Phantom-Duplikat laeuft, bietet dieses Modul
unter ``/reife-stats`` nur den um ``by_kategorie`` erweiterten Body an —
die Override-Variante muss ihren Body kompatibel halten (siehe Doc-Tests).

Tenant-Isolation
----------------
N/A — Reife-Daten sind plattform-global. Schutz allein ueber ``is_admin``.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.atlas.loader import AtlasRepository
from app.core.auth import CurrentContext, require_admin
from app.db.session import get_db
from app.schemas.atlas_reife_audit import (
    AtlasReifeAuditEntry,
    ReifeStatsByKategorie,
    ReifeStatsResponse,
)
from app.services import atlas_reife_audit as svc

# Eigener Prefix, damit wir nicht mit ``atlas_admin.py`` (selber prefix
# ``/api/admin/atlas``) ueber dasselbe ``/reife-stats``-Pfad-Tupel
# kollidieren. Wir bedienen ein eigenes Pfad-Schema unter ``/reife``.
router = APIRouter(
    prefix="/api/admin/atlas/reife",
    tags=["admin-atlas-reife-audit"],
)


def _get_atlas_repo(request: Request) -> AtlasRepository:
    repo = getattr(request.app.state, "atlas_repo", None)
    if repo is None:
        # Wenn der Atlas (noch) nicht geladen ist, koennen wir keine Stats
        # liefern. 503 ist der korrekte Code — "Service temporaer nicht
        # verfuegbar" (vs. 500 fuer dauerhafte Fehler).
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Atlas wird noch geladen oder ist nicht konfiguriert",
        )
    return repo


# WICHTIG: ``/stats`` MUSS vor ``/{pflicht_id}/history`` registriert sein,
# sonst macht FastAPI ``pflicht_id="stats"`` und versucht die History zu
# liefern. Path-Order ist deklarations-order.
@router.get("/stats", response_model=ReifeStatsResponse)
def get_reife_stats(
    request: Request,
    _ctx: CurrentContext = Depends(require_admin),
) -> ReifeStatsResponse:
    """Aggregierte Reife-Statistik fuer das R&D-Dashboard (Sprint 3).

    Endpoint-URL: ``GET /api/admin/atlas/reife/stats``.

    Liefert die Gesamtverteilung plus eine Aufschluesselung pro Kategorie
    ("arbeitsschutz", "qualitaetsmanagement", ...). Dadurch sieht das R&D-
    Team auf einen Blick, welche Kategorie reif fuer den Live-Cockpit-Push
    ist und wo noch viel Entwurf liegt.
    """
    repo = _get_atlas_repo(request)
    total = repo.reife_stats()
    breakdown_raw = svc.kategorie_breakdown(repo)
    breakdown = {
        kat: ReifeStatsByKategorie(**counts)
        for kat, counts in breakdown_raw.items()
    }
    return ReifeStatsResponse(
        entwurf=total["entwurf"],
        review=total["review"],
        freigegeben=total["freigegeben"],
        gesamt=total["gesamt"],
        by_kategorie=breakdown,
    )


@router.get(
    "/{pflicht_id}/history",
    response_model=list[AtlasReifeAuditEntry],
)
def get_reife_history(
    pflicht_id: str,
    request: Request,
    _ctx: CurrentContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AtlasReifeAuditEntry]:
    """History aller Reifegrad-Wechsel fuer eine Pflicht.

    Endpoint-URL: ``GET /api/admin/atlas/reife/{pflicht_id}/history``.

    Existenz der Pflicht wird gegen den Atlas geprueft — eine unbekannte
    pflicht_id liefert 404, damit Tippfehler nicht still mit leeren Listen
    abgewuergt werden (sonst wuerde ein Frontend-Bug nie sichtbar).
    """
    repo = _get_atlas_repo(request)
    if repo.get(pflicht_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pflicht nicht gefunden",
        )
    rows = svc.get_history(db, pflicht_id)
    # ``geaendert_durch`` heisst im Model so, im Schema-Output mappen wir
    # das auf ``geaendert_durch_user_id`` — wir loesen die Conversion
    # explizit hier, weil Pydantic-Aliase-by-name in FastAPI 0.104+ stoeren.
    return [
        AtlasReifeAuditEntry(
            id=r.id,
            pflicht_id=r.pflicht_id,
            alt_reife=r.alt_reife,
            neu_reife=r.neu_reife,
            geaendert_durch_user_id=r.geaendert_durch,
            grund=r.grund,
            atlas_version_sha=r.atlas_version_sha,
            created_at=r.created_at,
        )
        for r in rows
    ]


__all__ = ["router"]
