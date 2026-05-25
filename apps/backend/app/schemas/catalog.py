"""Pydantic-Schemas für den Checklisten-Katalog (Modul 1 — global)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.schemas.facts import Prefill


class CatalogIntakeQuestion(BaseModel):
    """Intake-Frage je Item im aktiven Katalog — additiv, inkl. Vorbefüllung (§5.3)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    question_key: str
    prompt: str
    input_kind: str
    fact_key: str | None = None
    # Vorbefüllungs-Vorschlag aus Facts (§5.3); null, wenn nichts ableitbar.
    prefill: Prefill | None = None


class CatalogItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_code: str
    text: str
    help_text: str | None
    evidence_hint: str | None
    sort_order: int
    # Additiv: intake-Fragen des Items mit Vorbefüllung (leer für Legacy-Items).
    intake_questions: list[CatalogIntakeQuestion] = []


class CatalogAspectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    qb_key: str
    qb_title: str
    aspect_code: str
    aspect_title: str
    sort_order: int
    # QPR-Feinschliff: steuert die Eingabeart im Wizard (ABCD/binaer/freitext)
    bewertungstyp: str = "ABCD"
    auftragsabhaengig: bool = False
    filter_hinweis: str | None = None
    items: list[CatalogItemResponse] = []


class CatalogVersionMeta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pruefteil: str
    version: str
    valid_from: date
    is_active: bool
    created_at: datetime


class CatalogTreeResponse(BaseModel):
    """Vollständiger Katalogbaum: Version-Meta + Aspekte mit Items, gruppiert nach QB."""

    version: CatalogVersionMeta
    aspects: list[CatalogAspectResponse]
    total_items: int
