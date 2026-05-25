"""org_facts Provenienz/Begründung + Lookup-Index (P1 facts-Schicht)

Additiv & rückwärtskompatibel (Architektur §0.1, §8.2): erweitert NUR org_facts
um `reason` (menschenlesbare Herkunfts-Begründung, Transparenz §3.3) und
`superseded_by_id` (Vorbereitung leichtgewichtige Historie, bleibt in P1 stets
NULL). Zusätzlich der gezielte Lese-Index `ix_org_facts_org_factkey` für den
Engine-Lookup je (org_id, fact_key). Keine andere Tabelle wird verändert.

Revision ID: 0019
Revises: 0018
Create Date: 2026-05-25 04:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0019'
down_revision: Union[str, None] = '0018'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('org_facts', sa.Column('reason', sa.String(length=300), nullable=True))
    op.add_column('org_facts', sa.Column('superseded_by_id', sa.Integer(), nullable=True))
    # Lese-Pfad der Engine: gezielter Lookup je (org_id, fact_key-Präfix).
    op.create_index('ix_org_facts_org_factkey', 'org_facts', ['org_id', 'fact_key'])


def downgrade() -> None:
    op.drop_index('ix_org_facts_org_factkey', table_name='org_facts')
    op.drop_column('org_facts', 'superseded_by_id')
    op.drop_column('org_facts', 'reason')
