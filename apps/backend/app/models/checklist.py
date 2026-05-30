"""Checklist-Katalog-Modelle — global (nicht org-scoped).

checklist_versions: Versionierung je Prüfteil (1a/1b).
checklist_aspects:  Qualitätsbereiche + Aspekte je Version.
checklist_items:    Prüfpunkte je Aspekt.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

_PRUEFTEILE = "('1a','1b')"
_QB_KEYS = "('QB1','QB2','QB3','QB4','QB5')"


class ChecklistVersion(Base):
    __tablename__ = "checklist_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    pruefteil: Mapped[str] = mapped_column(String(2), nullable=False)
    version: Mapped[str] = mapped_column(String(20), nullable=False)
    valid_from: Mapped[date] = mapped_column(Date, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            f"pruefteil IN {_PRUEFTEILE}",
            name="ck_checklist_version_pruefteil",
        ),
        UniqueConstraint("pruefteil", "version", name="uq_checklist_version_pruefteil_version"),
    )


class ChecklistAspect(Base):
    __tablename__ = "checklist_aspects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    version_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("checklist_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    qb_key: Mapped[str] = mapped_column(String(8), nullable=False)
    qb_title: Mapped[str] = mapped_column(String(200), nullable=False)
    aspect_code: Mapped[str] = mapped_column(String(20), nullable=False)
    aspect_title: Mapped[str] = mapped_column(String(300), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)

    # QPR-Bewertungstyp je Aspekt (Feinschliff): "ABCD" (personenbezogen QB1-3/1a,
    # QB1/1b), "binaer" (QB5/1a, QB3/1b: ja/nein), "freitext" (QB4/1a, QB2/1b: ohne Score).
    bewertungstyp: Mapped[str] = mapped_column(String(10), nullable=False, default="ABCD")
    # Aspekt nur bei Auftragsbestandteil zu bewerten (gesamtes QB2/1a) → sonst "entfällt".
    auftragsabhaengig: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # Reiner UI-Hinweis zur Anwendbarkeit (z. B. "nur bei Aufnahme/KH <= 6 Monate").
    filter_hinweis: Mapped[str | None] = mapped_column(String(300), nullable=True)

    # Relationship auf Items — wird im Repository per selectinload eager geladen,
    # damit get_tree() den Katalog in genau zwei Queries (aspects + items) holt
    # statt N+1 (eine Items-Query pro Aspekt). Sortierung über ChecklistItem.sort_order.
    items: Mapped[list["ChecklistItem"]] = relationship(
        "ChecklistItem",
        cascade="all, delete-orphan",
        order_by="ChecklistItem.sort_order",
        lazy="select",
    )

    __table_args__ = (
        CheckConstraint(
            f"qb_key IN {_QB_KEYS}",
            name="ck_checklist_aspect_qb_key",
        ),
        UniqueConstraint("version_id", "aspect_code", name="uq_checklist_aspect_version_code"),
    )


class ChecklistItem(Base):
    __tablename__ = "checklist_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    aspect_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("checklist_aspects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    item_code: Mapped[str] = mapped_column(String(24), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    help_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_hint: Mapped[str | None] = mapped_column(String(300), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        UniqueConstraint("aspect_id", "item_code", name="uq_checklist_item_aspect_code"),
    )
