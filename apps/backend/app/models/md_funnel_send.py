"""MD-Stichtag-Funnel-Versand-Tracking (Idempotenz pro Org + Milestone).

Identische Struktur wie EmailFunnelSent (Lifecycle-Funnel), aber semantisch
getrennt: Der Stichtag-Funnel (T-30/T-14/T-7/T-1 vor 1.7.2026) ist
zeitlich befristet — nach dem Stichtag kann die Tabelle als Ganzes archiviert
werden, ohne den laufenden Lifecycle-Funnel zu beruehren. Eine gemeinsame
Tabelle haette das Aufraeumen verkompliziert.

UNIQUE(org_id, milestone) macht den Cron-Lauf idempotent: derselbe Milestone
wird nie zweimal pro Org versendet (auch nicht bei Stuendlich-Cron, der die
Service-Logik mehrfach an einem Tag aufruft).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MdFunnelSend(Base):
    __tablename__ = "md_funnel_sends"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    org_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    # Milestone-Tag im Funnel: "T-30" | "T-14" | "T-7" | "T-1"
    milestone: Mapped[str] = mapped_column(String(8), nullable=False)
    sent_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        UniqueConstraint("org_id", "milestone", name="uq_md_funnel_org_milestone"),
    )
