"""Dokument-Storage-Abstraktion.

Aktuell: lokales Dateisystem.
S3-ready: storage_key ist ein opaker String (z. B. "orgid/uuid_filename").
Beim Wechsel auf S3 genügt es, save/open_stream/delete zu ersetzen.

Verschlüsselung at-rest (Art. 32 DSGVO):
  Wenn settings.storage_encryption_key gesetzt (Fernet-Key, base64-urlsafe),
  werden Bytes vor dem Schreiben verschlüsselt und beim Lesen entschlüsselt.
  sha256 und size werden weiterhin über die Original-Klartext-Bytes berechnet
  (Integrität/Dedup stabil). Kein Key → Klartext (abwärtskompatibel).
"""

from __future__ import annotations

import hashlib
import io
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


def _get_fernet():
    """Gibt eine Fernet-Instanz zurück, oder None wenn kein Key gesetzt."""
    key = settings.storage_encryption_key
    if not key:
        return None
    # Lazy import — vermeidet cryptography-Import wenn nicht benötigt.
    from cryptography.fernet import Fernet
    return Fernet(key.encode() if isinstance(key, str) else key)


def save(org_id: int, filename: str, data: bytes) -> tuple[str, str, int]:
    """Speichert Datei-Bytes im lokalen Verzeichnis.

    Returns:
        (storage_key, sha256_hex, size_bytes)

    sha256 und size_bytes basieren immer auf den ORIGINAL-Klartext-Bytes,
    unabhängig davon ob at-rest-Verschlüsselung aktiv ist.
    """
    # Storage-Key bewusst OHNE Originaldateinamen — der Dateiname kann
    # Patientennamen enthalten und gehört nicht in Dateipfade/Logs. Der echte
    # Anzeigename liegt separat in documents.original_filename.
    file_id = uuid.uuid4().hex
    storage_key = f"{org_id}/{file_id}"

    target = _base_dir() / str(org_id) / file_id
    target.parent.mkdir(parents=True, exist_ok=True)

    # sha256/size IMMER über Klartext (Integrität/Dedup stabil).
    sha256 = hashlib.sha256(data).hexdigest()
    size = len(data)

    fernet = _get_fernet()
    if fernet is not None:
        write_data = fernet.encrypt(data)
    else:
        write_data = data

    target.write_bytes(write_data)

    return storage_key, sha256, size


def open_stream(storage_key: str) -> BinaryIO:
    """Öffnet eine gespeicherte Datei als binären Stream (Klartext).

    Bei aktiver Verschlüsselung werden die Bytes entschlüsselt und als
    BytesIO-Stream zurückgegeben (kein Dateihandle, da vollständig in Memory).

    Raises:
        FileNotFoundError: wenn storage_key nicht existiert.
    """
    target = _resolved_within_base(storage_key)
    if target is None:
        raise FileNotFoundError(f"Ungültiger storage_key: {storage_key}")

    fernet = _get_fernet()
    if fernet is not None:
        raw = target.read_bytes()
        plaintext = fernet.decrypt(raw)
        return io.BytesIO(plaintext)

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
