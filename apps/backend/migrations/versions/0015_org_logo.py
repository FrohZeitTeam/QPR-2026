"""Organisations-Logo (Data-URL) für generierte PDFs

Revision ID: 0015
Revises: 0014
Create Date: 2026-05-23 16:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0015'
down_revision: Union[str, None] = '0014'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('organizations', sa.Column('logo_data_url', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('organizations', 'logo_data_url')
