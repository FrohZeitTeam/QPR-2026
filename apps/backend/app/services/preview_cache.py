"""LRU-Cache für gerenderte Dokument-Vorschau-Seiten (PNG-Bytes).

Hintergrund (Issue #238):
Das Vorschau-Modal feuert pro Seite einen Request — bei 50-Seiten-Dokumenten
also bis zu 50 parallele Calls. Jeder Call rief bisher den vollständigen
WeasyPrint-Render (PDF → PyMuPDF → PNG) erneut auf. Das saugt CPU, RAM und
WeasyPrint-Worker leer.

Lösung: ein kleiner thread-safer LRU+TTL-Cache, gekeyt über
(doc_id, page, render_hash). Der render_hash leitet sich aus dem persistenten
Render-Eingaben (Template-ID + serialisierter Kontext + Doc-Version) ab — sobald
sich am Dokument etwas ändert (Release, neuer Generator-Lauf, neue Version),
verschiebt sich der Hash automatisch und alte Einträge laufen via LRU aus.

Zusätzlich gibt es eine explizite invalidate(doc_id)-Funktion für Release/
Re-Render-Pfade — damit die nächste Vorschau garantiert frische Bytes sieht,
auch wenn sich am Hash mal nichts geändert haben sollte (z. B. nur Watermark-
Statuswechsel).
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from collections import OrderedDict
from typing import Any

# Limits bewusst klein — eine Seite ist je nach DPI ~80–250 KB.
# 256 Seiten × ~200 KB ≈ 50 MB Worst-Case. Reicht für ein paar parallel
# geöffnete Vorschau-Modale, ohne den Worker-RAM zu sprengen.
_MAX_ENTRIES = 256
_TTL_SECONDS = 15 * 60  # 15 Minuten — Vorschau-Sessions sind kurzlebig.

# Eintrag: (timestamp, png_bytes)
_store: OrderedDict[tuple[int, int, str], tuple[float, bytes]] = OrderedDict()
_lock = threading.Lock()


def _stable_hash(payload: Any) -> str:
    """Kurzer, deterministischer Hash über das Render-Input.

    Wir nehmen sort_keys + default=str, damit auch date/datetime/Decimal/Enum
    deterministisch serialisiert werden und nicht versehentlich zwei
    semantisch gleiche Kontexte unterschiedliche Hashes liefern.
    """
    raw = json.dumps(payload, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def compute_render_hash(doc, context: dict | None) -> str:
    """Render-Hash für die Cache-Key-Komponente.

    Eingangsgrößen:
    - generator_template_id  (welche Vorlage)
    - generator_context      (welche Daten)
    - doc.version            (jede neue Version → neuer Hash)
    - doc.status             (Demo-Watermark hängt am Status — z. B. ENTWURF)
    - doc.updated_at         (letzte Mutation am Doc-Datensatz)

    Bewusst NICHT Teil des Hashes:
    - Org-Stammdaten — die ändern sich selten, und falls doch, ruft
      invalidate_org(org_id) bzw. die TTL die alten Einträge ab.
    """
    payload = {
        "tpl": getattr(doc, "generator_template_id", None),
        "ctx": context or {},
        "v": getattr(doc, "version", None),
        "s": getattr(doc, "status", None),
        "u": getattr(doc, "updated_at", None),
    }
    return _stable_hash(payload)


def get(doc_id: int, page: int, render_hash: str) -> bytes | None:
    """Liefert gecachte PNG-Bytes oder None. Aktualisiert LRU-Position."""
    key = (doc_id, page, render_hash)
    now = time.monotonic()
    with _lock:
        entry = _store.get(key)
        if entry is None:
            return None
        ts, data = entry
        if now - ts > _TTL_SECONDS:
            # Abgelaufen — entfernen und Miss melden.
            _store.pop(key, None)
            return None
        # LRU: ans Ende verschieben
        _store.move_to_end(key)
        return data


def put(doc_id: int, page: int, render_hash: str, data: bytes) -> None:
    """Legt PNG-Bytes im Cache ab. Evictet ältesten Eintrag bei Überlauf."""
    key = (doc_id, page, render_hash)
    now = time.monotonic()
    with _lock:
        _store[key] = (now, data)
        _store.move_to_end(key)
        while len(_store) > _MAX_ENTRIES:
            _store.popitem(last=False)


def invalidate(doc_id: int) -> int:
    """Entfernt alle Einträge eines Dokuments. Gibt die Anzahl entfernter Keys zurück.

    Wird nach Release / Re-Render / new_version aufgerufen.
    """
    with _lock:
        keys = [k for k in _store if k[0] == doc_id]
        for k in keys:
            _store.pop(k, None)
        return len(keys)


def clear() -> None:
    """Vollständiger Reset — vor allem für Tests gedacht. Setzt BEIDE Stores
    (Dokument-Vorschau + Template-Vorschau, Issue #233) zurück, damit Tests
    nicht unbeabsichtigt Einträge aus dem jeweils anderen Cache sehen."""
    with _lock:
        _store.clear()
        _tpl_store.clear()


def size() -> int:
    """Aktuelle Eintragsanzahl — für Tests/Monitoring."""
    with _lock:
        return len(_store)


# ─── Template-Vorschau (Issue #233) ───────────────────────────────────────────
#
# Für die Vorab-Vorschau im Generator-Panel haben wir noch kein Document — nur
# (org_id, template_id) und einen Demo-Render der ersten Seite. Damit das in
# den gleichen LRU+TTL-Store passt, halten wir einen eigenen, parallelen Store
# (gleiche Schranken, gleiches Lock). Dadurch interferiert die Template-Vorschau
# nicht mit der Dokument-Vorschau (Issue #238) — beide bleiben unabhängig
# invalidierbar.

_tpl_store: OrderedDict[tuple[int, str], tuple[float, bytes]] = OrderedDict()


def get_template_preview(org_id: int, template_id: str) -> bytes | None:
    """Liefert gecachtes Template-Preview-PNG oder None. Aktualisiert LRU-Position."""
    key = (org_id, template_id)
    now = time.monotonic()
    with _lock:
        entry = _tpl_store.get(key)
        if entry is None:
            return None
        ts, data = entry
        if now - ts > _TTL_SECONDS:
            _tpl_store.pop(key, None)
            return None
        _tpl_store.move_to_end(key)
        return data


def put_template_preview(org_id: int, template_id: str, data: bytes) -> None:
    """Legt Template-Preview-PNG im Cache ab. Evictet ältesten Eintrag bei Überlauf."""
    key = (org_id, template_id)
    now = time.monotonic()
    with _lock:
        _tpl_store[key] = (now, data)
        _tpl_store.move_to_end(key)
        while len(_tpl_store) > _MAX_ENTRIES:
            _tpl_store.popitem(last=False)


def clear_template_previews() -> None:
    """Vollständiger Reset des Template-Preview-Stores — für Tests."""
    with _lock:
        _tpl_store.clear()
