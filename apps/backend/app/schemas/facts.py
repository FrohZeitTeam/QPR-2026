"""Pydantic-Schemas für die facts-Schicht (P1).

Read-only-Sicht der assemblierten Org-Wahrheit (`GET /api/org/facts`) + expliziter
Nutzer-Override (`PUT /api/org/facts/{fact_key}`). Additiv neben den bestehenden
Schemas; gibt NUR allowlistete fact_keys aus (PII-/Billing-Schutz, §6).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class FactView(BaseModel):
    """Ein einzelner, ausgelieferter Fakt mit Herkunft (§5.1)."""

    model_config = ConfigDict(from_attributes=True)

    fact_key: str
    value: Any = None
    source: str
    confidence: str
    reason: str | None = None
    valid_at: datetime | None = None


class OrgFactsResponse(BaseModel):
    org_id: int
    facts: list[FactView] = []


class FactUpsertRequest(BaseModel):
    value: Any = None
    reason: str | None = None


class Prefill(BaseModel):
    """Vorbefüllungs-Vorschlag je intake-Frage (§5.3) — immer überschreibbar."""

    option_keys: list[str] | None = None
    value: Any = None
    source: str
    reason: str
