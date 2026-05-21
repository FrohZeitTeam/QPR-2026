from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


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
    qb_key: str | None = None
    doc_type: str | None = None
    title: str | None = None
    valid_from: date | None = None
    valid_until: date | None = None


class MappeRequest(BaseModel):
    qb_filter: list[str] | None = None
