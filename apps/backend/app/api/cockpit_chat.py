"""Conversational-Q&A-API — POST /api/chat/message + Verlauf (Issue #255).

Endpoints
---------
POST /api/chat/message            — User-Frage → KI-Antwort (Tool-Use auf Atlas)
GET  /api/chat/conversations      — Liste der Conversations der Org
GET  /api/chat/conversations/{id} — Messages einer Conversation

Tenant-Isolation strict via ``ctx.org_id`` (Cookie-Session) — niemals aus
Body/Path/Query. Mutierende Endpoints (POST) gehen nur fuer ``inhaber|qmb``.

Anthropic-Konfig: ``ANTHROPIC_API_KEY`` muss als Env-Var gesetzt sein.
Fehlt der Key → 503 mit klarer Fehlermeldung (kein Stub-Fallback, weil
ein erfundener KI-Chat ueber Compliance-Pflichten waertlos waere).
"""
from __future__ import annotations

import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, require_role
from app.db.session import get_db
from app.repositories import chat_repository
from app.services import cockpit_chat
from app.services.html_sanitizer import sanitize_template_html

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["cockpit-chat"])

_CHAT_READ_ROLES = ("inhaber", "qmb")
_CHAT_WRITE_ROLES = ("inhaber", "qmb")

# Harte Grenze fuer User-Input — schuetzt Tokens + DB.
_MAX_MESSAGE_LEN = 4000


# ── Schemas ────────────────────────────────────────────────────────────────


class ChatMessageIn(BaseModel):
    message: str = Field(..., min_length=1, max_length=_MAX_MESSAGE_LEN)
    conversation_id: int | None = None


class ToolCallOut(BaseModel):
    tool: str
    input: dict
    summary: str


class ChatMessageOut(BaseModel):
    id: int
    role: str
    content: str
    tool_calls: list[ToolCallOut] = Field(default_factory=list)
    created_at: str


class ChatTurnResponse(BaseModel):
    response: str
    tool_calls: list[ToolCallOut]
    conversation_id: int


class ConversationListItem(BaseModel):
    id: int
    titel: str
    created_at: str
    updated_at: str


class ConversationDetail(BaseModel):
    id: int
    titel: str
    created_at: str
    updated_at: str
    messages: list[ChatMessageOut]


# ── Helpers ────────────────────────────────────────────────────────────────


def _get_atlas_repo(request: Request):
    """Holt app.state.atlas_repo oder wirft 503 (analog zu cockpit_atlas)."""
    repo = getattr(request.app.state, "atlas_repo", None)
    if repo is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Atlas wird noch geladen oder ist nicht konfiguriert",
        )
    return repo


def _sanitize_user_message(raw: str) -> str:
    """Filtert HTML aus dem User-Input.

    Wir speichern Plain-Text — nh3 strippt Tags komplett (kein <p>-Wrapper),
    weil der Chat-Renderer Plain-Text mit Zeilenumbruechen zeigt. Boeswillige
    ``<script>``-Versuche landen damit nie im DB-Eintrag.
    """
    # nh3 mit leerer Tag-Liste → strippt alles, behaelt nur Text-Knoten.
    # Wir nutzen den vorhandenen Sanitizer (toleranter Allowlist-Ansatz)
    # und ziehen dann die Tags ab — robuster als RegEx und ohne neue Dep.
    cleaned = sanitize_template_html(raw or "")
    # nh3 ersetzt z.B. <script>foo</script> komplett — der Rest bleibt mit
    # zulaessigen Tags. Wir wollen Plain-Text → nochmal ueber strip_tags-Aequivalent.
    import re
    text = re.sub(r"<[^>]+>", "", cleaned)
    return text.strip()


def _msg_to_dict(m) -> ChatMessageOut:
    return ChatMessageOut(
        id=m.id,
        role=m.role,
        content=m.content,
        tool_calls=[ToolCallOut(**tc) for tc in (m.tool_calls or [])],
        created_at=m.created_at.isoformat(),
    )


# ── Endpoints ──────────────────────────────────────────────────────────────


