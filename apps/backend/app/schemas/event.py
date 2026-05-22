"""Pydantic-Schemas für Ereignis-/Risikolog (Modul 3)."""

from __future__ import annotations

import re
from datetime import date, datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Muster, die auf Klardaten statt Pseudonym hindeuten (Privacy by Design, Art. 25).
_EMAIL_RE = re.compile(r"@")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{2}\.\d{2}\.\d{4}")
_FULLNAME_RE = re.compile(r"[A-ZÄÖÜ][a-zäöüß]{2,}\s+[A-ZÄÖÜ][a-zäöüß]{2,}")


def _pseudonym_ok(v: str | None) -> str | None:
    """Lehnt offensichtliche Klardaten ab — sample_person_ref muss ein Pseudonym
    sein (z. B. 'Person 3', 'Bewohner A'), keine Klarnamen/Geburtsdaten/E-Mails."""
    if v is None or v == "":
        return v
    if _EMAIL_RE.search(v) or _DATE_RE.search(v) or _FULLNAME_RE.search(v):
        raise ValueError(
            "Bitte ein Pseudonym verwenden (z. B. 'Person 3') — keine Klarnamen, "
            "Geburtsdaten oder E-Mail-Adressen."
        )
    return v


def _not_in_future(v: datetime | None) -> datetime | None:
    """Ereigniszeitpunkt darf nicht in der Zukunft liegen."""
    if v is None:
        return v
    now = datetime.now(timezone.utc)
    compare = v if v.tzinfo is not None else v.replace(tzinfo=timezone.utc)
    if compare > now:
        raise ValueError("occurred_at darf nicht in der Zukunft liegen")
    return v

EventType = Literal[
    "sturz",
    "beschwerde",
    "gewalt_vernachlaessigung",
    "medikationsfehler",
    "dekubitus",
    "infektion",
    "beinahe_ereignis",
    "sonstiges",
]

SeverityType = Literal["niedrig", "mittel", "hoch", "kritisch"]

StatusType = Literal["offen", "in_bearbeitung", "erledigt"]

QbKeyType = Literal["QB1", "QB2", "QB3", "QB4", "QB5"]


# ─── EventAction Schemas ──────────────────────────────────────────────────────


class EventActionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    event_id: int
    action_text: str
    responsible_user_id: int | None
    due_date: date | None
    done_at: datetime | None
    result_text: str | None
    created_at: datetime
    updated_at: datetime


class EventActionCreateRequest(BaseModel):
    action_text: str = Field(max_length=2000)
    responsible_user_id: int | None = None
    due_date: date | None = None


class EventActionUpdateRequest(BaseModel):
    action_text: str | None = Field(default=None, max_length=2000)
    responsible_user_id: int | None = None
    due_date: date | None = None
    done_at: datetime | None = None
    result_text: str | None = Field(default=None, max_length=2000)


# ─── Event Schemas ────────────────────────────────────────────────────────────


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    event_type: str
    severity: str
    occurred_at: datetime
    # Pseudonym-Referenz — ausschließlich z.B. "Person 3", keine Klardaten
    sample_person_ref: str | None
    qb_key: str | None
    title: str
    description: str
    status: str
    reported_by_user_id: int | None
    closed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    actions: list[EventActionResponse] = []


class EventCreateRequest(BaseModel):
    event_type: EventType
    severity: SeverityType
    occurred_at: datetime
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=5000)
    # Pseudonym — z.B. "Person 3". Bitte KEINE Klardaten eintragen.
    sample_person_ref: str | None = Field(default=None, max_length=20)
    qb_key: QbKeyType | None = None

    _check_occurred = field_validator("occurred_at")(_not_in_future)
    _check_pseudonym = field_validator("sample_person_ref")(_pseudonym_ok)


class EventUpdateRequest(BaseModel):
    event_type: EventType | None = None
    severity: SeverityType | None = None
    occurred_at: datetime | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1, max_length=5000)
    sample_person_ref: str | None = Field(default=None, max_length=20)
    qb_key: QbKeyType | None = None
    status: StatusType | None = None

    _check_occurred = field_validator("occurred_at")(_not_in_future)
    _check_pseudonym = field_validator("sample_person_ref")(_pseudonym_ok)
