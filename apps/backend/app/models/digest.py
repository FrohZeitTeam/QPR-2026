"""Digest-/Routine-Modelle (P5).

DigestSubscription  — Opt-in/Opt-out je Org und Digest-Typ.
DigestLog           — Versand-Log + Idempotenz-Anker.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

# Erlaubte digest_kind-Werte
DIGEST_KINDS = frozenset({
    "weekly_overview",
    "training_guard",
    "event_routine_weekly",
    "event_routine_monthly",
})


class DigestSubscription(Base):
    """Abonnement-Einstellungen je Org und Digest-Typ."""

    __tablename__ = "digest_subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # 'weekly_overview' | 'training_guard' | 'event_routine_weekly'
    # | 'event_routine_monthly'
    digest_kind: Mapped[str] = mapped_column(String(40), nullable=False)
    # Default: aktiviert (opt-out-Modell)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # 0=Mo..6=So; None → Default je Job (Montag = 0)
    weekday: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # CSV der Rollen, z.B. 'inhaber,qmb'; leer → Fallback Inhaber
    recipients_role: Mapped[str] = mapped_column(
        String(40), default="inhaber,qmb", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        UniqueConstraint("org_id", "digest_kind", name="uq_digest_org_kind"),
    )


class DigestLog(Base):
    """Versand-Log + Idempotenz-Anker (UNIQUE org+kind+period_key)."""

    __tablename__ = "digest_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    digest_kind: Mapped[str] = mapped_column(String(40), nullable=False)
    # 'YYYY-Www' (ISO-Woche) oder 'YYYY-MM' (Monat)
    period_key: Mapped[str] = mapped_column(String(16), nullable=False)
    # Tatsächlich adressierte Empfänger (CSV, Audit/Nachvollzug)
    recipients: Mapped[str | None] = mapped_column(String(512), nullable=True)
    # Zeilen im Digest (0 = "alles grün" / kein Treffer)
    item_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # True = SMTP-OK; False = nur geloggt (kein SMTP)
    delivered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "org_id", "digest_kind", "period_key", name="uq_digestlog_org_kind_period"
        ),
    )
