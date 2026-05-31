"""Live-PDF-Vorschau für Dokumenten-Entwürfe (Tipp-Pause, Issue #268).

Stellt drei Dinge bereit:

* :func:`render_html_to_pdf` – rendert einen rohen HTML-String zu PDF-Bytes
  über WeasyPrint (gleiche Engine wie ``document_generator.render_pdf``,
  aber **ohne** Wasserzeichen und ohne Jinja2-Template, da der Body bereits
  vom Editor stammt).
* :func:`get_cached_pdf` / :func:`put_cached_pdf` – kurzlebiger in-memory
  Cache (TTL 60 s) gekeyed über (template_key, sha256(content_html)).
* :func:`check_and_increment_rate_limit` – org-gebundener
  Stunden-Counter (max 30 Renders/Stunde/Org, reset am Stundenwechsel).

Bewusst nichts persistiert: Vorschau ist flüchtig, der Editor ruft den
Endpoint mit jedem Tipp-Pause-Trigger erneut auf. In-memory genügt, weil
ein einzelner Backend-Prozess die Tipp-Pausen einer Org erhält
(Sticky-Session auf Reverse-Proxy ist nicht erforderlich – im worst case
sieht der User halt zweimal „MISS“).
"""

from __future__ import annotations

import hashlib
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, status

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


def _cache_key(template_key: str, content_html: str) -> str:
    """Stabiler Cache-Key: template_key + sha256(content_html).

    template_key fließt mit ein, damit unterschiedliche Vorlagen bei zufällig
    identischem HTML-Inhalt nicht kollidieren.
    """
    digest = hashlib.sha256(content_html.encode("utf-8")).hexdigest()
    return f"{template_key}:{digest}"


def get_cached_pdf(template_key: str, content_html: str) -> Optional[bytes]:
    """Liefert gecachte PDF-Bytes oder None bei Miss/abgelaufen."""
    key = _cache_key(template_key, content_html)
    with _cache_lock:
        entry = _cache.get(key)
        if entry is None:
            return None
        if _now() - entry.inserted_at > CACHE_TTL_SECONDS:
            # abgelaufen — opportunistisch entfernen
            _cache.pop(key, None)
            return None
        return entry.pdf_bytes


def put_cached_pdf(template_key: str, content_html: str, pdf_bytes: bytes) -> None:
    """Speichert PDF-Bytes im in-memory Cache (TTL 60 s)."""
    key = _cache_key(template_key, content_html)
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


def _current_hour_epoch() -> int:
    return int(time.time()) // 3600


def check_and_increment_rate_limit(org_id: int) -> None:
    """Wirft 429, wenn die Org das Stunden-Limit überschritten hat.

    Bei erfolgreichem Check wird der Counter atomar erhöht. Reset erfolgt
    automatisch beim Stundenwechsel (neuer ``hour_epoch``).
    """
    current = _current_hour_epoch()
    with _rate_lock:
        bucket = _rate_buckets.get(org_id)
        if bucket is None or bucket.hour_epoch != current:
            bucket = _RateBucket(hour_epoch=current, count=0)
            _rate_buckets[org_id] = bucket
        if bucket.count >= RATE_LIMIT_PER_HOUR:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    "Vorschau-Limit erreicht (30 Renders pro Stunde). "
                    "Bitte später erneut versuchen."
                ),
            )
        bucket.count += 1


def reset_rate_limit() -> None:
    """Test-Helper: setzt alle Rate-Limit-Buckets zurück."""
    with _rate_lock:
        _rate_buckets.clear()


# ─── Rendering ────────────────────────────────────────────────────────────────


# Basisverzeichnis für relative URLs in WeasyPrint (Bilder, CSS) – wir nutzen
# bewusst dasselbe Templates-Root wie der Generator, damit Editor-HTML auf die
# gleichen Assets zugreifen kann (Wappen, Logos, …).
_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates" / "dokumente"


def render_html_to_pdf(content_html: str) -> bytes:
    """Rendert rohes HTML (vom Editor) zu PDF-Bytes via WeasyPrint.

    watermark=False – Vorschau ist nicht zum Verteilen gedacht, der Editor
    zeigt eh ein iframe innerhalb der App. Folgt der gleichen Fehler-Semantik
    wie ``document_generator.render_pdf`` (503 bei fehlenden System-Libs).
    """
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
