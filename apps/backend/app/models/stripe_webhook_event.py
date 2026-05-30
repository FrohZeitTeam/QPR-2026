"""Stripe-Webhook-Idempotenz.

Stripe liefert Events bei Netzwerk-Hängern / 5xx mehrfach. Ohne Idempotenz
würden wir bei einem Replay z. B. ``commitment_until`` neu setzen oder einen
deaktivierten Tarif erneut aktivieren. Wir protokollieren daher jedes
verifizierte Event mit seiner Stripe-event_id (UNIQUE) und brechen die
Verarbeitung beim zweiten Eintreffen früh ab.
"""

from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class StripeWebhookEvent(Base):
    __tablename__ = "stripe_webhook_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Stripe-Event-ID (z. B. "evt_1Nx...") — UNIQUE garantiert die Idempotenz
    # auch bei Race-Conditions (zweites INSERT scheitert mit IntegrityError).
    event_id: Mapped[str] = mapped_column(
        String(128), unique=True, index=True, nullable=False
    )

    event_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)

    received_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    # processed_at wird erst nach erfolgreichem handle_event gesetzt. Bleibt
    # NULL bei Crash → Re-Delivery kann den Eintrag finden und erneut versuchen.
    processed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Optionaler SHA-256 des Raw-Payloads — hilft beim Debugging, falls Stripe
    # zwei verschiedene Payloads unter derselben event_id schickt (sollte nicht
    # passieren, aber wir wollen es bemerken).
    payload_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
