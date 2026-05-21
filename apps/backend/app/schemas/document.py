from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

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


class DocumentUpdateRequest(BaseModel):
    qb_key: QbKeyLiteral | None = None
    doc_type: DocTypeLiteral | None = None
    title: str | None = None
    valid_from: date | None = None
    valid_until: date | None = None


class MappeRequest(BaseModel):
    qb_filter: list[str] | None = None
