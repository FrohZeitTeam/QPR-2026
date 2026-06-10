"""Pydantic-Schemas für QPR-Readiness-Check (Modul 1)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# QPR-Feinschliff: A/B/C/D (personenbezogen), ja/nein/tnz (binär), entfaellt/offen
# + Altwerte (für Alt-Assessments auf Version 2026.1).
AnswerStatus = Literal[
    "erfuellt", "teilweise", "offen", "nicht_zutreffend",
    "A", "B", "C", "D", "entfaellt", "ja", "nein", "tnz",
]
AssessmentStatus = Literal["in_progress", "completed", "archived"]


# ─── Requests ────────────────────────────────────────────────────────────────


class AssessmentCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    # pruefteil: optional, falls explizit überschrieben werden soll.
    # Normalerweise wird die aktive Version der Org-pruefteil gebunden.
    pruefteil: str | None = None
    # Prüfjahr (#Versionierung): explizit wählbar; ohne Angabe → aktuelles Jahr.
    pruefjahr: int | None = Field(default=None, ge=2025, le=2099)


class AssessmentPatchRequest(BaseModel):
    """Teilweise Aktualisierung eines Assessments (z. B. Umbenennung) (#40)."""
    title: str | None = Field(default=None, max_length=200)


class AnswerUpsertRequest(BaseModel):
    status: AnswerStatus
    note: str | None = Field(default=None, max_length=5000)
    # Bei C/D-Einstufung: bereits negative Folgen eingetreten? (→ D statt C)
    negative_folgen: bool | None = None


class EvidenceLinkRequest(BaseModel):
    document_id: int


# ─── Responses ───────────────────────────────────────────────────────────────


class AssessmentListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    public_token: str
    org_id: int
    version_id: int
    title: str | None
    pruefjahr: int
    status: str
    created_by_user_id: int | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class AnswerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    assessment_id: int
    item_id: int
    status: str
    note: str | None
    negative_folgen: bool | None = None
    answered_by_user_id: int | None
    answered_at: datetime | None
    created_at: datetime
    updated_at: datetime


class QbScoreDetail(BaseModel):
    score: float | None
    ampel: str
    items_total: int
    items_answered: int
    items_excluded: int
    # QPR-Feinschliff (Welle 2): typ-bewusste Bewertung
    bewertungstyp: str = "ABCD"          # ABCD | binaer | freitext
    counts: dict[str, int] = {}          # Verteilung der Status
    worst: str | None = None             # schlechtester Status (handlungsleitend)
    vollstaendig: bool = False           # keine offenen Aspekte
    alle_ja: bool | None = None          # nur binär


class AssessmentDetailResponse(BaseModel):
    """Assessment + QB-Scores/Ampeln + Antworten."""

    id: int
    public_token: str
    org_id: int
    version_id: int
    title: str | None
    pruefjahr: int
    status: str
    created_by_user_id: int | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    # Scores
    overall_score: float | None
    overall_ampel: str
    # Erklärung warum overall_ampel diesen Wert hat (#71)
    overall_ampel_reason: str = ""
    total_items: int
    total_answered: int
    total_excluded: int
    qb_scores: dict[str, QbScoreDetail]

    # P2 (additiv §5.1): objektive Bereitschaft aus der Regel-Engine. Optional,
    # damit Alt-Clients unverändert laufen (overall_score/qb_scores bleiben befüllt).
    readiness: dict | None = None

    # Antworten
    answers: list[AnswerResponse]


# ── P2 §5.2: Maßnahmenplan (Nachfolger /gaps) ─────────────────────────────────


class PlanTodoResponse(BaseModel):
    item_code: str
    qb_key: str
    titel: str
    warum: str
    aktion: dict | None = None   # {"typ": "...", "target": "..."}
    prioritaet: int
    severe: bool = False


class PlanStaerkeResponse(BaseModel):
    item_code: str
    qb_key: str
    titel: str
    beleg: dict | None = None    # {"kind": "dokument"} wenn belegt


class ActionPlanResponse(BaseModel):
    assessment_id: int
    staerken: list[PlanStaerkeResponse]
    todos_by_qb: dict[str, list[PlanTodoResponse]]
    total_todos: int


class GapItem(BaseModel):
    item_id: int
    item_code: str
    text: str
    evidence_hint: str | None
    status: str
    note: str | None
    aspect_code: str
    aspect_title: str
    answer_id: int | None
    bewertungstyp: str = "ABCD"
    negative_folgen: bool | None = None


class GapsResponse(BaseModel):
    assessment_id: int
    gaps_by_qb: dict[str, list[GapItem]]
    total_gaps: int
    # F2: unbeantwortete Punkte auftragsabhängiger Leistungen — keine Lücke,
    # aber sichtbar gemacht (UI-Hinweis statt stilles Verschwinden).
    auftragsabhaengig_offen: int = 0


class EvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    answer_id: int
    document_id: int | None


# ── Jahres-Verlauf (#Versionierung) ───────────────────────────────────────────


class VerlaufJahr(BaseModel):
    """Ein Jahres-Stand: der zuletzt abgeschlossene Check des Prüfjahrs."""

    pruefjahr: int
    assessment_id: int
    public_token: str
    title: str | None
    completed_at: datetime | None
    overall_score: float | None
    overall_ampel: str
    qb_ampeln: dict[str, str]
    # Veränderung zum vorhergehenden Jahres-Stand (None beim ersten Jahr):
    score_delta: float | None = None
    qb_changes: dict[str, str] = {}   # qb_key → besser | schlechter | gleich


class VerlaufResponse(BaseModel):
    jahre: list[VerlaufJahr]
    anzahl_jahre: int
