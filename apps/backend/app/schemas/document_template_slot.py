"""Pydantic-Schemas fuer Document-Template-Slots (Issue #267)."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


# Hartes Backend-Limit fuer den HTML-Body. Slots sind kleine Absaetze, nicht
# komplette Dokumente — 256 KB reicht und schuetzt vor DoS / DB-Bloat.
_MAX_SLOT_CONTENT_BYTES = 256 * 1024


class DocumentTemplateSlotRead(BaseModel):
    template_key: str
    slot_key: str
    content_html: str
    updated_at: datetime
    updated_by: int | None = None

    model_config = {"from_attributes": True}


class DocumentTemplateSlotWrite(BaseModel):
    """Body fuer PUT /api/cockpit/document-drafts/{template_key}/slots/{slot_key}."""

    content_html: str = Field(
        default="",
        max_length=_MAX_SLOT_CONTENT_BYTES,
        description="Tiptap-HTML — max. 256 KB pro Slot.",
    )
