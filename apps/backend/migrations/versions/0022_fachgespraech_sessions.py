"""KI-Fachgespräch-Simulator (Projekt P8): fachgespraech_sessions + fachgespraech_turns

Zwei neue tenant-scoped Tabellen für das dialogbasierte Prüfungs-Sparring. Beide
additiv — keine Bestandstabelle wird verändert.

  fachgespraech_sessions  — Übungs-Session je QB + Modus, mit eingefrorenem RAG-Kontext.
  fachgespraech_turns     — Frage/Antwort/Bewertung-Schritte (Übungs-Indikator, KEIN
                            Readiness-Signal; keine Klarnamen versorgter Personen).

Revision ID: 0022
Revises: 0021
Create Date: 2026-05-25 14:00:00.000000

Hinweis: revidiert 0021 (Projekt P3 läuft parallel auf 0021). Falls 0021 zur
Build-Zeit noch nicht existiert, ist das ok — beide Migrationen werden beim
Merge zusammengeführt.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0022'
down_revision: Union[str, None] = '0021'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── fachgespraech_sessions ──────────────────────────────────────────────────
    op.create_table(
        'fachgespraech_sessions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'org_id',
            sa.Integer(),
            sa.ForeignKey('organizations.id', ondelete='CASCADE'),
            nullable=False,
        ),
        sa.Column(
            'created_by_user_id',
            sa.Integer(),
            sa.ForeignKey('users.id', ondelete='SET NULL'),
            nullable=True,
        ),
        sa.Column('pruefteil', sa.String(length=4), nullable=False),
        sa.Column('qb_key', sa.String(length=8), nullable=False),
        sa.Column('mode', sa.String(length=16), nullable=False, server_default='standard'),
        sa.Column('status', sa.String(length=16), nullable=False, server_default='laufend'),
        sa.Column('facts_snapshot', sa.JSON(), nullable=True),
        sa.Column('summary_json', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('closed_at', sa.DateTime(), nullable=True),
        sa.CheckConstraint("pruefteil IN ('1a','1b')", name='ck_fg_session_pruefteil'),
        sa.CheckConstraint(
            "qb_key IN ('QB1','QB2','QB3','QB4','QB5')", name='ck_fg_session_qb_key'
        ),
        sa.CheckConstraint(
            "mode IN ('einfach','standard','streng')", name='ck_fg_session_mode'
        ),
        sa.CheckConstraint(
            "status IN ('laufend','abgeschlossen','abgebrochen')",
            name='ck_fg_session_status',
        ),
    )
    op.create_index('ix_fachgespraech_sessions_org_id', 'fachgespraech_sessions', ['org_id'])
    op.create_index(
        'ix_fg_sessions_org_status', 'fachgespraech_sessions', ['org_id', 'status']
    )

    # ── fachgespraech_turns ─────────────────────────────────────────────────────
    op.create_table(
        'fachgespraech_turns',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'session_id',
            sa.Integer(),
            sa.ForeignKey('fachgespraech_sessions.id', ondelete='CASCADE'),
            nullable=False,
        ),
        sa.Column('seq', sa.Integer(), nullable=False),
        sa.Column('item_code', sa.String(length=24), nullable=True),
        sa.Column('frage', sa.Text(), nullable=False),
        sa.Column('antwort', sa.Text(), nullable=True),
        sa.Column('bewertung', sa.String(length=10), nullable=True),
        sa.Column('feedback', sa.Text(), nullable=True),
        sa.Column('feedback_json', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('session_id', 'seq', name='uq_fg_turn_session_seq'),
        sa.CheckConstraint(
            "bewertung IS NULL OR bewertung IN "
            "('A','B','C','D','binaer_ja','binaer_nein','freitext','offen')",
            name='ck_fg_turn_bewertung',
        ),
    )
    op.create_index('ix_fachgespraech_turns_session_id', 'fachgespraech_turns', ['session_id'])


def downgrade() -> None:
    op.drop_index('ix_fachgespraech_turns_session_id', table_name='fachgespraech_turns')
    op.drop_table('fachgespraech_turns')
    op.drop_index('ix_fg_sessions_org_status', table_name='fachgespraech_sessions')
    op.drop_index('ix_fachgespraech_sessions_org_id', table_name='fachgespraech_sessions')
    op.drop_table('fachgespraech_sessions')
