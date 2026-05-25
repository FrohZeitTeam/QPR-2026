"""Pydantic-Schemas für das Fall-/Plausibilitäts-Modul (Projekt P3, R2).

Datenschutz (DSGVO Art. 25): person_ref + alle Freitexte werden gegen ein
einfaches Klardaten-Muster geprüft (kein Pseudonym → 422). Pattern aus
schemas/event.py wiederverwendet.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Muster, die auf Klardaten statt Pseudonym hindeuten (Privacy by Design).
_EMAIL_RE = re.compile(r"@")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{2}\.\d{2}\.\d{4}")
_FULLNAME_RE = re.compile(r"[A-ZÄÖÜ][a-zäöüß]{2,}\s+[A-ZÄÖÜ][a-zäöüß]{2,}")


def _pseudonym_ok(v: str | None) -> str | None:
    """Lehnt offensichtliche Klardaten ab — Pseudonym Pflicht (z. B. „Person 3")."""
    if v is None or v == "":
        return v
    if _EMAIL_RE.search(v) or _DATE_RE.search(v) or _FULLNAME_RE.search(v):
        raise ValueError(
            "Bitte ein Pseudonym verwenden (z. B. „Person 3“) – keine Klarnamen, "
            "Geburtsdaten oder E-Mail-Adressen."
        )
    return v


PruefteilType = Literal["1a", "1b"]
MobilitaetType = Literal["mobil", "eingeschr", "immobil"]
KognitionType = Literal["unauffaellig", "leicht_mittel", "schwer"]
HkpAufwandType = Literal["keiner", "gering", "hoch"]
CaseStatusType = Literal["aktiv", "archiviert"]

QbKeyType = Literal["QB1", "QB2", "QB3", "QB4", "QB5"]
GliedType = Literal["bedarf", "planung", "durchfuehrung", "wirksamkeit", "nachsteuerung"]
SignalType = Literal["stark", "teil", "offen", "nz"]
SignalStrangType = Literal["ergebnisqualitaet", "schutz", "info"]


# ─── CareCase ──────────────────────────────────────────────────────────────────


class CaseCreateRequest(BaseModel):
    # Pseudonym — z. B. „Person 3". KEINE Klardaten.
    person_ref: str = Field(min_length=1, max_length=40)
    pruefteil: PruefteilType | None = None
    mobilitaet: MobilitaetType | None = None
    kognition: KognitionType | None = None
    hkp_aufwand: HkpAufwandType | None = None
    in_musterstichprobe: bool = False

    _check_pseudonym = field_validator("person_ref")(_pseudonym_ok)


class CaseUpdateRequest(BaseModel):
    person_ref: str | None = Field(default=None, min_length=1, max_length=40)
    pruefteil: PruefteilType | None = None
    mobilitaet: MobilitaetType | None = None
    kognition: KognitionType | None = None
    hkp_aufwand: HkpAufwandType | None = None
    in_musterstichprobe: bool | None = None
    status: CaseStatusType | None = None

    _check_pseudonym = field_validator("person_ref")(_pseudonym_ok)


class CaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    public_token: str
    org_id: int
    pruefteil: str
    # Pseudonym — keine Klardaten.
    person_ref: str
    mobilitaet: str | None
    kognition: str | None
    hkp_aufwand: str | None
    in_musterstichprobe: bool
    status: str
    created_at: datetime
    updated_at: datetime


# ─── Chain-Link ──────────────────────────────────────────────────────────────


class ChainLinkUpdateRequest(BaseModel):
    """Ein Kettenglied setzen (PUT …/chain/{aspect_code}/{glied})."""

    qb_key: QbKeyType
    item_code: str | None = Field(default=None, max_length=20)
    signal: SignalType
    signal_strang: SignalStrangType = "ergebnisqualitaet"
    belegt_durch_event_id: int | None = None
    # Pseudonym-sichere Notiz — keine Klardaten.
    note: str | None = Field(default=None, max_length=2000)

    _check_note = field_validator("note")(_pseudonym_ok)


# ─── Vertretbar-Quittung ───────────────────────────────────────────────────────


class VertretbarRequest(BaseModel):
    """Befund als „im Gespräch erklärbar" quitten — DECKT NIE ZU (§6.3 Pkt 5)."""

    vertretbar: bool = True
