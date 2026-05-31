"""In-Memory-Cache + Org-Rate-Limit für die Live-PDF-Vorschau der Mappe (#271).

Die Vollausgabe der Mappe (``pruefungsmappe_service.build_mappe_pdf_to_file``)
ist teuer: Cover + TOC + alle Belege werden gerendert und zu einem PDF
verschmolzen. Bei der Live-Vorschau im Cockpit (Iframe rechts vom
Mappen-Editor) tippt die UI bewusst nach jedem Reorder-Event den Endpoint an
— ohne Cache würde jede kleine Änderung einen kompletten Build auslösen.

Zwei voneinander unabhängige Schutzschichten:

* **Cache (TTL 120 s)** — Key = ``(org_id, hash_of_items_state)``. Solange der
  Zustand der Mappe (Liste der Dokument-IDs + Hash-relevanter Metadaten)
  unverändert bleibt, liefern wir das zuletzt gebaute PDF aus. Der Hash
  ändert sich, sobald ein Beleg ergänzt, ersetzt, sortiert oder zurückgezogen
  wird → die nächste Vorschau ist automatisch aktuell.
* **Rate-Limit (max 10 / Stunde pro Org)** — schützt zusätzlich vor einem
  pathologischen Klick-Spam, falls die UI den Cache umgeht (z. B. weil der
  Inhaber wirklich permanent Belege ein-/ausräumt). Greift ausschließlich
  auf **Cache-Misses**: Cache-Treffer sind billig und sollen nicht zählen.

In-Memory ist hier bewusst — die Vorschau ist ephemer, ein Restart des
Workers darf ruhig zum Re-Build führen. Im Multi-Worker-Setup hat zwar jeder
Worker seinen eigenen Cache, das verschiebt das Limit nach oben, ist aber
für eine Vorschau akzeptabel (für harte Limits siehe slowapi+Redis im
Share-/Download-Pfad).
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from dataclasses import dataclass, field

from app.models.document import Document

# Cache-TTL und Rate-Limit als Modul-Konstanten — Tests können sie zur
# Laufzeit überschreiben (monkeypatch), Produktion arbeitet mit den Defaults.
CACHE_TTL_SECONDS = 120
RATE_LIMIT_MAX_PER_HOUR = 10
RATE_LIMIT_WINDOW_SECONDS = 3600


@dataclass
class _CacheEntry:
    pdf_bytes: bytes
    state_hash: str
    expires_at: float


@dataclass
class _RateBucket:
    """Sliding-Window-Counter pro Org. Wir speichern die einzelnen Timestamps,
    weil die Anzahl pro Stunde klein ist (≤ 10) — kein Memory-Issue, dafür
    eine echte rollierende Auswertung statt grober Fenster-Buckets."""

    hits: list[float] = field(default_factory=list)


_cache: dict[int, _CacheEntry] = {}
_rate_buckets: dict[int, _RateBucket] = {}
_lock = threading.Lock()


# ── Zustands-Hash ────────────────────────────────────────────────────────────


def compute_items_state_hash(docs: list[Document]) -> str:
    """Stabiler Hash über die Mappen-relevanten Felder aller Dokumente.

    Bewusst NICHT nur ``id`` — das würde Edits am gleichen Dokument (neue
    Version, neuer Titel, geänderter QB-Schlüssel, Inhalt) übersehen. Wir
    nehmen alle Felder, die das gerenderte PDF inhaltlich beeinflussen
    (Reihenfolge, Cover-Listings, TOC, Inhalt der Belege via ``sha256`` und
    ``updated_at``). Reihenfolge: aufsteigende ID, damit der Hash deterministisch
    ist (die Mappe sortiert intern selbst nach QB).
    """
    rows: list[list] = []
    for d in sorted(docs, key=lambda x: x.id):
        rows.append([
            d.id,
            getattr(d, "qb_key", None),
            getattr(d, "doc_type", None),
            getattr(d, "title", None),
            getattr(d, "slot_key", None),
            getattr(d, "sha256", None),
            getattr(d, "valid_from", None) and d.valid_from.isoformat(),
            getattr(d, "valid_until", None) and d.valid_until.isoformat(),
            getattr(d, "updated_at", None) and d.updated_at.isoformat(),
            getattr(d, "status", None),
        ])
    payload = json.dumps(rows, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


# ── Cache ────────────────────────────────────────────────────────────────────


def get_cached(org_id: int, state_hash: str) -> bytes | None:
    """Liefert das gecachte PDF, sofern der Zustand identisch und nicht abgelaufen."""
    now = time.time()
    with _lock:
        entry = _cache.get(org_id)
        if entry is None:
            return None
        if entry.expires_at < now or entry.state_hash != state_hash:
            # Stale/anderer Zustand → räumen
            _cache.pop(org_id, None)
            return None
        return entry.pdf_bytes


def put_cached(org_id: int, state_hash: str, pdf_bytes: bytes) -> None:
    """Speichert das frisch gebaute PDF im Cache (Single-Entry pro Org)."""
    with _lock:
        _cache[org_id] = _CacheEntry(
            pdf_bytes=pdf_bytes,
            state_hash=state_hash,
            expires_at=time.time() + CACHE_TTL_SECONDS,
        )


def invalidate(org_id: int) -> None:
    """Wirft den Cache-Eintrag der Org weg. Test-Helper / Defensiv-Hook."""
    with _lock:
        _cache.pop(org_id, None)


# ── Rate-Limit ───────────────────────────────────────────────────────────────


def _gc_bucket(bucket: _RateBucket, now: float) -> None:
    cutoff = now - RATE_LIMIT_WINDOW_SECONDS
    bucket.hits = [t for t in bucket.hits if t >= cutoff]


def check_rate_limit(org_id: int) -> bool:
    """True = darf bauen. False = Limit erschöpft.

    Wird nur bei einem Cache-Miss aufgerufen. Cache-Hits gelten als kostenlos.
    """
    now = time.time()
    with _lock:
        bucket = _rate_buckets.setdefault(org_id, _RateBucket())
        _gc_bucket(bucket, now)
        if len(bucket.hits) >= RATE_LIMIT_MAX_PER_HOUR:
            return False
        bucket.hits.append(now)
        return True


def reset_rate_limit(org_id: int) -> None:
    """Test-Helper: setzt den Rate-Limit-Zähler für eine Org zurück."""
    with _lock:
        _rate_buckets.pop(org_id, None)


def reset_all() -> None:
    """Test-Helper: leert Cache und Rate-Limit komplett (z. B. zwischen Tests)."""
    with _lock:
        _cache.clear()
        _rate_buckets.clear()
