"""Pydantic-Schemas fuer Document-Template-Drafts (Issue #263)."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


# Hartes Backend-Limit fuer den HTML-Body. Die Body-Size-Middleware (5 MB)
# blockt zwar ohnehin grosse Requests, aber Pydantic-max_length liefert die
# bessere Fehlermeldung (422 statt 413) und schuetzt Streaming-Requests.
_MAX_CONTENT_BYTES = 5 * 1024 * 1024  # 5 MB


class DocumentTemplateDraftRead(BaseModel):
    template_key: str
    content_html: str
    updated_at: datetime
    updated_by: int | None = None

    model_config = {"from_attributes": True}


class DocumentTemplateDraftWrite(BaseModel):
    """Body fuer PUT /api/cockpit/document-drafts/{template_key}."""

    content_html: str = Field(
        default="",
        max_length=_MAX_CONTENT_BYTES,
        description="Tiptap-HTML — max. 5 MB.",
    )
