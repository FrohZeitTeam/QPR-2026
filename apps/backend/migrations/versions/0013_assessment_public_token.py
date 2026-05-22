"""Readiness-Assessment: nicht erratbares public_token für URLs

Revision ID: 0013
Revises: 0012
Create Date: 2026-05-22 20:30:00.000000
"""
from typing import Sequence, Union
from uuid import uuid4

from alembic import op
import sqlalchemy as sa


revision: str = '0013'
down_revision: Union[str, None] = '0012'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1) Spalte zunächst nullable hinzufügen
    op.add_column('readiness_assessments', sa.Column('public_token', sa.String(length=32), nullable=True))
    # 2) Bestehende Zeilen mit Tokens füllen
    bind = op.get_bind()
    rows = bind.execute(sa.text("SELECT id FROM readiness_assessments WHERE public_token IS NULL")).fetchall()
    for (rid,) in rows:
        bind.execute(
            sa.text("UPDATE readiness_assessments SET public_token = :tok WHERE id = :id"),
            {"tok": uuid4().hex, "id": rid},
        )
    # 3) Unique-Index (SQLite kann Spalte nicht nachträglich NOT NULL setzen — Modell-
    #    Default greift beim Anlegen; Eindeutigkeit über Index sichergestellt).
    op.create_index('ix_readiness_assessments_public_token', 'readiness_assessments', ['public_token'], unique=True)
    if bind.dialect.name != "sqlite":
        op.alter_column('readiness_assessments', 'public_token', nullable=False)


def downgrade() -> None:
    op.drop_index('ix_readiness_assessments_public_token', table_name='readiness_assessments')
    op.drop_column('readiness_assessments', 'public_token')
