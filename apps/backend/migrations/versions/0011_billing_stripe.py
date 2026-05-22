"""Billing: Stripe-Felder an der Organisation

Revision ID: 0011
Revises: 0010
Create Date: 2026-05-22 19:00:00.000000

Additive Migration: stripe_customer_id / stripe_subscription_id /
subscription_status / current_period_end / commitment_until.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0011'
down_revision: Union[str, None] = '0010'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('organizations', sa.Column('stripe_customer_id', sa.String(length=64), nullable=True))
    op.add_column('organizations', sa.Column('stripe_subscription_id', sa.String(length=64), nullable=True))
    op.add_column('organizations', sa.Column('subscription_status', sa.String(length=32), nullable=True))
    op.add_column('organizations', sa.Column('current_period_end', sa.DateTime(), nullable=True))
    op.add_column('organizations', sa.Column('commitment_until', sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column('organizations', 'commitment_until')
    op.drop_column('organizations', 'current_period_end')
    op.drop_column('organizations', 'subscription_status')
    op.drop_column('organizations', 'stripe_subscription_id')
    op.drop_column('organizations', 'stripe_customer_id')
