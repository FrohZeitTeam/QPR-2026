"""Schemas für das QM-Prüfsiegel (#18)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class SealResponse(BaseModel):
    """Siegel-Status der eigenen Org (authentifiziert)."""
    eligible: bool
    org_name: str
    pruefteil: str | None = None
    ampel: str
    completed_at: datetime | None = None
    stand: datetime | None = None
    code: str  # öffentlicher Verifikations-Code (Assessment-Token)


class SealVerifyResponse(BaseModel):
    """Öffentliche Verifikation (kein Login)."""
    valid: bool
    org_name: str
    pruefteil: str | None = None
    stand: datetime | None = None
