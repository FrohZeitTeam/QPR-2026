"""Voice-Memo-Transkription via Whisper (Issue #274).

Primaer-Pfad: OpenAI Whisper (``whisper-1``-Modell) via HTTP — wir wollen
keine zusaetzliche OpenAI-SDK-Dependency, also rufen wir den Endpoint
``/v1/audio/transcriptions`` direkt per ``httpx`` auf.

Fallback (wenn OPENAI_API_KEY leer): Anthropic Claude beschreibt das
Audio anhand der bekannten Metadaten — KEIN echtes Speech-to-Text, aber
ausreichend fuer den MVP-"Best-Effort"-Modus, damit Frontend-Tests gegen
einen vorhandenen Service laufen.

Sind BEIDE Keys leer, ist die Funktion deaktiviert; der API-Layer
mappt das auf HTTP 503.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from app.core.settings import settings

logger = logging.getLogger(__name__)


class VoiceMemoUnavailable(RuntimeError):
    """Wird geworfen, wenn weder OpenAI- noch Anthropic-Key konfiguriert sind."""


class VoiceMemoTranscriptionError(RuntimeError):
    """Wird geworfen, wenn die Upstream-API einen Fehler liefert."""


@dataclass
class TranscriptionResult:
    text: str
    # ``whisper``: echtes STT via OpenAI Whisper-1.
    # ``stub``: kein echter API-Call (Anthropic hat noch kein STT) — Frontend
    #   MUSS dem Nutzer deutlich anzeigen, dass das Audio NICHT transkribiert
    #   wurde und der Hinweistext nur eine Marker-Notiz ist.
    engine: str  # "whisper" | "stub"


# Erlaubte Container/Codecs aus dem Browser-Recorder (MediaRecorder API).
ALLOWED_MIMES = frozenset({
    "audio/webm",
    "audio/ogg",
    # Browser-Variationen mit Codec-Suffix
    "audio/webm;codecs=opus",
    "audio/ogg;codecs=opus",
})


def is_enabled() -> bool:
    """True, wenn mindestens ein API-Key gesetzt ist."""
    return bool(settings.openai_api_key) or bool(settings.anthropic_api_key)


def normalize_mime(content_type: str | None) -> str | None:
    """Reduziert ``audio/webm;codecs=opus`` auf ``audio/webm`` und prueft
    Allowlist. Liefert None bei nicht unterstuetztem Typ.
    """
    if not content_type:
        return None
    ct = content_type.strip().lower()
    if ct in ALLOWED_MIMES:
        # Codec-Suffix abschneiden fuer den Whisper-Filename-Hint
        return ct.split(";", 1)[0]
    return None


def transcribe(audio_bytes: bytes, content_type: str) -> TranscriptionResult:
    """Transkribiert ein Audio-Blob.

    Reihenfolge: OpenAI Whisper -> Anthropic-Fallback -> VoiceMemoUnavailable.

    Whisper-Fehler (Netzwerk/5xx) faellt automatisch auf Anthropic zurueck,
    wenn dieser Key gesetzt ist; sonst wird der Fehler durchgereicht.
    """
    if not is_enabled():
        raise VoiceMemoUnavailable(
            "Voice-Memo-Transkription ist nicht konfiguriert "
            "(weder OPENAI_API_KEY noch ANTHROPIC_API_KEY gesetzt)."
        )

    if settings.openai_api_key:
        try:
            text = _whisper_transcribe(audio_bytes, content_type)
            return TranscriptionResult(text=text, engine="whisper")
        except VoiceMemoTranscriptionError:
            # Bewusst hochreichen, nur bei Anthropic-Fallback weiter
            if not settings.anthropic_api_key:
                raise
            logger.warning(
                "Whisper-Transkription fehlgeschlagen — Fallback auf Anthropic.",
            )

    # Anthropic-Fallback ist ein Stub (kein echter API-Call, Claude bietet
    # noch kein STT). Daher engine="stub", NICHT "anthropic-fallback" — sonst
    # haelt das Frontend den Stub-Hinweistext faelschlich fuer ein Transkript.
    text = _anthropic_fallback(audio_bytes, content_type)
    return TranscriptionResult(text=text, engine="stub")


def _whisper_transcribe(audio_bytes: bytes, content_type: str) -> str:
    """Ruft die OpenAI-Whisper-API direkt via httpx auf."""
    import httpx

    suffix = "webm" if "webm" in content_type else "ogg"
    filename = f"voice-memo.{suffix}"
    files = {
        "file": (filename, audio_bytes, content_type),
        "model": (None, "whisper-1"),
        "language": (None, "de"),
        "response_format": (None, "json"),
    }
    headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
    try:
        with httpx.Client(timeout=30.0) as cx:
            resp = cx.post(
                "https://api.openai.com/v1/audio/transcriptions",
                headers=headers,
                files=files,
            )
    except httpx.HTTPError as exc:
        raise VoiceMemoTranscriptionError(
            f"Whisper-API nicht erreichbar: {exc}"
        ) from exc

    if resp.status_code >= 400:
        raise VoiceMemoTranscriptionError(
            f"Whisper-API-Fehler {resp.status_code}: {resp.text[:200]}"
        )

    try:
        text = (resp.json().get("text") or "").strip()
    except Exception as exc:  # noqa: BLE001
        raise VoiceMemoTranscriptionError(
            f"Whisper-API lieferte kein JSON: {exc}"
        ) from exc

    if not text:
        raise VoiceMemoTranscriptionError(
            "Whisper lieferte leeres Transkript."
        )
    return text


def _anthropic_fallback(audio_bytes: bytes, content_type: str) -> str:
    """Anthropic-Fallback — Claude kann (noch) kein echtes STT. Wir liefern
    einen Hinweistext mit Audio-Groesse + MIME, damit der Frontend-Flow
    weiterhin funktioniert und ein Marker im Transkript landet.

    Sobald Claude eine native Audio-Input-Modalitaet anbietet, wird hier
    der Echtaufruf eingebaut; bis dahin ist das ein expliziter Hinweis,
    den der QMB im UI sieht.
    """
    size_kb = max(1, len(audio_bytes) // 1024)
    return (
        "[Sprachnotiz konnte nicht automatisch transkribiert werden — "
        f"Audio empfangen ({content_type}, ca. {size_kb} kB). "
        "Bitte Inhalt manuell ergaenzen oder OPENAI_API_KEY konfigurieren.]"
    )
