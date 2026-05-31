"""Pydantic-Schemas fuer Document-Template-Versionen (Issue #266)."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

_MAX_CONTENT_BYTES = 5 * 1024 * 1024  # 5 MB, analog zu Drafts


class TemplateVersionListItem(BaseModel):
    """Listenform — nur Meta, kein content_html (sonst Listen-Bloat)."""

    model_config = ConfigDict(from_attributes=True)

    version_nr: int
    created_at: datetime
    created_by_email: str | None = None


class TemplateVersionDetail(BaseModel):
    """Vollform mit content_html — nur fuer /versions/{version_nr}."""

    model_config = ConfigDict(from_attributes=True)

    version_nr: int
    created_at: datetime
    content_html: str
    created_by_email: str | None = None


class TemplateVersionRestoreResponse(BaseModel):
    """Antwort auf POST /restore — die neue (additive) Top-Version."""

    restored_from_version_nr: int
    new_version_nr: int
    content_html: str
