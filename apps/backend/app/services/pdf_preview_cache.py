"""LRU+TTL-Cache für vollständige Dokument-Vorschau-PDFs + Concurrency-Limit.

Hintergrund (Issue #238 — Lazy-Load):
Das Vorschau-Modal lädt das komplette PDF einmal pro Öffnung. Bei vielen
gleichzeitig offenen Vorschauen (z. B. Quartals-Audit, Multi-Tab-Workflow)
würde jedes Mal der vollständige WeasyPrint-Render-Pfad laufen und die
WeasyPrint-Worker leeren. Zusätzlich kann WeasyPrint nicht beliebig viele
Renders parallel verkraften — der Pango/Cairo-Stack zieht Speicher/CPU.

Lösung:
1. Ein LRU+TTL-Cache (max 50 PDFs, TTL 5min), gekeyt über
   (doc_id, render_hash). Der Hash kommt aus ``preview_cache.compute_render_hash``
   — gleiche Invalidierungs-Semantik wie beim PNG-Cache.
2. Ein ``asyncio.Semaphore(3)`` begrenzt parallele Renders auf 3 — alle weiteren
   Aufrufer warten, statt einen vierten WeasyPrint-Lauf zu starten.

Hinweis zur Thread-/Async-Safety:
- Der LRU-Store ist via ``threading.Lock`` geschützt — der Endpunkt selbst
  kann synchron oder via Threadpool aufgerufen werden.
- Der Semaphor ist ``asyncio.Semaphore`` — er lebt im aktuellen Event-Loop
  und limitiert *async* Endpoints. Synchrone Endpunkte können
  ``acquire_render_slot_sync()`` nutzen (Thread-Semaphore-Variante).
"""

from __future__ import annotations

import asyncio
import threading
import time
from collections import OrderedDict
from contextlib import asynccontextmanager, contextmanager

# Limits bewusst klein — ein generiertes PDF ist typ. 50–500 KB.
# 50 × ~500 KB ≈ 25 MB Worst-Case.
_MAX_ENTRIES = 50
_TTL_SECONDS = 5 * 60  # 5 Minuten

# Parallele Render-Calls hart deckeln — WeasyPrint ist CPU/RAM-intensiv und
# der Pango-Layout-Pfad ist nicht beliebig skalierbar.
_MAX_PARALLEL_RENDERS = 3

# Eintrag: (timestamp, pdf_bytes)
_store: OrderedDict[tuple[int, str], tuple[float, bytes]] = OrderedDict()
_lock = threading.Lock()

# Async-Semaphor — lazy initialisiert, damit wir nicht beim Import-Zeitpunkt
# einen Event-Loop binden, der zur Test-Zeit ggf. noch nicht existiert.
_async_sem: asyncio.Semaphore | None = None
_async_sem_lock = threading.Lock()

# Thread-Semaphor für synchrone Endpunkte (FastAPI sync def-Routen laufen im
# Threadpool — wir wollen dort die gleiche Schranke).
_thread_sem = threading.Semaphore(_MAX_PARALLEL_RENDERS)


def _get_async_semaphore() -> asyncio.Semaphore:
    """Liefert den (lazy initialisierten) asyncio.Semaphore.

    Wir erzeugen ihn beim ersten Zugriff — so binden wir uns nicht an einen
    Loop, der erst beim Test-Start entsteht.
    """
    global _async_sem
    with _async_sem_lock:
        if _async_sem is None:
            _async_sem = asyncio.Semaphore(_MAX_PARALLEL_RENDERS)
        return _async_sem


def get(doc_id: int, render_hash: str) -> bytes | None:
    """Liefert gecachte PDF-Bytes oder None. Aktualisiert LRU-Position."""
    key = (doc_id, render_hash)
    now = time.monotonic()
    with _lock:
        entry = _store.get(key)
        if entry is None:
            return None
        ts, data = entry
        if now - ts > _TTL_SECONDS:
            _store.pop(key, None)
            return None
        _store.move_to_end(key)
        return data


def put(doc_id: int, render_hash: str, data: bytes) -> None:
    """Legt PDF-Bytes im Cache ab. Evictet ältesten Eintrag bei Überlauf."""
    key = (doc_id, render_hash)
    now = time.monotonic()
    with _lock:
        _store[key] = (now, data)
        _store.move_to_end(key)
        while len(_store) > _MAX_ENTRIES:
            _store.popitem(last=False)


def invalidate(doc_id: int) -> int:
    """Entfernt alle Einträge eines Dokuments. Liefert Anzahl entfernter Keys."""
    with _lock:
        keys = [k for k in _store if k[0] == doc_id]
        for k in keys:
            _store.pop(k, None)
        return len(keys)


def clear() -> None:
    """Vollständiger Reset — vor allem für Tests."""
    with _lock:
        _store.clear()


def size() -> int:
    """Aktuelle Eintragsanzahl — für Tests/Monitoring."""
    with _lock:
        return len(_store)


def max_parallel_renders() -> int:
    """Konfigurierte Obergrenze — für Tests/Monitoring."""
    return _MAX_PARALLEL_RENDERS


@asynccontextmanager
async def acquire_render_slot():
    """Async-Context-Manager: belegt einen der ``_MAX_PARALLEL_RENDERS`` Slots.

    Verwendung in async-Endpunkten:

        async with pdf_preview_cache.acquire_render_slot():
            pdf_bytes = render_pdf(...)
    """
    sem = _get_async_semaphore()
    await sem.acquire()
    try:
        yield
    finally:
        sem.release()


@contextmanager
def acquire_render_slot_sync():
    """Sync-Context-Manager — gleiche Schranke für sync FastAPI-Routen.

    FastAPI führt sync def-Routen im Threadpool aus; dort wäre der
    asyncio-Semaphor nicht greifbar. Der Thread-Semaphor bietet die gleiche
    Obergrenze und ist im Threadpool unbedenklich.
    """
    _thread_sem.acquire()
    try:
        yield
    finally:
        _thread_sem.release()
