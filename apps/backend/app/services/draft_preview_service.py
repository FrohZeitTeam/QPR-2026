"""Live-PDF-Vorschau für Dokumenten-Entwürfe (Tipp-Pause, Issue #268).

Stellt drei Dinge bereit:

* :func:`render_html_to_pdf` – rendert einen rohen HTML-String zu PDF-Bytes
  über WeasyPrint (gleiche Engine wie ``document_generator.render_pdf``,
  aber **ohne** Wasserzeichen und ohne Jinja2-Template, da der Body bereits
  vom Editor stammt).
* :func:`get_cached_pdf` / :func:`put_cached_pdf` – kurzlebiger in-memory
  Cache (TTL 60 s) gekeyed über ``(org_id, template_key, sha256(content_html))``.
* :func:`check_and_increment_rate_limit` – org-gebundener
  Stunden-Counter (max 30 Renders/Stunde/Org, reset am Stundenwechsel).

Welle-2-Review-Härtungen
------------------------
1. **Cache org-gescoped**: Vorher floss nur ``template_key + sha256(html)`` in
   den Key — Org A und Org B mit identischem HTML teilten den Cache-Eintrag.
   Kein Tenant-Datenleak (Daten sind Caller-supplied), aber Cache-Probing per
   Timing möglich + Verletzung der Tenant-Isolations-Disziplin. Jetzt geht
   ``org_id`` in den Key, der Cache ist pro Org getrennt.
2. **Rate-Limit persistent**: Vorher in-memory pro Prozess — bei N gunicorn-/
   uvicorn-Workern bekam jede Org N × 30 Renders/h. Jetzt: Redis-INCR mit
   ``EXPIRE 3600`` (gleicher Storage wie ``settings.limiter_storage_uri``).
   Fallback auf in-memory, wenn die Konfiguration ``memory://`` ist (Dev/Tests).
"""

from __future__ import annotations

import hashlib
import logging
import threading
import time
from dataclasses import dataclass
import re
from pathlib import Path

from fastapi import HTTPException, status

from app.core.settings import settings

_logger = logging.getLogger("app.cockpit.preview_pdf")

# Body-Limit: 5 MB roher HTML — alles darüber wird abgelehnt (Schutz vor
# Speicher-/CPU-Spikes; ein realer Dokument-Entwurf liegt weit darunter).
MAX_CONTENT_BYTES = 5 * 1024 * 1024

# Cache-TTL in Sekunden.
CACHE_TTL_SECONDS = 60

# Rate-Limit: max. N Renders pro Org pro Stunden-Bucket.
RATE_LIMIT_PER_HOUR = 30


# ─── Cache ────────────────────────────────────────────────────────────────────


@dataclass
class _CacheEntry:
    pdf_bytes: bytes
    inserted_at: float  # monotonic


_cache_lock = threading.Lock()
_cache: dict[str, _CacheEntry] = {}


def _now() -> float:
    return time.monotonic()


def _cache_key(org_id: int, template_key: str, content_html: str) -> str:
    """Stabiler Cache-Key: org_id + template_key + sha256(content_html).

    Welle-2-Review: org_id ist Pflicht-Bestandteil — verhindert Cross-Tenant-
    Sharing (selbst bei identischem HTML zwischen zwei Orgs wird zweimal
    gerendert) und ist konsistent zur Tenant-Isolations-Disziplin im Rest
    der Codebasis.
    """
    digest = hashlib.sha256(content_html.encode("utf-8")).hexdigest()
    return f"{org_id}:{template_key}:{digest}"


def get_cached_pdf(
    org_id: int, template_key: str, content_html: str
) -> bytes | None:
    """Liefert gecachte PDF-Bytes oder None bei Miss/abgelaufen."""
    key = _cache_key(org_id, template_key, content_html)
    with _cache_lock:
        entry = _cache.get(key)
        if entry is None:
            return None
        if _now() - entry.inserted_at > CACHE_TTL_SECONDS:
            # abgelaufen — opportunistisch entfernen
            _cache.pop(key, None)
            return None
        return entry.pdf_bytes


