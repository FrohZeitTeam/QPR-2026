"""AtlasUpdate + OrgUpdateNotification — Push neuer Atlas-Pflichten (Issue #276).

Hintergrund
-----------
Der qm-research-Atlas ist ein versioniertes Snapshot-Repo. Wenn die Welle 4
des Atlas neue ``pflicht_ids`` einfuegt, sollen alle Orgs eine
Benachrichtigung erhalten — ohne sich neu durch das Onboarding klicken zu
muessen.

Modell
------
* ``AtlasUpdate`` haelt EIN Event pro Atlas-Version, in der neue Pflichten
  aufgetaucht sind (``atlas_version`` = qm-research-Commit-SHA, eindeutig).
  ``neu_hinzugefuegt`` ist die Liste der Pflicht-IDs als JSON-Array.
* ``OrgUpdateNotification`` verknuepft jede Org mit jedem Update. Status
  ``gelesen`` ist pro Org pro Update.

Tenant-Isolation
----------------
``org_id`` ist nicht-null; API-Layer setzt sie ausschliesslich aus
``ctx.org_id``. Update-Eintraege selbst sind nicht org-scoped — sie sind die
Quelle, aus der pro Org Notifications fanned out werden.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON, Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AtlasUpdate(Base):
    """Ein Atlas-Update-Event — pro Atlas-Version genau ein Eintrag,
    in der neue Pflichten dazugekommen sind."""

    __tablename__ = "atlas_updates"
    __table_args__ = (
        UniqueConstraint("atlas_version", name="uq_atlas_updates_version"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # qm-research-Commit-SHA (kurz oder lang). Eindeutig — pro Snapshot ein Update.
    atlas_version: Mapped[str] = mapped_column(
        String(64), nullable=False,
    )

    # Liste neu hinzugefuegter Pflicht-IDs (JSON-Array von Strings).
    neu_hinzugefuegt: Mapped[list[Any]] = mapped_column(
        JSON, nullable=False, default=list,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False, index=True,
    )


class OrgUpdateNotification(Base):
    """Push-Eintrag pro (Org, AtlasUpdate). Per-Org-gelesen-Status."""

    __tablename__ = "org_update_notifications"
    __table_args__ = (
        UniqueConstraint(
            "org_id", "atlas_update_id", name="uq_org_update_notification",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    atlas_update_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("atlas_updates.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    gelesen: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
    )

    gelesen_am: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )
