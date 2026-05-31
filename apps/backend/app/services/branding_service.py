"""Service-Logik fürs Cockpit-Branding (Issue #264).

Verantwortet:
* Magic-Bytes-MIME-Detection (kein Vertrauen in Client-Content-Type).
* Speichern des Logos unter ``app/static/branding/{org_id}/logo.{ext}``.
* Aufräumen alter Logo-Dateien beim Re-Upload (sonst sammelt sich der Ordner zu).

Sicherheits-Notizen
-------------------
* Wir verlassen uns NICHT auf den vom Client gemeldeten Content-Type — der ist
  vom Browser/cURL trivial fälschbar. Stattdessen prüfen wir die ersten Bytes
  der Datei gegen eine kurze, harte Whitelist.
* SVG ist textbasiert — minimaler Prefix-Check (`<svg` / `<?xml`). Im
  PDF-Logo-Pfad (siehe app.services.logo_sanitizer) wird SVG zusätzlich gegen
  Skript-Tags gefiltert. Hier reicht das Magic-Gate, da das Branding-Logo nur
  als `<img src="…">` ausgeliefert wird und der Static-Mount keine Skripte
  ausführt.
"""

from __future__ import annotations

import shutil
from pathlib import Path


# 500 KB Hard-Limit pro Logo — Branding-Assets sollten knackig sein, damit das
# Cockpit nicht lädt wie eine Marketing-Seite.
MAX_LOGO_BYTES = 500 * 1024


# Magic-Byte-Erkennung. Wir nutzen bewusst KEIN python-magic (libmagic-Abhängigkeit
# in Prod-Container), sondern eine kurze, hartcodierte Whitelist:
#
#   PNG: 89 50 4E 47 0D 0A 1A 0A
#   JPG: FF D8 FF
#   SVG: '<svg' oder '<?xml' (textbasiert, UTF-8/ASCII-Anfang)
def detect_logo_mime(raw: bytes) -> str | None:
    """Liefert 'image/png' | 'image/jpeg' | 'image/svg+xml' oder None.

    None = unbekanntes/unzulässiges Format → Endpoint muss ablehnen.
    """
    if len(raw) < 4:
        return None
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    # SVG: erlaube optionalen UTF-8-BOM und führendes Whitespace.
    head = raw[:512].lstrip(b"\xef\xbb\xbf").lstrip()
    if head.startswith(b"<svg") or head.startswith(b"<?xml"):
        # Innerhalb der ersten 512 Bytes MUSS '<svg' auftauchen, sonst ist es
        # bloß ein XML-Schnipsel und KEIN SVG.
        if b"<svg" in head:
            return "image/svg+xml"
    return None


_EXT_BY_MIME = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/svg+xml": "svg",
}


def branding_dir(org_id: int, base_dir: Path | None = None) -> Path:
    """Verzeichnis app/static/branding/{org_id}/."""
    root = base_dir or Path(__file__).resolve().parents[1] / "static"
    return root / "branding" / str(org_id)


def public_logo_url(org_id: int, ext: str) -> str:
    """URL-Pfad unter /static/branding/{org_id}/logo.{ext}.

    Der Static-Mount liefert das aus (siehe app.main). Cache-Busting per
    Datei-Mtime-Query können wir später anhängen — vorerst reicht der pure
    Pfad, da Re-Uploads denselben Dateinamen überschreiben.
    """
    return f"/static/branding/{org_id}/logo.{ext}"


def save_logo(
    raw: bytes,
    org_id: int,
    *,
    base_dir: Path | None = None,
) -> tuple[str, str]:
    """Speichert das Logo unter `app/static/branding/{org_id}/logo.{ext}`.

    Liefert (mime, public_url).
    Wirft ValueError bei zu großem oder unzulässigem Inhalt.
    """
    if len(raw) > MAX_LOGO_BYTES:
        raise ValueError(
            f"Logo zu groß ({len(raw)} Bytes, max. {MAX_LOGO_BYTES})."
        )
    mime = detect_logo_mime(raw)
    if mime is None:
        raise ValueError("Nur PNG, JPEG oder SVG erlaubt.")
    ext = _EXT_BY_MIME[mime]

    target_dir = branding_dir(org_id, base_dir=base_dir)
    # Alte Logo-Dateien dieser Org wegräumen (sonst bleiben logo.png + logo.svg
    # gleichzeitig liegen, je nachdem in welcher Reihenfolge hochgeladen wurde).
    if target_dir.exists():
        for old in target_dir.glob("logo.*"):
            try:
                old.unlink()
            except OSError:  # pragma: no cover — best effort, race-tolerant
                pass
    else:
        target_dir.mkdir(parents=True, exist_ok=True)

    target_file = target_dir / f"logo.{ext}"
    target_file.write_bytes(raw)

    return mime, public_logo_url(org_id, ext)


def delete_logo(org_id: int, *, base_dir: Path | None = None) -> None:
    """Löscht den Branding-Logo-Ordner der Org (idempotent)."""
    target_dir = branding_dir(org_id, base_dir=base_dir)
    if target_dir.exists():
        shutil.rmtree(target_dir, ignore_errors=True)
