"""Pydantic-Schemas fuer Mappen-Custom-Sections (Issue #270).

Eigene Abschnitte/Trennblaetter in der Pruefungsmappe ohne Pflicht-Bindung.
Werden im selben ``mappe_items``-Backend persistiert, der Diskriminator
``section_typ`` trennt sie strikt von atlas-gebundenen ``standard``-Items.
"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


# 64 KB reichen fuer einen Trennblatt-Beschreibungstext locker und schuetzen
# vor DoS/DB-Bloat. Sanitization filtert zusaetzlich Script/Style/etc.
_MAX_BESCHREIBUNG_BYTES = 64 * 1024


class MappeCustomSectionCreate(BaseModel):
    """Body fuer POST /api/mappe/custom-section."""

    titel: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Anzeigetitel des eigenen Abschnitts (1-200 Zeichen).",
    )
    beschreibung: str = Field(
        default="",
        max_length=_MAX_BESCHREIBUNG_BYTES,
        description="Optionaler HTML-Beschreibungstext (Tiptap, max. 64 KB).",
    )


class MappeCustomSectionUpdate(BaseModel):
    """Body fuer PUT /api/mappe/items/{id} (nur Custom-Sections)."""

    custom_titel: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Neuer Titel des Custom-Abschnitts (1-200 Zeichen).",
    )
    custom_beschreibung: str = Field(
        default="",
        max_length=_MAX_BESCHREIBUNG_BYTES,
        description="Neue HTML-Beschreibung (Tiptap, max. 64 KB).",
    )


class MappeItemRead(BaseModel):
    """Lese-Repraesentation eines Mappen-Items (standard ODER custom-section)."""

    id: int
    section_typ: str
    title: str
    content_html: str
    order_index: int
    custom_titel: str | None
    custom_beschreibung: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
