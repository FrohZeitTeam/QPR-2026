"""Pydantic-Schemas fuer den Atlas-Reifegrad-Audit-Trail (Sprint 3 Reife-Audit)."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AtlasReifeAuditEntry(BaseModel):
    """Eine einzelne Audit-Zeile in der History einer Pflicht.

    ``geaendert_durch_user_id`` ist ``None``, wenn der Wechsel von einem
    System-Prozess (Atlas-Sync) kam oder der User mittlerweile geloescht
    ist. ``grund`` ist Freitext, ``atlas_version_sha`` pinnt den Wechsel
    an einen qm-research-Snapshot.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    pflicht_id: str
    alt_reife: str | None = Field(None, description="None bei erstem Audit-Eintrag.")
    neu_reife: str
    # Im Model heisst die FK-Spalte ``geaendert_durch`` — im API-Body wollen
    # wir das explizite ``..._user_id``-Suffix, weil das fuer das Frontend
    # selbsterklaerend ist. Der API-Handler erledigt die Konvertierung.
    geaendert_durch_user_id: int | None = Field(
        None,
        description="None bei System-Aenderungen (Atlas-Sync) oder geloeschtem User.",
    )
    grund: str | None
    atlas_version_sha: str | None
    created_at: datetime


class ReifeStatsByKategorie(BaseModel):
    """Reifegrad-Verteilung innerhalb einer Kategorie."""

    entwurf: int = 0
    review: int = 0
    freigegeben: int = 0


class ReifeStatsResponse(BaseModel):
    """Aggregierte Reifegrad-Statistiken — fuer das R&D-Dashboard."""

    entwurf: int = Field(..., description="KI-recherchiert, juristisch UNGEPRUEFT.")
    review: int = Field(..., description="In juristischer Pruefung.")
    freigegeben: int = Field(..., description="Juristisch freigegeben.")
    gesamt: int = Field(..., description="Master-Pflichten gesamt (ohne Aliase).")
    by_kategorie: dict[str, ReifeStatsByKategorie] = Field(
        default_factory=dict,
        description="Verteilung pro Kategorie (z. B. 'arbeitsschutz' → {entwurf:2,..}).",
    )


__all__ = [
    "AtlasReifeAuditEntry",
    "ReifeStatsByKategorie",
    "ReifeStatsResponse",
]
