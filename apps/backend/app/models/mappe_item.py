"""MappeItem — sortierbare Eintraege im Mappen-Editor (Issue #269).

Pro Org eine Liste eigener Mappen-Items, deren Reihenfolge per Drag-and-Drop
im UI veraendert werden kann. Sortierung erfolgt aufsteigend nach
``order_index``; ein einzelner Reorder-Endpoint setzt diesen Wert fuer eine
Liste von Item-IDs in einer einzigen transaktionalen Bulk-Operation.

Tenant-Isolation
----------------
``org_id`` stammt im API-Layer IMMER aus ``ctx.org_id`` (Cookie-Session) —
NIE aus Body, Path oder Query. Jede ID, die in einem Reorder-Payload
auftaucht, wird gegen die eigene Org validiert (siehe Repository).
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MappeItem(Base):
    """Sortierbarer Eintrag im Mappen-Editor."""

    __tablename__ = "mappe_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Anzeige-Titel des Items (max. 200 Zeichen).
    title: Mapped[str] = mapped_column(String(200), nullable=False)

    # Optionaler HTML-Body — wird vor INSERT/UPDATE durch
    # ``sanitize_template_html`` aus Welle 2 gefiltert.
    content_html: Mapped[str] = mapped_column(Text, nullable=False, default="")

    # Sortier-Index — kleinster Wert zuerst. Wird durch reorder() bulk
    # geschrieben; Backfill via Migration 0040.
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Section-Typ (Issue #270): "standard" = atlas-gebunden (default fuer alte
    # Datensaetze, NICHT loeschbar), "custom-section" = eigener Trennblatt-Abschnitt
    # mit custom_titel/custom_beschreibung (loeschbar, editierbar). Migration 0041.
    section_typ: Mapped[str] = mapped_column(
        String(32), nullable=False, default="standard", server_default="standard",
    )

    # Nur fuer section_typ="custom-section" gesetzt — separate Felder, damit
    # die bestehenden title/content_html-Spalten ihre Semantik fuer
    # atlas-gebundene Items behalten.
    custom_titel: Mapped[str | None] = mapped_column(String(200), nullable=True)
    custom_beschreibung: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False,
    )
