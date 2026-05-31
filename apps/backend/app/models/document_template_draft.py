"""DocumentTemplateDraft — editierbarer Vorlagen-Entwurf pro Org (Issue #263).

Tiptap-HTML pro (org_id, template_key). Auto-Save vom Frontend befuellt das
content_html-Feld. Spaetere Issues rendern aus den Drafts echte Dokumente
in die Documents-Pipeline.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DocumentTemplateDraft(Base):
    """Editierbarer Vorlagen-Entwurf (genau einer pro org_id+template_key)."""

    __tablename__ = "document_template_drafts"
    __table_args__ = (
        UniqueConstraint(
            "org_id", "template_key", name="uq_document_template_drafts_org_key"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Logischer Vorlagen-Schluessel (z.B. "hygieneplan", "qm-handbuch").
    # Kein FK — die Liste der gueltigen Keys lebt im Generator-Katalog/Code.
    template_key: Mapped[str] = mapped_column(String(120), nullable=False, index=True)

    # Tiptap-HTML-Inhalt (kann auch leer sein direkt nach dem Anlegen).
    content_html: Mapped[str] = mapped_column(Text, nullable=False, default="")

    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    updated_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
