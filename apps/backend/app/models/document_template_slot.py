"""DocumentTemplateSlot — eigener Absatz pro Slot pro Draft (Issue #267).

Standard-Templates definieren Slot-Marker (z.B. ``<!-- slot:einleitung -->``).
Trager fuellen jeden Slot mit eigenem HTML — genau ein Eintrag pro
(draft_id, slot_key). Tenant-Isolation erfolgt transitiv ueber den Draft
(document_template_drafts.org_id).
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DocumentTemplateSlot(Base):
    """Eigener Absatz pro (draft, slot_key)."""

    __tablename__ = "document_template_slots"
    __table_args__ = (
        UniqueConstraint("draft_id", "slot_key", name="uq_dts_draft_slot"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    draft_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("document_template_drafts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Slot-Schluessel — Whitelist ^[a-z0-9-]{1,40}$ wird im Service erzwungen.
    slot_key: Mapped[str] = mapped_column(String(40), nullable=False)

    # Tiptap-HTML-Inhalt des Slots (kann leer sein direkt nach dem Anlegen).
    content_html: Mapped[str] = mapped_column(Text, nullable=False, default="")

    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False,
    )
    updated_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )
