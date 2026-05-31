"""Voice-Memo-Endpoints (Issue #274) — Whisper-Transkription + Anhang an Pflicht.

Endpoints
---------
* ``POST /api/voice-memo/transcribe`` — multipart Audio-Upload (audio/webm
  oder audio/ogg, max 5 MB) → Transkript-Text. Rate-Limit 20/h pro Org.
* ``POST /api/voice-memo/attach``     — body {pflicht_id, transcript_text,
  audio_url_optional}; persistiert die Notiz UND haengt sie an
  ``org_pflicht_status.notiz`` an (Bullet-Punkt mit Datum).
* ``GET  /api/voice-memo/list``        — Liste pro Pflicht (eigene Org).

Tenant-Isolation
----------------
``ctx.org_id`` ist die EINZIGE Quelle der org_id — niemals aus Body, Path
oder Query. ``transcribe`` ist rate-limitiert PRO ORG (zaehlt die in den
letzten 60 Minuten erfolgreich erzeugten Memos derselben Org).

Rollen
------
Schreibende Operationen (`transcribe`, `attach`) erfordern Rolle
``inhaber`` oder ``qmb``. Lesen ist fuer alle eingeloggten Org-Mitglieder
erlaubt.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import (
    APIRouter, Body, Depends, File, Form, HTTPException, UploadFile, status,
)
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.core.settings import settings
from app.db.session import get_db
from app.models.org_pflicht_status import OrgPflichtStatus
from app.models.voice_memo import VoiceMemo
from app.repositories import voice_memo_repository as repo
from app.services import voice_memo_service as svc


router = APIRouter(prefix="/api/voice-memo", tags=["voice-memo"])


# ── Schemas ──────────────────────────────────────────────────────────────────


class TranscribeResponse(BaseModel):
    transcript: str
    engine: str  # whisper | anthropic-fallback


class AttachRequest(BaseModel):
    pflicht_id: str = Field(..., min_length=1, max_length=120)
    transcript_text: str = Field(..., min_length=1, max_length=20_000)
    audio_url_optional: Optional[str] = Field(default=None, max_length=512)


class VoiceMemoRead(BaseModel):
    id: int
    pflicht_id: str
    transcript: str
    audio_path: str | None
    created_by: int | None
    created_at: datetime


def _to_read(row: VoiceMemo) -> VoiceMemoRead:
    return VoiceMemoRead(
        id=row.id,
        pflicht_id=row.pflicht_id,
        transcript=row.transcript,
        audio_path=row.audio_path,
        created_by=row.created_by,
        created_at=row.created_at,
    )


# ── Endpoints ────────────────────────────────────────────────────────────────


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(
    audio: UploadFile = File(...),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Transkribiert eine hochgeladene Audio-Datei.

    Validierung:
      * MIME muss ``audio/webm`` oder ``audio/ogg`` sein (Allowlist).
      * Maximalgroesse 5 MB (settings.voice_memo_max_bytes).
      * Rate-Limit ``voice_memo_rate_per_hour`` (Default 20) pro Org und
        Stunde — gezaehlt anhand erfolgreich gespeicherter VoiceMemos.
    """
    if not svc.is_enabled():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Voice-Memo-Transkription ist serverseitig nicht konfiguriert. "
                "Bitte OPENAI_API_KEY oder ANTHROPIC_API_KEY setzen."
            ),
        )

    mime = svc.normalize_mime(audio.content_type)
    if mime is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                "Nur audio/webm oder audio/ogg werden unterstuetzt — "
                f"erhalten: {audio.content_type!r}"
            ),
        )

    # Rate-Limit pro Org (vor dem teuren Read+Upstream-Call pruefen)
    used = repo.count_in_last_hour(db, org_id=ctx.org_id)
    if used >= settings.voice_memo_rate_per_hour:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Maximale Transkriptionen pro Stunde "
                f"({settings.voice_memo_rate_per_hour}) erreicht. "
                "Bitte spaeter erneut versuchen."
            ),
        )

    # Body einlesen, dabei harte Groessengrenze erzwingen — UploadFile.read()
    # liest in den Speicher, deshalb chunked mit Abbruch.
    max_bytes = settings.voice_memo_max_bytes
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await audio.read(64 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=(
                    f"Audio zu gross — max {max_bytes // (1024 * 1024)} MB."
                ),
            )
        chunks.append(chunk)
    audio_bytes = b"".join(chunks)
    if not audio_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Leerer Audio-Upload.",
        )

    try:
        result = svc.transcribe(audio_bytes, mime)
    except svc.VoiceMemoUnavailable as exc:
        # is_enabled() wurde oben geprueft — hier ist es ein Race oder
        # nachgelagerter Config-Drift. 503 ist die korrekte Antwort.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc),
        ) from exc
    except svc.VoiceMemoTranscriptionError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Transkription fehlgeschlagen: {exc}",
        ) from exc

    return TranscribeResponse(transcript=result.text, engine=result.engine)


@router.post("/attach", response_model=VoiceMemoRead, status_code=status.HTTP_201_CREATED)
def attach(
    payload: AttachRequest = Body(...),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Persistiert eine Sprachnotiz und haengt sie an ``org_pflicht_status.notiz``.

    Wenn fuer (org, pflicht_id) noch kein Status-Eintrag existiert, wird
    er angelegt (default-Status ``klaerung-noetig``). Das Anhaengen an die
    bestehende Notiz erfolgt als datierter Bullet-Punkt — die Reihenfolge
    bleibt chronologisch.
    """
    pflicht_id = payload.pflicht_id.strip()
    transcript_text = payload.transcript_text.strip()
    if not pflicht_id or not transcript_text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="pflicht_id und transcript_text duerfen nicht leer sein.",
        )

    # 1) Memo speichern
    memo = repo.create(
        db,
        org_id=ctx.org_id,
        pflicht_id=pflicht_id,
        transcript=transcript_text,
        audio_path=payload.audio_url_optional,
        created_by=ctx.user.id,
    )

    # 2) An org_pflicht_status.notiz anhaengen (oder Status anlegen).
    status_row = db.query(OrgPflichtStatus).filter(
        OrgPflichtStatus.org_id == ctx.org_id,
        OrgPflichtStatus.pflicht_id == pflicht_id,
    ).one_or_none()
    bullet = (
        f"- [Sprachnotiz {memo.created_at.strftime('%Y-%m-%d %H:%M')}] "
        f"{transcript_text}"
    )
    if status_row is None:
        status_row = OrgPflichtStatus(
            org_id=ctx.org_id,
            pflicht_id=pflicht_id,
            status="klaerung-noetig",
            status_quelle="manuell",
            notiz=bullet,
        )
        db.add(status_row)
    else:
        existing = (status_row.notiz or "").rstrip()
        status_row.notiz = f"{existing}\n{bullet}" if existing else bullet
    db.commit()

    return _to_read(memo)


@router.get("/list", response_model=list[VoiceMemoRead])
def list_memos(
    pflicht_id: str,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Listet alle Sprachnotizen einer Pflicht der EIGENEN Org."""
    pflicht_id = pflicht_id.strip()
    if not pflicht_id:
        raise HTTPException(status_code=422, detail="pflicht_id fehlt")
    rows = repo.list_for_pflicht(db, org_id=ctx.org_id, pflicht_id=pflicht_id)
    return [_to_read(r) for r in rows]
