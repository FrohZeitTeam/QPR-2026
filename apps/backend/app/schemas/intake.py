"""Pydantic-Schemas für die objektive Bestandsaufnahme (Intake-Redesign).

Catalog (Fragen+Optionen je QB/Item) · Antwort-Upsert · abgeleiteter Plan
(Stärken + priorisierte Maßnahmen mit Ein-Klick-Aktionen). Additiv neben den
Readiness-Schemas — der bisherige Score bleibt unberührt.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

IntakeSignal = Literal["stark", "teil", "offen", "nz"]
IntakeInputKind = Literal["single", "multi", "scale", "freetext_struct"]
IntakeActionKind = Literal["dokument", "prozess", "nachweis"]


# ─── Katalog (global) ─────────────────────────────────────────────────────────


class IntakeActionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    action_kind: IntakeActionKind
    target: str


class IntakeOptionOut(BaseModel):
    id: int
    option_key: str
    label: str
    signal: IntakeSignal
    sort_order: int
    is_default_nz: bool
    helptext: str | None = None
    actions: list[IntakeActionOut] = []


class IntakeQuestionOut(BaseModel):
    id: int
    item_id: int
    question_key: str
    prompt: str
    help_text: str | None = None
    input_kind: IntakeInputKind
    sort_order: int
    fact_key: str | None = None
    required: bool
    options: list[IntakeOptionOut] = []


class IntakeItemOut(BaseModel):
    item_id: int
    item_code: str
    text: str
    help_text: str | None = None
    evidence_hint: str | None = None
    questions: list[IntakeQuestionOut] = []


class IntakeQbGroup(BaseModel):
    qb_key: str
    qb_title: str
    bewertungstyp: str  # ABCD | binaer | freitext
    scorable: bool      # freitext (z. B. QB4) → False, nie eine Lücke
    items: list[IntakeItemOut] = []


class IntakeResponseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question_id: int
    selected_option_ids: list[int] = []
    scale_value: int | None = None
    freetext: str | None = None
    derived_signal: str | None = None
    answered_at: datetime | None = None


class IntakeCatalogResponse(BaseModel):
    assessment_id: int
    pruefteil: str
    qbs: list[IntakeQbGroup] = []
    responses: list[IntakeResponseOut] = []
    # Übersicht: wie viele Items sind „intake-migriert" (haben Fragen).
    migrated_item_count: int = 0
    total_question_count: int = 0


# ─── Antwort-Upsert (tenant) ──────────────────────────────────────────────────


class IntakeResponseUpsertRequest(BaseModel):
    selected_option_ids: list[int] = Field(default_factory=list)
    scale_value: int | None = None
    freetext: str | None = Field(default=None, max_length=5000)


# ─── Abgeleiteter Plan (derive()) ─────────────────────────────────────────────


class IntakePlanMassnahme(BaseModel):
    item_code: str
    qb_key: str
    text: str
    prioritaet: int  # 0 = severe (D), 1 = offen, 2 = teil
    actions: list[IntakeActionOut] = []


class IntakePlanStaerke(BaseModel):
    """Stärke mit lesbarem Item-Text (#37)."""
    item_code: str
    qb_key: str
    text: str


class IntakePlanResponse(BaseModel):
    assessment_id: int
    qb_ampeln: dict[str, str] = {}
    overall_ampel: str
    # Erklärung warum overall_ampel diesen Wert hat (#71)
    overall_ampel_reason: str = ""
    massnahmen: list[IntakePlanMassnahme] = []
    staerken: list[IntakePlanStaerke] = []
    answered_questions: int = 0
    total_questions: int = 0
