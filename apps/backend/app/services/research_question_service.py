"""Service-Layer fuer R&D-Research-Page.

Aufgaben
--------
* Storage-Pfad-Generierung fuer Uploads (ULID-like Sortier-ID).
* Magic-Byte-Validierung fuer PDF/DOCX (Defense-in-Depth analog zu
  ``app/api/delegations.py``).
* Atlas-Pflicht-IDs als JSON parsen/serialisieren (Pflicht-IDs sind
  Strings ohne DB-Foreign-Key, daher denormalisiert in einer TEXT-Spalte).

Storage-Layout
--------------
``{storage_dir}/research/{question_id}/{ulid}.{ext}``

Path-Traversal-Guard: Die Storage-Pfade werden NUR Server-seitig
konstruiert; ``question_id`` ist per Slug-Regex validiert
(``[a-z0-9\\-]+``), Dateiendung ist auf Allowlist beschraenkt. Beim
Lesen wird zusaetzlich gegen das Basisverzeichnis aufgeloest.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import time
from pathlib import Path
from typing import Final

from fastapi import HTTPException, status

from app.core.settings import settings


# 50 MB ist der Task-Spec — knapp ueber der Body-Size-Middleware-Grenze
# (25 MB Default). Wir erlauben hier dennoch 50 MB, weil Research-Uploads
# eigene Endpoints sind und die Middleware fuer Pfad ``/api/admin/research``
# in Folge-PRs heraufgesetzt werden kann.
MAX_UPLOAD_BYTES: Final[int] = 50 * 1024 * 1024

# Erlaubte MIME-Types und ihre Erweiterungen.
ALLOWED_MIMES: Final[frozenset[str]] = frozenset({
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
})

ALLOWED_EXTENSIONS: Final[frozenset[str]] = frozenset({".pdf", ".docx"})

# Magic-Bytes — Defense-in-Depth gegen Content-Type-Spoofing.
# PDF: %PDF-     (0x25 50 44 46 2D)
# DOCX: PK\x03\x04 (DOCX ist ein ZIP; Inhalt wird hier nicht weiter inspiziert,
#                  Office-Makros sind eine bekannte Restgefahr — Files werden
#                  daher NICHT inline ausgefuehrt, nur als Attachment geliefert).
_PDF_MAGIC = b"%PDF-"
_ZIP_MAGIC = b"PK\x03\x04"


# Slug-Validator: Frage-IDs muessen URL-safe und Filesystem-safe sein.
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9\-_]{0,118}[a-z0-9]$")


def validate_slug(slug: str) -> None:
    """Wirft 400, wenn ``slug`` kein zulaessiger Frage-ID-Slug ist.

    Verhindert Path-Traversal, indem keine Slashes/Punkte/Backslashes
    akzeptiert werden. Die Regex erzwingt Kleinbuchstaben, Ziffern,
    Bindestrich, Underscore — Start/Ende muessen alphanumerisch sein.
    """
    if not _SLUG_RE.match(slug):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ungueltige question_id (erlaubt: a-z, 0-9, -, _)",
        )


def parse_atlas_pflicht_ids(raw: str | None) -> list[str]:
    """Parst die JSON-Array-Spalte robust. Bei kaputtem JSON: leere Liste.

    Hintergrund: Die Spalte ist TEXT (siehe Migration 0054). Wir wollen,
    dass ein historisch korrupter Eintrag nicht den ganzen List-Endpoint
    abreisst — daher Best-Effort-Parsing.
    """
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return []
    if not isinstance(parsed, list):
        return []
    return [str(x) for x in parsed if isinstance(x, str)]


def serialize_atlas_pflicht_ids(ids: list[str]) -> str:
    """JSON-Serialisierung; ``[]`` wird als ``"[]"`` zurueckgegeben."""
    return json.dumps([str(x) for x in ids], ensure_ascii=False)


# ── ULID-like Sortier-ID ────────────────────────────────────────────────────


def generate_ulid_like() -> str:
    """Erzeugt eine ULID-aehnliche, lexikografisch sortierbare ID.

    Format: ``<ts_ms_hex:12>_<rand_hex:16>`` — 12 Hex-Zeichen Timestamp
    (Millisekunden seit Epoch, gross genug bis ~Jahr 9000) + 16 Hex-Zeichen
    Zufall (64 Bit). Reicht fuer Sortier-/Eindeutigkeitszwecke; echte
    ULID-Lib waere die saubere Loesung, aber ohne neue Dependency.
    """
    ts_ms = int(time.time() * 1000)
    ts_hex = f"{ts_ms:012x}"
    rand_hex = secrets.token_hex(8)  # 8 Bytes = 16 Hex-Chars
    return f"{ts_hex}_{rand_hex}"


# ── Magic-Byte-Validierung ──────────────────────────────────────────────────


def detect_signature_mime(raw: bytes) -> str | None:
    """Bestimmt MIME aus den ersten Bytes — None wenn unbekannt."""
    if not raw:
        return None
    if raw.startswith(_PDF_MAGIC):
        return "application/pdf"
    if raw.startswith(_ZIP_MAGIC):
        # DOCX ist ein ZIP-Container. Wir akzeptieren das hier, das
        # Frontend muss die Endung .docx erzwingen (siehe API-Layer).
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return None


def cross_check_signature(
    *, declared_mime: str, suffix: str, raw: bytes,
) -> None:
    """Wirft 415, wenn Magic-Bytes nicht zum deklarierten MIME passen.

    Validierungsstufen:
    1) Echter Header muss zu einem der erlaubten Formate gehoeren.
    2) Echter Header muss zum gemeldeten Content-Type passen.
    3) Dateiendung muss zum echten Header passen (kein .pdf-Spoof als ZIP).
    """
    real = detect_signature_mime(raw)
    if real is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Dateiinhalt entspricht keinem erlaubten Format (PDF, DOCX).",
        )
    if real != declared_mime:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Dateiinhalt ({real}) widerspricht dem Content-Type "
                f"({declared_mime}) — Upload abgelehnt."
            ),
        )

    expected_suffixes: dict[str, frozenset[str]] = {
        "application/pdf": frozenset({".pdf"}),
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": frozenset({".docx"}),
    }
    if suffix not in expected_suffixes.get(real, frozenset()):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Dateiendung {suffix!r} passt nicht zum echten Inhaltstyp ({real})."
            ),
        )


# ── Storage ─────────────────────────────────────────────────────────────────


def _base_dir() -> Path:
    """Basisverzeichnis fuer Research-Uploads.

    Liegt unter ``storage_dir/research`` (NICHT ``app/static/research``
    wie im Task skizziert), damit es derselben Verschluesselung/Backup-
    Policy folgt wie Dokumente. ``app/static`` ist fuer ausgelieferte
    statische Web-Assets reserviert.
    """
    return Path(settings.storage_dir).resolve() / "research"


def _safe_suffix(filename: str) -> str:
    """Extrahiert die Endung in Kleinschrift, oder leerer String."""
    if "." not in filename:
        return ""
    return "." + filename.rsplit(".", 1)[-1].lower()


def store_upload(
    *, question_id: str, original_filename: str, data: bytes, suffix: str,
) -> tuple[str, int, str]:
    """Schreibt ``data`` in den Research-Storage und gibt (stored_path, size, sha256) zurueck.

    ``stored_path`` ist der RELATIVE Storage-Key
    (``research/{question_id}/{ulid}.{ext}``), nicht der absolute Pfad —
    so bleibt der DB-Wert portabel beim Wechsel auf S3/anderes Volume.
    """
    validate_slug(question_id)
    if suffix not in ALLOWED_EXTENSIONS:
        # Bereits im API-Layer geprueft; hier nochmal als Defense-in-Depth.
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Dateiendung muss .pdf oder .docx sein",
        )

    file_id = generate_ulid_like()
    rel_path = f"research/{question_id}/{file_id}{suffix}"
    target = _base_dir() / question_id / f"{file_id}{suffix}"

    # Resolve-Check: der konstruierte Pfad MUSS unter _base_dir liegen.
    base = _base_dir()
    if not str(target.resolve()).startswith(str(base.resolve())):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pfad ausserhalb des Storage-Roots",
        )

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)

    sha256 = hashlib.sha256(data).hexdigest()
    return rel_path, len(data), sha256


def resolve_stored_path(stored_path: str) -> Path:
    """Loest einen DB-``stored_path`` gegen das Basisverzeichnis auf.

    Wirft 404, wenn die Datei ausserhalb des Storage-Roots liegt (z.B.
    weil der DB-Eintrag manipuliert wurde) oder nicht existiert.
    """
    # research/... -> {storage_dir}/research/...
    # Wir haengen direkt an storage_dir, weil _base_dir bereits "research"
    # enthaelt — also entfernen wir das Praefix einmal.
    if not stored_path.startswith("research/"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Datei nicht gefunden",
        )
    rel = stored_path[len("research/"):]
    base = _base_dir()
    target = (base / rel).resolve()
    try:
        target.relative_to(base.resolve())
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Datei nicht gefunden",
        ) from None
    if not target.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Datei nicht gefunden",
        )
    return target


def delete_stored(stored_path: str) -> None:
    """Best-effort-Loeschung. Schluckt FileNotFoundError."""
    try:
        target = resolve_stored_path(stored_path)
    except HTTPException:
        return
    try:
        os.unlink(target)
    except FileNotFoundError:
        pass
