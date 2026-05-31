"""VoiceMemo — Sprachnotiz mit Whisper-Transkript (Issue #274).

Pro Org/Pflicht eine Liste an Sprachnotizen. Das Transkript wird im Backend
ueber Whisper (OpenAI) bzw. den Anthropic-Vision-Fallback erzeugt; das
Audio-File ist optional (im MVP wird nur das Transkript persistiert).

Tenant-Isolation
----------------
``org_id`` stammt im API-Layer IMMER aus ``ctx.org_id`` (Cookie-Session) —
NIE aus Body, Path oder Query. ``pflicht_id`` ist ein freier Atlas-String;
es gibt KEINE DB-Validierung, weil der Atlas read-only und nicht in der
DB liegt — der API-Layer prueft Format-/Laengen-Grenzen.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class VoiceMemo(Base):
    """Sprachnotiz fuer eine Pflicht."""

    __tablename__ = "voice_memos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Atlas-Pflicht-ID (String — Atlas liegt nicht in der DB)
    pflicht_id: Mapped[str] = mapped_column(String(120), nullable=False, index=True)

    # Transkript-Text (Whisper-Output, bereinigt)
    transcript: Mapped[str] = mapped_column(Text, nullable=False, default="")

    # Pfad zum Audio-Blob auf der Storage-Volume; optional, MVP speichert nur Text
    audio_path: Mapped[str | None] = mapped_column(String(512), nullable=True)

    # Wer hat die Notiz angelegt? SET NULL bei Userloeschung, damit der
    # Audit-Trail erhalten bleibt.
    created_by: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )
