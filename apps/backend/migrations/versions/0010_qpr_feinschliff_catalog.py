"""QPR-Feinschliff: Bewertungstyp am Aspekt + Antwort-Status erweitern

Revision ID: 0010
Revises: 0009
Create Date: 2026-05-22 14:00:00.000000

Additive Migration (Alt-Assessments bleiben gültig):
- checklist_aspects: bewertungstyp / auftragsabhaengig / filter_hinweis
- readiness_answers: negative_folgen + erweiterter Status-CHECK (nur non-sqlite)
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0010'
down_revision: Union[str, None] = '0009'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_NEW_ANSWER_STATUS = (
    "status IN ('erfuellt','teilweise','offen','nicht_zutreffend',"
    "'A','B','C','D','entfaellt','ja','nein','tnz')"
)


def upgrade() -> None:
    op.add_column('checklist_aspects', sa.Column('bewertungstyp', sa.String(length=10), nullable=False, server_default='ABCD'))
    op.add_column('checklist_aspects', sa.Column('auftragsabhaengig', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('checklist_aspects', sa.Column('filter_hinweis', sa.String(length=300), nullable=True))
    op.add_column('readiness_answers', sa.Column('negative_folgen', sa.Boolean(), nullable=True))

    # Status-CHECK additiv erweitern — SQLite kann kein Constraint-ALTER (Modell-CHECK
    # greift dort via create_all). Auf Postgres o. Ä. neu setzen.
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        op.drop_constraint('ck_readiness_answer_status', 'readiness_answers', type_='check')
        op.create_check_constraint('ck_readiness_answer_status', 'readiness_answers', _NEW_ANSWER_STATUS)


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        op.drop_constraint('ck_readiness_answer_status', 'readiness_answers', type_='check')
        op.create_check_constraint(
            'ck_readiness_answer_status', 'readiness_answers',
            "status IN ('erfuellt','teilweise','offen','nicht_zutreffend')",
        )
    op.drop_column('readiness_answers', 'negative_folgen')
    op.drop_column('checklist_aspects', 'filter_hinweis')
    op.drop_column('checklist_aspects', 'auftragsabhaengig')
    op.drop_column('checklist_aspects', 'bewertungstyp')
