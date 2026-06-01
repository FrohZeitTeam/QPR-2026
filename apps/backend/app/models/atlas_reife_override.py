"""AtlasReifeOverride — Admin-Override fuer atlas_reife einer Pflicht.

Siehe Migration 0056 fuer Hintergrund. Pro Pflicht maximal EIN Override
(UNIQUE auf ``pflicht_id``). Audit-Spur leben im ``audit_logs`` —
diese Tabelle haelt nur den aktuellen Override-Stand.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


# Erlaubte Werte (deckungsgleich mit ADR-0005-REIFEGRAD).
REIFE_OVERRIDE_VALUES = ("entwurf", "review", "freigegeben")


class AtlasReifeOverride(Base):
    __tablename__ = "atlas_reife_override"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Atlas-Slug — kein DB-FK, weil Atlas im YAML liegt (kein DB-Pendant).
    pflicht_id: Mapped[str] = mapped_column(String(120), nullable=False)
    override_reife: Mapped[str] = mapped_column(String(20), nullable=False)
    # ON DELETE SET NULL: deaktivierter Admin-Account zerstoert die
    # Override-Spur nicht.
    geaendert_durch: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )
    grund: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )

    __table_args__ = (
        UniqueConstraint("pflicht_id", name="uq_atlas_reife_override_pflicht_id"),
        CheckConstraint(
            "override_reife IN ('entwurf','review','freigegeben')",
            name="ck_atlas_reife_override_value",
        ),
    )
