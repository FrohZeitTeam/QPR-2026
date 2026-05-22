"""Lifecycle-E-Mail-Funnel: Opt-out + versendete Schritte

Revision ID: 0012
Revises: 0011
Create Date: 2026-05-22 19:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0012'
down_revision: Union[str, None] = '0011'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'organizations',
        sa.Column('lifecycle_opt_out', sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        'email_funnel_sent',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('org_id', sa.Integer(), sa.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('step_key', sa.String(length=40), nullable=False),
        sa.Column('sent_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('org_id', 'step_key', name='uq_funnel_org_step'),
    )
    op.create_index('ix_email_funnel_sent_org_id', 'email_funnel_sent', ['org_id'])


def downgrade() -> None:
    op.drop_index('ix_email_funnel_sent_org_id', table_name='email_funnel_sent')
    op.drop_table('email_funnel_sent')
    op.drop_column('organizations', 'lifecycle_opt_out')
