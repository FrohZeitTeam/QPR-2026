"""DocumentTemplateVersion — Versionierungs-Snapshot pro Draft (Issue #266).

Jeder bewusste Save eines DocumentTemplateDraft wird hier abgelegt:
  - version_nr ist pro draft_id streng aufsteigend
  - content_html ist der vollstaendige HTML-Snapshot (kein Diff)
  - Bloat-Schutz lebt im Service-Layer (siehe template_version_service)

Tenant-Isolation: ueber den parent Draft (org_id) — Repository-Queries
MUESSEN ueber den draft mit org_id joinen, niemals direkt mit draft_id
ohne Org-Check arbeiten.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DocumentTemplateVersion(Base):
    __tablename__ = "document_template_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    draft_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("document_template_drafts.id", ondelete="CASCADE"),
        nullable=False,
    )

    version_nr: Mapped[int] = mapped_column(Integer, nullable=False)

    content_html: Mapped[str] = mapped_column(Text, nullable=False)

    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        UniqueConstraint("draft_id", "version_nr", name="uq_dtv_draft_version"),
        # version_nr DESC fuer schnellen "letzte N"-Lookup.
        Index("ix_dtv_draft_version", "draft_id", "version_nr"),
    )
