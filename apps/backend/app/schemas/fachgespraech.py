"""Pydantic-Schemas für den KI-Fachgespräch-Simulator (Projekt P8).

Jede Antwort, die ein Gespräch betrifft, trägt das ``disclaimer``-Feld (Spec §5/§12):
der Übungshinweis ist dauerhaft präsent — in API-Response und UI.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Mode = Literal["einfach", "standard", "streng"]
QbKey = Literal["QB1", "QB2", "QB3", "QB4", "QB5"]


# ── Optionen ──────────────────────────────────────────────────────────────────


class QbOption(BaseModel):
    qb_key: str
    qb_title: str
    bewertungstyp: str


class ModeOption(BaseModel):
    key: str
    label: str


class OptionsResponse(BaseModel):
    pruefteil: str
    qbs: list[QbOption]
    modes: list[ModeOption]
    disclaimer: str


# ── Turns ─────────────────────────────────────────────────────────────────────


class TurnResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    seq: int
    item_code: str | None = None
    frage: str
    antwort: str | None = None
    bewertung: str | None = None
    feedback: str | None = None
    feedback_json: dict | None = None
    created_at: datetime


# ── Sessions ──────────────────────────────────────────────────────────────────


class SessionCreateRequest(BaseModel):
    qb_key: QbKey
    mode: Mode = "standard"


class SessionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    qb_key: str
    pruefteil: str
    mode: str
    status: str
    created_at: datetime
    closed_at: datetime | None = None


class SessionDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    qb_key: str
    pruefteil: str
    mode: str
    status: str
    facts_snapshot: dict | None = None
    summary_json: dict | None = None
    created_at: datetime
    closed_at: datetime | None = None
    turns: list[TurnResponse] = Field(default_factory=list)
    disclaimer: str


class StartSessionResponse(BaseModel):
    session: SessionSummary
    frage: TurnResponse
    disclaimer: str


class AnswerRequest(BaseModel):
    antwort: str = Field(min_length=1, max_length=4000)


class AnswerResponse(BaseModel):
    bewerteter_turn: TurnResponse
    naechste_frage: TurnResponse | None = None
    abgeschlossen: bool = False
    disclaimer: str


class FinishResponse(BaseModel):
    summary: dict
    disclaimer: str
