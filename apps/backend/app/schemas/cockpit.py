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


class CockpitWeiterbildungItem(BaseModel):
    mitarbeiter_id: int
    mitarbeiter_name: str
    weiterbildungs_typ: str
    gueltig_bis: date
    tage_bis: int  # negativ = abgelaufen
    kind: Literal["abgelaufen", "faellig"]


class CockpitTodayResponse(BaseModel):
    alles_gruen: bool
    total: int
    dokumente: list[CockpitDocItem]
    massnahmen: list[CockpitActionItem]
    # Ablaufende/abgelaufene Pflicht-Weiterbildungen (neuester Eintrag je
    # MA+Typ) — R15-2: /laufend meldete „alles grün", während Dashboard und
    # Prüfmodus rote Nachweis-Abläufe zeigten.
    weiterbildungen: list[CockpitWeiterbildungItem] = []
    # Anstehender Prüfungstermin im 30-Tage-Fenster (None = keiner gesetzt).
    pruefung_in_tagen: int | None = None
