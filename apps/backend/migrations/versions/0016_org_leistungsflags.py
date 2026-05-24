"""Org-Leistungsflags: offers_aki / offers_phkp (Spezialaspekte ein-/ausblenden)

Revision ID: 0016
Revises: 0015
Create Date: 2026-05-24 12:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0016'
down_revision: Union[str, None] = '0015'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('organizations', sa.Column('offers_aki', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('organizations', sa.Column('offers_phkp', sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    op.drop_column('organizations', 'offers_phkp')
    op.drop_column('organizations', 'offers_aki')
