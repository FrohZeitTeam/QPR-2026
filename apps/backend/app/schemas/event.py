"""Pydantic-Schemas für Ereignis-/Risikolog (Modul 3)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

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
    action_text: str
    responsible_user_id: int | None = None
    due_date: date | None = None


class EventActionUpdateRequest(BaseModel):
    action_text: str | None = None
    responsible_user_id: int | None = None
    due_date: date | None = None
    done_at: datetime | None = None
    result_text: str | None = None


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
    title: str
    description: str
    # Pseudonym — z.B. "Person 3". Bitte KEINE Klardaten eintragen.
    sample_person_ref: str | None = None
    qb_key: QbKeyType | None = None


class EventUpdateRequest(BaseModel):
    event_type: EventType | None = None
    severity: SeverityType | None = None
    occurred_at: datetime | None = None
    title: str | None = None
    description: str | None = None
    sample_person_ref: str | None = None
    qb_key: QbKeyType | None = None
    status: StatusType | None = None
