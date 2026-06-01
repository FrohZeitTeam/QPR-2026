"""Repository fuer ChatConversation + ChatMessage (Issue #255).

Alle Reads UND Writes filtern hart gegen ``org_id`` — die API liefert die
Org IMMER aus ``ctx.org_id`` (Cookie-Session), nie aus Path/Query/Body.
Eine fremde conversation_id liefert ``None`` (→ 404 in der API), womit
die Existenz fremder Conversations nicht geleakt wird.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chat_conversation import ChatConversation, ChatMessage


def list_conversations(
    db: Session, org_id: int, limit: int = 50,
) -> Sequence[ChatConversation]:
    """Liefert Conversations der Org, neueste zuerst (sortiert nach updated_at)."""
    stmt = (
        select(ChatConversation)
        .where(ChatConversation.org_id == org_id)
        .order_by(ChatConversation.updated_at.desc())
        .limit(limit)
    )
    return db.execute(stmt).scalars().all()


def get_conversation(
    db: Session, conversation_id: int, org_id: int,
) -> ChatConversation | None:
    """Holt eine Conversation — strikt org-scoped. Fremde Org → None."""
    stmt = select(ChatConversation).where(
        ChatConversation.id == conversation_id,
        ChatConversation.org_id == org_id,
    )
    return db.execute(stmt).scalar_one_or_none()


def create_conversation(
    db: Session, org_id: int, user_id: int | None, titel: str,
) -> ChatConversation:
    """Legt eine neue Conversation an. ``titel`` wird auf 200 Zeichen gekappt."""
    conv = ChatConversation(
        org_id=org_id,
        user_id=user_id,
        titel=titel[:200] or "Neue Frage",
    )
    db.add(conv)
    db.flush()  # ID verfuegbar machen, ohne den Aufrufer zum Commit zu zwingen
    return conv


def list_messages(
    db: Session, conversation_id: int, org_id: int,
) -> Sequence[ChatMessage]:
    """Holt die Message-Historie einer Conversation, chronologisch.

    org_id-Filter ist zwar redundant zur Conversation (die ist bereits
    org-scoped geholt), bleibt aber als zweite Sicherheits-Naht.
    """
    stmt = (
        select(ChatMessage)
        .where(
            ChatMessage.conversation_id == conversation_id,
            ChatMessage.org_id == org_id,
        )
        .order_by(ChatMessage.id.asc())
    )
    return db.execute(stmt).scalars().all()


def add_message(
    db: Session,
    *,
    conversation: ChatConversation,
    role: str,
    content: str,
    tool_calls: list[dict[str, Any]] | None = None,
) -> ChatMessage:
    """Haengt eine Message an die Conversation an und bumpt updated_at."""
    if role not in ("user", "assistant"):
        raise ValueError(f"role muss 'user' oder 'assistant' sein, war: {role!r}")
    msg = ChatMessage(
        conversation_id=conversation.id,
        org_id=conversation.org_id,
        role=role,
        content=content,
        tool_calls=tool_calls,
    )
    db.add(msg)
    conversation.updated_at = datetime.utcnow()
    db.flush()
    return msg


def count_user_messages_since(
    db: Session, org_id: int, since: datetime,
) -> int:
    """Zaehlt User-Messages (role='user') der Org seit ``since`` — fuer Rate-Limit."""
    from sqlalchemy import func

    stmt = (
        select(func.count())
        .select_from(ChatMessage)
        .where(
            ChatMessage.org_id == org_id,
            ChatMessage.role == "user",
            ChatMessage.created_at >= since,
        )
    )
    return db.execute(stmt).scalar_one()
