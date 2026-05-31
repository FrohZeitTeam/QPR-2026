"""mitarbeiter_weiterbildungen — Weiterbildungs-Tracker für MA (Issue #275).

Revision ID: 0045
Revises: 0042
Create Date: 2026-06-01 14:30:00.000000

Hintergrund
-----------
Ambulante Pflegedienste müssen jährliche Pflicht-Schulungen ihres Personals
nachweisen (Erste-Hilfe, Hygiene, Brandschutz, Datenschutz). Bislang waren
solche Nachweise nur als JSON-Eintrag in ``staff_members.training_history``
abgelegt — ohne strukturiertes Ablaufdatum, weshalb das Cockpit nicht
zuverlässig auf fällige Auffrischungen alarmieren konnte.

Diese Migration legt eine eigene Tabelle an, in der pro Pflicht-Typ ein Datum
und ein Gültigkeitsende strukturiert hinterlegt sind. Damit kann der
Auto-Pilot bald ablaufende Pflicht-Weiterbildungen sammeln und an QMB/Inhaber
melden.

Tenant-Isolation
----------------
``org_id`` ist nicht-null. Der API-Layer setzt sie immer aus ``ctx.org_id``
(nie aus dem Request-Body). FK auf ``staff_members.id`` ON DELETE CASCADE —
wird die Mitarbeiter:in gelöscht, wandern die Weiterbildungs-Einträge mit.

Hinweis zur Revisions-Kette
---------------------------
Letzter bestehender HEAD ist 0042 (mappe_snapshots). Parallel-Issues belegen
0043/0044. Dieses Skript nutzt 0042 als Down-Revision, um nicht in den Pfad
anderer Agents zu collidieren — sollte beim Merge eine Bereinigung der
Linearität nötig sein, geschieht das im Merge-Commit.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0045'
down_revision: Union[str, None] = '0042'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'mitarbeiter_weiterbildungen',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('org_id', sa.Integer(), nullable=False),
        sa.Column('mitarbeiter_id', sa.Integer(), nullable=False),
        sa.Column('weiterbildungs_typ', sa.String(length=32), nullable=False),
        sa.Column('absolviert_am', sa.Date(), nullable=False),
        sa.Column('gueltig_bis', sa.Date(), nullable=False),
        sa.Column('nachweis_datei_url', sa.String(length=512), nullable=True),
        sa.Column('notiz', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['mitarbeiter_id'], ['staff_members.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_mitarbeiter_weiterbildungen_id', 'mitarbeiter_weiterbildungen', ['id'],
    )
    op.create_index(
        'ix_mitarbeiter_weiterbildungen_org_id', 'mitarbeiter_weiterbildungen', ['org_id'],
    )
    op.create_index(
        'ix_mitarbeiter_weiterbildungen_mitarbeiter_id',
        'mitarbeiter_weiterbildungen', ['mitarbeiter_id'],
    )
    op.create_index(
        'ix_mitarbeiter_weiterbildungen_typ',
        'mitarbeiter_weiterbildungen', ['weiterbildungs_typ'],
    )
    op.create_index(
        'ix_mitarbeiter_weiterbildungen_gueltig_bis',
        'mitarbeiter_weiterbildungen', ['gueltig_bis'],
    )


def downgrade() -> None:
    op.drop_index('ix_mitarbeiter_weiterbildungen_gueltig_bis', table_name='mitarbeiter_weiterbildungen')
    op.drop_index('ix_mitarbeiter_weiterbildungen_typ', table_name='mitarbeiter_weiterbildungen')
    op.drop_index('ix_mitarbeiter_weiterbildungen_mitarbeiter_id', table_name='mitarbeiter_weiterbildungen')
    op.drop_index('ix_mitarbeiter_weiterbildungen_org_id', table_name='mitarbeiter_weiterbildungen')
    op.drop_index('ix_mitarbeiter_weiterbildungen_id', table_name='mitarbeiter_weiterbildungen')
    op.drop_table('mitarbeiter_weiterbildungen')
