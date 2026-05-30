"""Stripe-Webhook-Idempotenz: Tabelle stripe_webhook_events

Revision ID: 0028
Revises: 0027
Create Date: 2026-05-30 10:00:00.000000

Hintergrund (Issue #224): Ohne diese Tabelle würde ein Stripe-Replay den
Billing-Lifecycle erneut anstoßen — commitment_until würde neu starten und
ein deaktivierter Tarif könnte reaktiviert werden. UNIQUE auf event_id
verhindert das auch bei parallelen Re-Deliveries (zweites INSERT scheitert).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0028'
down_revision: Union[str, None] = '0027'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'stripe_webhook_events',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('event_id', sa.String(length=128), nullable=False),
        sa.Column('event_type', sa.String(length=80), nullable=False),
        sa.Column('received_at', sa.DateTime(), nullable=False),
        sa.Column('processed_at', sa.DateTime(), nullable=True),
        sa.Column('payload_hash', sa.String(length=64), nullable=True),
    )
    op.create_index(
        'ix_stripe_webhook_events_event_id',
        'stripe_webhook_events', ['event_id'], unique=True,
    )
    op.create_index(
        'ix_stripe_webhook_events_event_type',
        'stripe_webhook_events', ['event_type'],
    )


def downgrade() -> None:
    op.drop_index('ix_stripe_webhook_events_event_type', table_name='stripe_webhook_events')
    op.drop_index('ix_stripe_webhook_events_event_id', table_name='stripe_webhook_events')
    op.drop_table('stripe_webhook_events')
