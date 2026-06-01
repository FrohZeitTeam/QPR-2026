"""Pydantic-Schemas fuer den R&D-Research-Admin-Bereich (/api/admin/research)."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.research_question import (
    RESEARCH_KATEGORIEN,
    RESEARCH_PRIORITAETEN,
    RESEARCH_STATUSES,
)


class ResearchUploadRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question_id: str
    filename: str
    size_bytes: int
    content_type: str
    uploaded_by_user_id: int | None
    uploaded_at: datetime
    notiz: str | None


class ResearchQuestionListItem(BaseModel):
    """List-View — kompakt, nur Counts statt Upload-Liste."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    titel: str
    kategorie: str
    prioritaet: str
    status: str
    upload_count: int
    created_at: datetime
    updated_at: datetime


class ResearchQuestionDetail(BaseModel):
    """Detail-View — inkl. komplette Frage und Uploads."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    titel: str
    kategorie: str
    frage: str
    erwartete_quellen: str | None
    akzeptanzkriterien: str | None
    atlas_pflicht_ids: list[str]
    prioritaet: str
    status: str
    created_at: datetime
    updated_at: datetime
    uploads: list[ResearchUploadRead]


class ResearchStatusUpdate(BaseModel):
    """Status-Update — beschraenkt auf erlaubte Werte."""
    status: str = Field(..., description="offen | in-research | abgeschlossen")

    def validate_status(self) -> str:
        if self.status not in RESEARCH_STATUSES:
            raise ValueError(
                f"Ungueltiger Status — erlaubt: {', '.join(RESEARCH_STATUSES)}"
            )
        return self.status


class ResearchUploadResponse(BaseModel):
    """Antwort auf POST /upload — schlank, Frontend lae lae das Detail neu."""
    upload_id: int
    question_id: str
    filename: str
    size_bytes: int


# Re-export fuer Tests/Doku
__all__ = [
    "ResearchUploadRead",
    "ResearchQuestionListItem",
    "ResearchQuestionDetail",
    "ResearchStatusUpdate",
    "ResearchUploadResponse",
    "RESEARCH_KATEGORIEN",
    "RESEARCH_PRIORITAETEN",
    "RESEARCH_STATUSES",
]
