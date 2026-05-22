"""Personalstamm: staff_members

Revision ID: 0014
Revises: 0013
Create Date: 2026-05-22 22:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0014'
down_revision: Union[str, None] = '0013'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'staff_members',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('org_id', sa.Integer(), sa.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('first_name', sa.String(length=120), nullable=False),
        sa.Column('last_name', sa.String(length=120), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('phone', sa.String(length=32), nullable=True),
        sa.Column('functions', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('primary_qualification', sa.String(length=255), nullable=True),
        sa.Column('qualification_date', sa.Date(), nullable=True),
        sa.Column('weiterbildung_ue', sa.Integer(), nullable=True),
        sa.Column('additional_qualifications', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('training_history', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('employment_date', sa.Date(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
    )
    op.create_index('ix_staff_members_org_id', 'staff_members', ['org_id'])


def downgrade() -> None:
    op.drop_index('ix_staff_members_org_id', table_name='staff_members')
    op.drop_table('staff_members')
