"""Pydantic-Schemas für die Digest-API (P5)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, field_validator

from app.models.digest import DIGEST_KINDS


class DigestSubscriptionOut(BaseModel):
    """Abonnement-Einstellungen je Digest-Typ (Ausgabe)."""
    digest_kind: str
    enabled: bool
    weekday: int | None  # 0=Mo..6=So; None = Default
    recipients_role: str  # CSV, z.B. 'inhaber,qmb'
    updated_at: datetime

    model_config = {"from_attributes": True}


class DigestSubscriptionIn(BaseModel):
    """Einstellungen zum Setzen/Aktualisieren."""
    digest_kind: str
    enabled: bool = True
    weekday: int | None = None
    recipients_role: str = "inhaber,qmb"

    @field_validator("digest_kind")
    @classmethod
    def validate_kind(cls, v: str) -> str:
        if v not in DIGEST_KINDS:
            raise ValueError(f"Unbekannter digest_kind: {v!r}. Erlaubt: {sorted(DIGEST_KINDS)}")
        return v

    @field_validator("weekday")
    @classmethod
    def validate_weekday(cls, v: int | None) -> int | None:
        if v is not None and not (0 <= v <= 6):
            raise ValueError("weekday muss zwischen 0 (Montag) und 6 (Sonntag) liegen")
        return v


class DigestSettingsResponse(BaseModel):
    """Alle Abonnements der Org."""
    subscriptions: list[DigestSubscriptionOut]


class DigestSettingsUpdate(BaseModel):
    """Batch-Update: Liste von Abo-Einstellungen."""
    subscriptions: list[DigestSubscriptionIn]


class DigestRowOut(BaseModel):
    category: str
    text: str
    extra: dict[str, Any] = {}


class DigestPreviewResponse(BaseModel):
    """Vorschau-Payload des nächsten Digests (kein Versand)."""
    kind: str
    period_key: str
    item_count: int
    rows: list[DigestRowOut]
