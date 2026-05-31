"""Schemas für das Cockpit-Branding (Issue #264).

Pro Org konfigurierbar:
* Logo (Datei, gespeichert unter app/static/branding/{org_id}/logo.{ext})
* Primärfarbe (Hex)
* Sekundärfarbe (Hex)
* Header-Text (kurze Headline im Cockpit-Header)
* Footer-Text (Impressum/Footer-Zeile pro Org)
"""

from __future__ import annotations

import re
from typing import Annotated

from pydantic import BaseModel, Field, field_validator


# Hex-Color-Pattern: #RRGGBB (klein- ODER groß-Hex, exakt 7 Zeichen inkl. #).
# Kein #RGB-Kurzformat (eindeutig validierbar, Frontend kann immer #RRGGBB liefern).
_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


HexColor = Annotated[str, Field(min_length=7, max_length=7)]


def _normalize_color(value: str | None) -> str | None:
    if value is None:
        return None
    v = value.strip()
    if not _HEX_COLOR_RE.match(v):
        raise ValueError(
            "Ungültige Hex-Farbe — erwartet wird '#RRGGBB' (z. B. '#0F62FE')."
        )
    return v.upper()


class BrandingResponse(BaseModel):
    """Aktuelle Branding-Konfig der Org."""

    logo_url: str | None = None
    primary_color: str | None = None
    secondary_color: str | None = None
    header_text: str | None = None
    footer_text: str | None = None


class BrandingUpdateRequest(BaseModel):
    """Update für Farben + Texte. Logo geht über separaten Upload-Endpoint."""

    primary_color: str | None = Field(default=None, min_length=7, max_length=7)
    secondary_color: str | None = Field(default=None, min_length=7, max_length=7)
    header_text: str | None = Field(default=None, max_length=200)
    footer_text: str | None = Field(default=None, max_length=500)

    @field_validator("primary_color", "secondary_color")
    @classmethod
    def _check_color(cls, v: str | None) -> str | None:
        return _normalize_color(v)

    @field_validator("header_text", "footer_text")
    @classmethod
    def _strip_text(cls, v: str | None) -> str | None:
        if v is None:
            return None
        s = v.strip()
        return s if s else None