def put_cached_pdf(
    org_id: int, template_key: str, content_html: str, pdf_bytes: bytes
) -> None:
    """Speichert PDF-Bytes im in-memory Cache (TTL 60 s)."""
    key = _cache_key(org_id, template_key, content_html)
    with _cache_lock:
        _cache[key] = _CacheEntry(pdf_bytes=pdf_bytes, inserted_at=_now())
        # opportunistisches GC: bei jedem put auch abgelaufene Einträge entsorgen
        # (klein halten, Cache ist ohnehin flüchtig).
        if len(_cache) > 256:
            now = _now()
            stale = [
                k
                for k, v in _cache.items()
                if now - v.inserted_at > CACHE_TTL_SECONDS
            ]
            for k in stale:
                _cache.pop(k, None)


def clear_cache() -> None:
    """Test-Helper: leert den Cache vollständig."""
    with _cache_lock:
        _cache.clear()


# ─── Rate-Limit ───────────────────────────────────────────────────────────────


@dataclass
class _RateBucket:
    hour_epoch: int  # epoch_seconds // 3600
    count: int


_rate_lock = threading.Lock()
_rate_buckets: dict[int, _RateBucket] = {}

# Redis-Client wird lazy initialisiert (erst beim ersten Request). Bei
# ``memory://`` oder fehlendem Redis fallen wir auf in-memory zurueck.
_redis_client = None
_redis_init_lock = threading.Lock()


def _redis_url() -> str:
    """Liefert die konfigurierte Storage-URL.

    Identisch zur slowapi-Konfiguration in ``app.core.rate_limit`` —
    in Prod ``redis://redis:6379/0``, in Tests/Dev ``memory://``.
    """
    return settings.limiter_storage_uri or "memory://"


def _get_redis():
    """Lazy Redis-Client. Liefert None, wenn kein Redis konfiguriert/erreichbar."""
    global _redis_client
    if _redis_client is not None:
        return _redis_client
    url = _redis_url()
    if not url.startswith("redis://") and not url.startswith("rediss://"):
        return None
    with _redis_init_lock:
        if _redis_client is not None:
            return _redis_client
        try:
            import redis  # type: ignore
            _redis_client = redis.Redis.from_url(
                url, socket_timeout=0.5, socket_connect_timeout=0.5
            )
            # Ping einmalig — wenn das fehlschlaegt, lassen wir den Client
            # gesetzt, damit nicht jeder Request neu connectet; spaetere
            # Operationen werfen dann und fallen ueber except auf in-memory zurueck.
            _redis_client.ping()
        except Exception as exc:  # pragma: no cover — Boot-Path
            _logger.warning("preview rate-limit: redis unavailable, falling back to in-memory: %s", exc)
            _redis_client = None
    return _redis_client


def _current_hour_epoch() -> int:
    return int(time.time()) // 3600


def _raise_rate_limited() -> None:
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=(
            "Vorschau-Limit erreicht (30 Renders pro Stunde). "
            "Bitte später erneut versuchen."
        ),
    )


def check_and_increment_rate_limit(org_id: int) -> None:
    """Wirft 429, wenn die Org das Stunden-Limit überschritten hat.

    Welle-2-Review: nutzt Redis-INCR + EXPIRE 3600, sobald ``limiter_storage_uri``
    auf einen Redis-Endpoint zeigt — damit teilen sich ALLE uvicorn-/gunicorn-
    Worker denselben Counter. Fallback auf in-memory, wenn kein Redis verfuegbar
    (Dev/Tests laufen damit unveraendert).

    Reset erfolgt automatisch beim Stundenwechsel (neue Bucket-Key bzw. Ablauf
    der Redis-Key).
    """
    current = _current_hour_epoch()
    rds = _get_redis()
    if rds is not None:
        # Redis-Pfad: atomar INCR + (einmalig) EXPIRE setzen.
        key = f"draft_preview_rl:{org_id}:{current}"
        try:
            new_count = rds.incr(key)
            # Bei Erstanlage Ablauf setzen — etwas grosszuegig 3700 s, damit
            # ein knapper Stundenwechsel keine Frueh-Verfallenden Buckets erzeugt.
            if new_count == 1:
                rds.expire(key, 3700)
            if new_count > RATE_LIMIT_PER_HOUR:
                _raise_rate_limited()
            return
        except HTTPException:
            raise
        except Exception as exc:  # pragma: no cover — Redis kurzfristig weg
            # Wir wollen die Vorschau nicht voellig blockieren, aber loggen.
            _logger.warning("preview rate-limit: redis incr failed, falling back to in-memory: %s", exc)
            # absichtlich kein return — durchfallen in den in-memory-Pfad

    with _rate_lock:
        bucket = _rate_buckets.get(org_id)
        if bucket is None or bucket.hour_epoch != current:
            bucket = _RateBucket(hour_epoch=current, count=0)
            _rate_buckets[org_id] = bucket
        if bucket.count >= RATE_LIMIT_PER_HOUR:
            _raise_rate_limited()
        bucket.count += 1


