"""KI-Action-Suggestions: Cache-Tabelle für KI-Maßnahmenvorschläge (Issue #228).

Revision ID: 0031
Revises: 0030
Create Date: 2026-05-30 19:00:00.000000

Hintergrund
-----------
``ki_actions_service.suggest_actions_for_gap`` ruft pro Lücke Anthropic auf und
liefert 3 konkrete Maßnahmen. Da identische Lücken sich oft wiederholen (gleiche
Prüfpunkte über Orgs/Standorte hinweg, mehrfache Klicks pro Lücke), würde der
Endpoint ohne Cache schnell teuer und langsam.

Diese Migration legt ``ki_action_suggestions`` an — eine flache Cache-Tabelle
ohne Tenant-Bindung: die ``gap_signature`` enthält nur DSGVO-unkritische
Merkmale (item_code, answer_signal, pruefteil), KEINE org_id und KEINE
personenbezogenen Daten. Damit ist Cross-Tenant-Sharing eines Vorschlags
unkritisch (gleiche regulatorische Lücke → gleicher generischer Vorschlag).

TTL (7 Tage) wird im Service erzwungen — keine DB-Constraint nötig, ein
periodischer Purge ist trivial nachrüstbar.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0031'
down_revision: Union[str, None] = '0030'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'ki_action_suggestions',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        # Stabile Lücken-Signatur (sha256-Hex, 64 Zeichen). UNIQUE → eine Zeile
        # je Lücken-Klasse; Cache-Refresh überschreibt die alte Zeile.
        sa.Column('gap_signature', sa.String(length=64), nullable=False),
        sa.Column('suggestions_json', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index(
        'ix_ki_action_suggestions_gap_signature',
        'ki_action_suggestions',
        ['gap_signature'],
        unique=True,
    )
    op.create_index(
        'ix_ki_action_suggestions_created_at',
        'ki_action_suggestions',
        ['created_at'],
    )


def downgrade() -> None:
    op.drop_index('ix_ki_action_suggestions_created_at', table_name='ki_action_suggestions')
    op.drop_index('ix_ki_action_suggestions_gap_signature', table_name='ki_action_suggestions')
    op.drop_table('ki_action_suggestions')
