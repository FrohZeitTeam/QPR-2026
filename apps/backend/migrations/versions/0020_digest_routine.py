"""Digest-/Routine-Fundament: digest_subscriptions + digest_log (P5)

Zwei neue Tabellen für das Routine-/Digest-Fundament (Projekt P5). Beide additiv —
keine Bestandstabelle wird verändert.

  digest_subscriptions  — Opt-in/Opt-out je Org und Digest-Typ (Granularität pro Kind)
  digest_log            — Versand-Log + Idempotenz-Anker (UNIQUE org+kind+period_key)

Revision ID: 0020
Revises: 0019
Create Date: 2026-05-25 05:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0020'
down_revision: Union[str, None] = '0019'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── digest_subscriptions ────────────────────────────────────────────────────
    op.create_table(
        'digest_subscriptions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'org_id',
            sa.Integer(),
            sa.ForeignKey('organizations.id', ondelete='CASCADE'),
            nullable=False,
        ),
        # 'weekly_overview' | 'training_guard' | 'event_routine_weekly'
        # | 'event_routine_monthly'
        sa.Column('digest_kind', sa.String(length=40), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.true()),
        # 0=Mo..6=So; null → Default je Job (Montag)
        sa.Column('weekday', sa.Integer(), nullable=True),
        # CSV der Rollen; leer → Fallback Inhaber
        sa.Column(
            'recipients_role',
            sa.String(length=40),
            nullable=False,
            server_default='inhaber,qmb',
        ),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('org_id', 'digest_kind', name='uq_digest_org_kind'),
    )
    op.create_index('ix_digest_subscriptions_org_id', 'digest_subscriptions', ['org_id'])

    # ── digest_log ──────────────────────────────────────────────────────────────
    op.create_table(
        'digest_log',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'org_id',
            sa.Integer(),
            sa.ForeignKey('organizations.id', ondelete='CASCADE'),
            nullable=False,
        ),
        sa.Column('digest_kind', sa.String(length=40), nullable=False),
        # 'YYYY-Www' (ISO-Woche) oder 'YYYY-MM' (Monat)
        sa.Column('period_key', sa.String(length=16), nullable=False),
        # Tatsächlich adressierte Empfänger (CSV, Audit/Nachvollzug)
        sa.Column('recipients', sa.String(length=512), nullable=True),
        # Zeilen im Digest (0 = "alles grün")
        sa.Column('item_count', sa.Integer(), nullable=False, server_default='0'),
        # True = SMTP-OK; False = nur geloggt (kein SMTP)
        sa.Column('delivered', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('sent_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('org_id', 'digest_kind', 'period_key', name='uq_digestlog_org_kind_period'),
    )
    op.create_index('ix_digest_log_org_id', 'digest_log', ['org_id'])


def downgrade() -> None:
    op.drop_index('ix_digest_log_org_id', table_name='digest_log')
    op.drop_table('digest_log')
    op.drop_index('ix_digest_subscriptions_org_id', table_name='digest_subscriptions')
    op.drop_table('digest_subscriptions')
