"""Dokument-Storage-Abstraktion.

Aktuell: lokales Dateisystem.
S3-ready: storage_key ist ein opaker String (z. B. "orgid/uuid_filename").
Beim Wechsel auf S3 genügt es, save/open_stream/delete zu ersetzen.
"""

from __future__ import annotations

import hashlib
import re
import uuid
from pathlib import Path
from typing import BinaryIO

from app.core.settings import settings


def _base_dir() -> Path:
    return Path(settings.storage_dir).resolve()


def _safe_filename(filename: str) -> str:
    """Bereinigt Dateinamen — verhindert Path-Traversal und Sonderzeichen."""
    # Nur Basisname, kein Verzeichnisanteil
    name = Path(filename).name
    # Erlaube nur alphanumerisch, Punkt, Bindestrich, Unterstrich
    name = re.sub(r"[^\w.\-]", "_", name, flags=re.UNICODE)
    # Doppelpunkte und führende Punkte entfernen
    name = name.lstrip(".")
    return name or "datei"


def save(org_id: int, filename: str, data: bytes) -> tuple[str, str, int]:
    """Speichert Datei-Bytes im lokalen Verzeichnis.

    Returns:
        (storage_key, sha256_hex, size_bytes)
    """
    # Storage-Key bewusst OHNE Originaldateinamen — der Dateiname kann
    # Patientennamen enthalten und gehört nicht in Dateipfade/Logs. Der echte
    # Anzeigename liegt separat in documents.original_filename.
    file_id = uuid.uuid4().hex
    storage_key = f"{org_id}/{file_id}"

    target = _base_dir() / str(org_id) / file_id
    target.parent.mkdir(parents=True, exist_ok=True)

    target.write_bytes(data)

    sha256 = hashlib.sha256(data).hexdigest()
    return storage_key, sha256, len(data)


def open_stream(storage_key: str) -> BinaryIO:
    """Öffnet eine gespeicherte Datei als binären Stream.

    Raises:
        FileNotFoundError: wenn storage_key nicht existiert.
    """
    target = _resolved_within_base(storage_key)
    if target is None:
        raise FileNotFoundError(f"Ungültiger storage_key: {storage_key}")
    return open(target, "rb")


def delete(storage_key: str) -> None:
    """Löscht eine Datei vom Storage (best-effort, kein Fehler wenn nicht vorhanden)."""
    target = _resolved_within_base(storage_key)
    if target is None:
        return
    try:
        target.unlink()
    except FileNotFoundError:
        pass


def _resolved_within_base(storage_key: str) -> Path | None:
    """Löst storage_key gegen das Basisverzeichnis auf und stellt sicher, dass
    der Zielpfad WIRKLICH innerhalb des Storage liegt (verhindert sowohl ".."
    als auch absolute Pfade). Gibt None zurück, wenn außerhalb."""
    base = _base_dir()
    target = (base / storage_key).resolve()
    try:
        target.relative_to(base)
    except ValueError:
        return None
    return target
