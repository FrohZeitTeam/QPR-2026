"""RefundRequest — 30-Tage-Geld-zurueck-Garantie (Issue #91).

Audit-faehiger Erstattungs-Antrag: Inhaber stellt im Self-Service einen
Antrag, der Service-Layer prueft die 30-Tage-Frist (siehe
``app/services/refund.py``), Support arbeitet den Antrag manuell ab.

Tenant-Isolation
----------------
``org_id`` ist FK auf ``organizations`` (CASCADE) — der API-Layer liest
``org_id`` IMMER aus ``ctx.org_id`` (Cookie-Session), NIE aus Body/Path/Query.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RefundRequest(Base):
    __tablename__ = "refund_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Stripe-Subscription-ID (sub_...) zum Antrags-Zeitpunkt; kein FK.
    subscription_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )

    requested_by: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    reason: Mapped[str] = mapped_column(Text, nullable=False, default="")

    # offen | bearbeitet | stripe-erstattet | abgelehnt
    status: Mapped[str] = mapped_column(
        String(24), default="offen", nullable=False,
    )

    processed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    processed_by: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('offen','bearbeitet','stripe-erstattet','abgelehnt')",
            name="ck_refund_requests_status",
        ),
        Index("ix_refund_requests_org_id", "org_id"),
        Index("ix_refund_requests_org_status", "org_id", "status"),
    )
