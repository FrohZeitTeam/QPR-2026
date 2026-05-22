from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

# Erlaubte Werte — müssen mit den DB-CheckConstraints in models/document.py
# übereinstimmen. Als Tuple exportiert, damit auch der Upload-Endpoint sie nutzt.
DOC_TYPES = (
    "qm_handbuch",
    "hygieneplan",
    "dienstplan",
    "fortbildungsnachweis",
    "pflegevertrag",
    "pflegekonzept",
    "beschwerdemanagement",
    "risikomanagement",
    "sonstiges",
)
QB_KEYS = ("QB1", "QB2", "QB3", "QB4", "QB5")

DocTypeLiteral = Literal[
    "qm_handbuch",
    "hygieneplan",
    "dienstplan",
    "fortbildungsnachweis",
    "pflegevertrag",
    "pflegekonzept",
    "beschwerdemanagement",
    "risikomanagement",
    "sonstiges",
]
QbKeyLiteral = Literal["QB1", "QB2", "QB3", "QB4", "QB5"]


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    qb_key: str | None
    doc_type: str
    title: str
    original_filename: str
    content_type: str
    size_bytes: int
    sha256: str
    valid_from: date | None
    valid_until: date | None
    uploaded_by_user_id: int | None
    created_at: datetime
    updated_at: datetime
    # generator_template_id wird aus dem ORM-Objekt gelesen und dient zur Berechnung
    # von is_generated. In der JSON-Ausgabe erscheint nur is_generated.
    generator_template_id: str | None = None
    is_generated: bool = False
    slot_key: str | None = None
    # Lebenszyklus / Dokumentenlenkung (Phase 2)
    version: int = 1
    status: str = "entwurf"
    review_date: date | None = None
    released_at: datetime | None = None
    reviewed_at: datetime | None = None
    document_group_id: int | None = None
    bound_template_id: str | None = None
    change_note: str | None = None
    is_released: bool = False

    @model_validator(mode="after")
    def _compute_is_generated(self) -> "DocumentResponse":
        self.is_generated = self.generator_template_id is not None
        self.is_released = self.status == "freigegeben"
        return self

    def model_post_init(self, __context) -> None:
        pass


class DocumentUpdateRequest(BaseModel):
    qb_key: QbKeyLiteral | None = None
    doc_type: DocTypeLiteral | None = None
    title: str | None = None
    valid_from: date | None = None
    valid_until: date | None = None
    slot_key: str | None = None
    bound_template_id: str | None = None
    responsible_user_id: int | None = None
    review_date: date | None = None


# ── Lebenszyklus-Workflow (Phase 2) ──────────────────────────────────────────

class DocumentReleaseRequest(BaseModel):
    valid_from: date | None = None
    valid_until: date | None = None
    review_date: date | None = None
    change_note: str | None = None


class DocumentRejectRequest(BaseModel):
    reason: str


class DocumentNewVersionRequest(BaseModel):
    change_note: str | None = None


class MappeRequest(BaseModel):
    qb_filter: list[str] | None = None