@router.post("/message", response_model=ChatTurnResponse)
def post_chat_message(
    payload: ChatMessageIn,
    request: Request,
    ctx: CurrentContext = Depends(require_role(*_CHAT_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> ChatTurnResponse:
    """Eine User-Frage → KI-Antwort mit Tool-Use auf den Atlas.

    Conversation-Handling:
        - ``conversation_id=None`` → neue Conversation, Titel aus erster Message.
        - ``conversation_id=N`` → muss zur Org gehoeren, sonst 404.
    """
    atlas_repo = _get_atlas_repo(request)

    user_text = _sanitize_user_message(payload.message)
    if not user_text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Leere Nachricht nach Sanitisierung.",
        )

    # Rate-Limit: max 100 User-Messages/h pro Org.
    cockpit_chat.check_rate_limit(db, ctx.org_id)

    # Conversation laden oder anlegen
    if payload.conversation_id is None:
        conv = chat_repository.create_conversation(
            db,
            org_id=ctx.org_id,
            user_id=ctx.user.id,
            titel=cockpit_chat.derive_title(user_text),
        )
        history: list[dict] = []
    else:
        conv = chat_repository.get_conversation(
            db, payload.conversation_id, ctx.org_id,
        )
        if conv is None:
            # Existenz-verbergend (wie der uebrige Tenant-Schutz)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation nicht gefunden",
            )
        history = [
            {"role": m.role, "content": m.content}
            for m in chat_repository.list_messages(db, conv.id, ctx.org_id)
        ]

    # User-Message persistieren BEVOR der Tool-Loop laeuft — selbst wenn
    # Anthropic 5xx wirft, ist die User-Frage erhalten.
    chat_repository.add_message(
        db, conversation=conv, role="user", content=user_text,
    )
    db.commit()

    # Tool-Use-Loop
    assistant_text, tool_records = cockpit_chat.run_chat_turn(
        db=db,
        org_id=ctx.org_id,
        atlas_repo=atlas_repo,
        history=history,
        user_message=user_text,
    )

    # Assistant-Message persistieren
    chat_repository.add_message(
        db,
        conversation=conv,
        role="assistant",
        content=assistant_text,
        tool_calls=tool_records,
    )
    db.commit()
    db.refresh(conv)

    return ChatTurnResponse(
        response=assistant_text,
        tool_calls=[ToolCallOut(**tc) for tc in tool_records],
        conversation_id=conv.id,
    )


@router.post("/message/stream")
async def post_chat_message_stream(
    payload: ChatMessageIn,
    request: Request,
    ctx: CurrentContext = Depends(require_role(*_CHAT_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """SSE-Endpoint: streamt Tool-Use-Loop + Anthropic-Antwort in Echtzeit.

    Eventtypen (event:-Header pro Frame):
        conversation_started, tool_call_started, tool_call_finished,
        text_delta, done, error.

    Headers ``Cache-Control: no-cache`` + ``X-Accel-Buffering: no``
    deaktivieren nginx-Buffering — sonst landen alle Frames erst am
    Stream-Ende beim Client (kein echtes Streaming).
    """
    atlas_repo = _get_atlas_repo(request)

    org_id = ctx.org_id
    user_id = ctx.user.id

    async def _sse_iter():
        try:
            agen = cockpit_chat.stream_chat_turn(
                db=db,
                org_id=org_id,
                user_id=user_id,
                atlas_repo=atlas_repo,
                user_message=payload.message,
                conversation_id=payload.conversation_id,
            )
            async for event in agen:
                event_type = event.get("type", "message")
                # SSE-Format: event:<type>\ndata:<json>\n\n
                payload_json = json.dumps(event, ensure_ascii=False, default=str)
                yield f"event: {event_type}\ndata: {payload_json}\n\n"
        except Exception as exc:  # pragma: no cover — Last-Resort
            logger.exception("SSE-Stream-Outer-Error")
            err = json.dumps(
                {"type": "error", "detail": f"Interner Fehler: {exc!s}"},
                ensure_ascii=False,
            )
            yield f"event: error\ndata: {err}\n\n"

    return StreamingResponse(
        _sse_iter(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@router.get("/conversations", response_model=list[ConversationListItem])
def list_conversations(
    ctx: CurrentContext = Depends(require_role(*_CHAT_READ_ROLES)),
    db: Session = Depends(get_db),
) -> list[ConversationListItem]:
    """Liste der Conversations der Org, neueste zuerst."""
    rows = chat_repository.list_conversations(db, ctx.org_id)
    return [
        ConversationListItem(
            id=c.id,
            titel=c.titel,
            created_at=c.created_at.isoformat(),
            updated_at=c.updated_at.isoformat(),
        )
        for c in rows
    ]


@router.get(
    "/conversations/{conversation_id}", response_model=ConversationDetail,
)
def get_conversation(
    conversation_id: int,
    ctx: CurrentContext = Depends(require_role(*_CHAT_READ_ROLES)),
    db: Session = Depends(get_db),
) -> ConversationDetail:
    """Detail-Sicht: Messages einer Conversation. Fremde Org → 404."""
    conv = chat_repository.get_conversation(db, conversation_id, ctx.org_id)
    if conv is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation nicht gefunden",
        )
    msgs = chat_repository.list_messages(db, conv.id, ctx.org_id)
    return ConversationDetail(
        id=conv.id,
        titel=conv.titel,
        created_at=conv.created_at.isoformat(),
        updated_at=conv.updated_at.isoformat(),
        messages=[_msg_to_dict(m) for m in msgs],
    )
