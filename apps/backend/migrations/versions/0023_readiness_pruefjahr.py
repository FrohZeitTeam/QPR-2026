"""Readiness-Assessment: pruefjahr für jährliche Versionierung/Verlauf

Revision ID: 0023
Revises: 0022
Create Date: 2026-05-25 14:20:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0023'
down_revision: Union[str, None] = '0022'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1) Spalte zunächst nullable hinzufügen
    op.add_column(
        'readiness_assessments',
        sa.Column('pruefjahr', sa.Integer(), nullable=True),
    )
    # 2) Bestandszeilen aus dem Anlagejahr backfillen (dialekt-bewusst)
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        op.execute(
            "UPDATE readiness_assessments "
            "SET pruefjahr = CAST(strftime('%Y', created_at) AS INTEGER) "
            "WHERE pruefjahr IS NULL"
        )
    else:
        op.execute(
            "UPDATE readiness_assessments "
            "SET pruefjahr = EXTRACT(YEAR FROM created_at)::int "
            "WHERE pruefjahr IS NULL"
        )
    # 3) Composite-Index für die Verlaufs-Query
    op.create_index(
        'ix_readiness_assessments_org_pruefjahr',
        'readiness_assessments',
        ['org_id', 'pruefjahr'],
    )
    # 4) NOT NULL erzwingen (SQLite kann das nicht nachträglich — dort sichert der
    #    Modell-Default beim Anlegen, dass die Spalte stets gefüllt ist).
    if bind.dialect.name != "sqlite":
        op.alter_column('readiness_assessments', 'pruefjahr', nullable=False)


def downgrade() -> None:
    op.drop_index(
        'ix_readiness_assessments_org_pruefjahr',
        table_name='readiness_assessments',
    )
    op.drop_column('readiness_assessments', 'pruefjahr')
