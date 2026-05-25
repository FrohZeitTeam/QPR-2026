"""Schemas für den Fristen-Wächter / „Heute"-Überblick (#14)."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel


class CockpitDocItem(BaseModel):
    id: int
    title: str
    qb_key: str | None = None
    doc_type: str
    frist: date
    tage_bis: int  # negativ = überfällig
    kind: Literal["abgelaufen", "faellig"]


class CockpitActionItem(BaseModel):
    id: int
    event_id: int
    event_title: str
    action_text: str
    due_date: date
    tage_bis: int
    kind: Literal["ueberfaellig", "faellig"]


class CockpitTodayResponse(BaseModel):
    alles_gruen: bool
    total: int
    dokumente: list[CockpitDocItem]
    massnahmen: list[CockpitActionItem]
