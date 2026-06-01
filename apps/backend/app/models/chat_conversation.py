"""ChatConversation + ChatMessage — Conversational Q&A (Issue #255).

Hintergrund
-----------
Cockpit-User koennen den Atlas konversational befragen: „Was muss ich fuer
Brandschutz tun?". Anthropic Claude bekommt Tool-Use-Zugriff auf vier
Atlas-Funktionen (Pflichten-Liste, Detail, Org-Profil, Org-Status) und
gibt fakten-gegruendete Antworten — keine Halluzinationen.

Modell
------
* ``ChatConversation`` — eine Session pro „Thema". ``titel`` aus der ersten
  User-Frage abgeleitet (UI listet die Conversations links als Verlauf).
* ``ChatMessage`` — Append-only-Log; ``role`` in {user, assistant}.
  ``tool_calls`` (JSON-Liste) protokolliert die Tool-Use-Schritte des
  Modells fuer die Transparenz-Anzeige.

Tenant-Isolation
----------------
Beide Tabellen tragen ``org_id`` als FK. Die API liest die Org NUR aus
``ctx.org_id`` (Cookie-Session); Repos filtern IMMER zusaetzlich gegen
``org_id``. ``user_id`` ist nullable mit ON DELETE SET NULL — ein
geloeschter User soll seine Conversations nicht mit ins Grab nehmen,
falls die Org noch besteht (Audit/QM-Beweis).
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON, DateTime, ForeignKey, Integer, String, Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ChatConversation(Base):
    """Eine Q&A-Session zwischen User und KI-Assistent."""

    __tablename__ = "chat_conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Aus erster User-Message abgeleiteter Kurz-Titel (max 200 Zeichen).
    titel: Mapped[str] = mapped_column(String(200), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False, index=True,
    )

    messages: Mapped[list["ChatMessage"]] = relationship(
        "ChatMessage",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="ChatMessage.id",
    )


class ChatMessage(Base):
    """Eine Nachricht in einer Conversation (User oder Assistant)."""

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    conversation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("chat_conversations.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    # Denormalisierte org_id — vereinfacht Tenant-Filter und macht versehentliche
    # Cross-Tenant-Selects im SQL sofort sichtbar.
    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    # 'user' oder 'assistant'. Tool-Use-Zwischenschritte werden NICHT als
    # eigene Messages persistiert — sie landen kompakt im ``tool_calls``-
    # JSON der finalen Assistant-Message.
    role: Mapped[str] = mapped_column(String(16), nullable=False)

    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Liste von {tool, input, summary} fuer die Transparenz-Anzeige.
    # Beispiel: [{"tool": "get_pflicht_detail", "input": {"pflicht_id": "P-051"}, "summary": "..."}].
    tool_calls: Mapped[list[dict[str, Any]] | None] = mapped_column(
        JSON, nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )

    conversation: Mapped[ChatConversation] = relationship(
        "ChatConversation", back_populates="messages",
    )