def reset_rate_limit() -> None:
    """Test-Helper: setzt alle Rate-Limit-Buckets (in-memory + Redis) zurück."""
    with _rate_lock:
        _rate_buckets.clear()
    rds = _get_redis()
    if rds is not None:
        try:
            # Nur unsere Keys — verhindert versehentliches Flushen fremder Daten.
            for key in rds.scan_iter("draft_preview_rl:*"):
                rds.delete(key)
        except Exception:  # pragma: no cover — bestes-Bemuehen in Tests
            pass


# ─── Rendering ────────────────────────────────────────────────────────────────


# Basisverzeichnis für relative URLs in WeasyPrint (Bilder, CSS) – wir nutzen
# bewusst dasselbe Templates-Root wie der Generator, damit Editor-HTML auf die
# gleichen Assets zugreifen kann (Wappen, Logos, …).
_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates" / "dokumente"


def _wrap_fragment(content_html: str) -> str:
    """Editor-Fragmente in den Dokument-Look des Generators einbetten.

    Der Drafts-Editor arbeitet auf <main>-Fragmenten (ohne <html>/<head>) —
    ohne base.css saehe die Vorschau nach ungestyltem Roh-HTML aus statt nach
    dem Dokument, das spaeter generiert wird. Voll-Dokumente (Altbestand mit
    eigenem <html>) passieren unveraendert.
    """
    if re.search(r"<html[\s>]", content_html, re.IGNORECASE):
        return content_html
    try:
        css = (_TEMPLATES_DIR / "base.css").read_text(encoding="utf-8")
    except OSError:  # pragma: no cover — Asset fehlt nur bei kaputtem Build
        css = ""
    return (
        "<!DOCTYPE html><html lang=\"de\"><head><meta charset=\"utf-8\">"
        f"<style>{css}</style></head>"
        f"<body><main class=\"doc-content\">{content_html}</main></body></html>"
    )


def render_html_to_pdf(content_html: str) -> bytes:
    """Rendert Editor-HTML (Fragment oder Voll-Dokument) zu PDF-Bytes.

    watermark=False – Vorschau ist nicht zum Verteilen gedacht, der Editor
    zeigt eh ein iframe innerhalb der App. Folgt der gleichen Fehler-Semantik
    wie ``document_generator.render_pdf`` (503 bei fehlenden System-Libs).
    """
    content_html = _wrap_fragment(content_html)
    # Wir nutzen den gleichen url_fetcher wie der Generator, sodass externe
    # Ressourcen blockiert werden und nur lokale Templates-Assets passieren.
    try:
        from app.services.document_generator import _safe_url_fetcher  # type: ignore
    except Exception:  # pragma: no cover - defensiv
        _safe_url_fetcher = None  # type: ignore[assignment]

    try:
        from weasyprint import HTML  # lazy import – schwere C-Lib
    except OSError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="PDF-Engine nicht verfügbar (WeasyPrint-Systembibliotheken fehlen).",
        ) from exc

    kwargs: dict = {"string": content_html, "base_url": str(_TEMPLATES_DIR)}
    if _safe_url_fetcher is not None:
        kwargs["url_fetcher"] = _safe_url_fetcher

    return HTML(**kwargs).write_pdf()
