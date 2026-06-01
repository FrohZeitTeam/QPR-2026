"""Atlas-Admin-API — R&D-Operatoren-Endpoints (ADR 0005).

Endpoints (alle hinter ``require_admin`` — R&D-Whitelist via is_admin-Flag):
* ``GET  /api/admin/atlas/reife-stats`` — Verteilung der Reifegrade.
* ``GET  /api/admin/atlas/pflichten``   — ALLE Master-Pflichten inkl. entwurf.

Sinn
----
Das Live-Cockpit filtert ``atlas_reife == 'entwurf'`` aus, weil diese
Pflichten juristisch ungepruefte KI-Recherche sind. Das R&D-Dashboard MUSS
diese Pflichten trotzdem sehen — Reviewer/Juristen brauchen den vollen
Pool, um Stueck fuer Stueck auf ``review`` und ``freigegeben`` zu heben.

Tenant-Isolation
----------------
Reife-Stats sind org-unabhaengig (Plattform-Wissen). Die Rollen-Schranke
``require_admin`` ist der einzige Schutzmechanismus.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from app.atlas.loader import _reife_of
from app.core.auth import CurrentContext, require_admin

router = APIRouter(prefix="/api/admin/atlas", tags=["admin-atlas"])


class ReifeStatsResponse(BaseModel):
    """Verteilung der atlas_reife-Werte ueber alle Master-Pflichten."""

    entwurf: int = Field(..., description="KI-recherchiert, juristisch UNGEPRUEFT — im Live-Cockpit ausgeblendet.")
    review: int = Field(..., description="In juristischer Pruefung — im Cockpit nur mit Disclaimer.")
    freigegeben: int = Field(..., description="Juristisch freigegeben — regulaer im Cockpit.")
    gesamt: int = Field(..., description="Summe der Master-Pflichten (ohne Aliase).")
    live_sichtbar: int = Field(..., description="Anzahl der im Live-Cockpit angezeigten Pflichten (review+freigegeben).")


class AdminPflichtRow(BaseModel):
    """Eintrag fuer die R&D-Pflicht-Liste — wenig Felder, viel Reife."""

    id: str
    titel: str
    kategorie: str
    atlas_reife: str
    tier: str | None = None


def _get_atlas_repo(request: Request):
    repo = getattr(request.app.state, "atlas_repo", None)
    if repo is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Atlas wird noch geladen oder ist nicht konfiguriert",
        )
    return repo


@router.get("/reife-stats", response_model=ReifeStatsResponse)
def get_reife_stats(
    request: Request,
    _ctx: CurrentContext = Depends(require_admin),
) -> ReifeStatsResponse:
    """Liefert die Verteilung der Reifegrade — fuer das R&D-Dashboard.

    Beispiel: ``{"entwurf": 191, "review": 30, "freigegeben": 0, "gesamt": 221,
    "live_sichtbar": 30}``. Wenn ``live_sichtbar`` klein ist, ist das Cockpit
    duenn besetzt und Reviewer muessen Entwuerfe hochziehen.
    """
    repo = _get_atlas_repo(request)
    stats = repo.reife_stats()
    return ReifeStatsResponse(
        entwurf=stats["entwurf"],
        review=stats["review"],
        freigegeben=stats["freigegeben"],
        gesamt=stats["gesamt"],
        live_sichtbar=stats["review"] + stats["freigegeben"],
    )


@router.get("/pflichten", response_model=list[AdminPflichtRow])
def list_pflichten_including_entwurf(
    request: Request,
    _ctx: CurrentContext = Depends(require_admin),
) -> list[AdminPflichtRow]:
    """ALLE Master-Pflichten inkl. ``atlas_reife=entwurf`` — fuer R&D-Tabelle.

    Sortiert nach (reife, kategorie, id), damit Entwuerfe geblockt oben
    auftauchen und Reviewer den naechsten Kandidaten sofort sehen."""
    repo = _get_atlas_repo(request)
    rows = [
        AdminPflichtRow(
            id=p.id,
            titel=p.titel,
            kategorie=p.kategorie,
            atlas_reife=_reife_of(p),
            tier=repo.get_tier(p.id),
        )
        for p in repo.get_all_including_entwurf()
    ]
    # Reihenfolge: entwurf < review < freigegeben — Reviewer sehen offene
    # Punkte oben.
    reife_order = {"entwurf": 0, "review": 1, "freigegeben": 2}
    rows.sort(key=lambda r: (reife_order.get(r.atlas_reife, 99), r.kategorie, r.id))
    return rows
