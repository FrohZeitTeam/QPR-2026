"""Pydantic-Schemas für OrgPflichtStatus + History (Issue #246)."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


# ─── Enums als Literal-Types (Atlas-erweiterbar, keine harten SQL-Enums) ────

StatusWert = Literal[
    "erforderlich",
    "erfuellt",
    "nicht-erforderlich",
    "anlassbezogen",
    "klaerung-noetig",
    "in-arbeit",
]

StatusQuelle = Literal[
    "inferenz",
    "manuell",
    "dokument-import",
    "ki-dialog",
    "default",
]


# ─── Read-Schemas ────────────────────────────────────────────────────────────

class OrgPflichtStatusRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    pflicht_id: str
    status: StatusWert
    status_quelle: StatusQuelle
    ueberschrieben_durch: int | None = None
    ueberschrieben_am: datetime | None = None
    naechste_pruefung: date | None = None
    dokumente_links: list[Any] = Field(default_factory=list)
    notiz: str | None = None
    created_at: datetime
    updated_at: datetime


class OrgPflichtStatusHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_pflicht_status_id: int | None
    org_id: int
    pflicht_id: str
    alt_status: StatusWert | None
    alt_status_quelle: StatusQuelle | None
    neu_status: StatusWert
    neu_status_quelle: StatusQuelle
    geaendert_durch: int | None
    grund: str | None
    geaendert_am: datetime


# ─── Write-Schemas ───────────────────────────────────────────────────────────

class OrgPflichtStatusUpsert(BaseModel):
    """Vollständiger Upsert eines Status (Inferenz oder Manuell)."""
    pflicht_id: str
    status: StatusWert
    status_quelle: StatusQuelle = "manuell"
    naechste_pruefung: date | None = None
    dokumente_links: list[Any] = Field(default_factory=list)
    notiz: str | None = None
    # Optional: Begründung für Audit-Trail
    grund: str | None = None


class OrgPflichtStatusOverride(BaseModel):
    """User-Override eines Inferenz-Vorschlags (ADR 0004 Grundprinzip 2)."""
    pflicht_id: str
    status: StatusWert
    grund: str | None = Field(
        default=None,
        description="Optional, aber empfohlen — landet im History-Audit-Trail.",
    )


class OrgPflichtStatusBulkUpsertItem(BaseModel):
    """Ein Eintrag für bulk_upsert (typisch nach Inferenz-Engine-Lauf)."""
    pflicht_id: str
    status: StatusWert
    status_quelle: StatusQuelle = "inferenz"
    naechste_pruefung: date | None = None


class OrgPflichtStatusBulkUpsert(BaseModel):
    items: list[OrgPflichtStatusBulkUpsertItem]
    grund: str | None = None  # einmaliger Grund für alle History-Einträge
