"""import_batches + import_items — Dokument-First-Import (Issue #252).

Revision ID: 0048
Revises: 0047
Create Date: 2026-06-01 16:00:00.000000

Hintergrund
-----------
QMBs schleppen wachsende Mengen historischer QM-Dokumente in unser System.
Ein Massenupload (ZIP/PDF/DOCX) wird in zwei Tabellen erfasst:

1. ``import_batches`` haelt Pro-Upload-Status + Counter fuer das Frontend-
   Polling (laufend/fertig/fehler, file_count, classified_count,
   confirmed_count).
2. ``import_items`` haelt pro Dokument den KI-Vorschlag (Atlas-Pflicht-ID,
   Confidence, Reasoning) und den Bestaetigungs-Status. Nach Bestaetigen
   wird ``dokument_id`` auf den erzeugten ``Document``-Row gesetzt.

Tenant-Isolation
----------------
``org_id`` ist ausschliesslich auf ``import_batches`` — ImportItems erben
die Tenant-Bindung ueber den ``batch_id``-FK. Alle API-Queries joinen
beim Zugriff auf Items gegen ``import_batches.org_id == ctx.org_id``.

Revisions-Kette
---------------
0046 → 0047 → 0048 → 0049 (Welle-5 parallel, sequentiell linearisiert).
Wenn 0047 noch nicht existiert (Race im Parallel-Worktree), wuerde ein
``alembic upgrade head`` hier auf den fehlenden Vorgaenger laufen — das ist
gewollt, der Heads-Check im Boot faengt das Problem ab.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0048'
down_revision: Union[str, None] = '0047'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'import_batches',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('org_id', sa.Integer(), nullable=False),
        sa.Column(
            'status', sa.String(length=16),
            nullable=False, server_default='laufend',
        ),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column(
            'file_count', sa.Integer(),
            nullable=False, server_default='0',
        ),
        sa.Column(
            'classified_count', sa.Integer(),
            nullable=False, server_default='0',
        ),
        sa.Column(
            'confirmed_count', sa.Integer(),
            nullable=False, server_default='0',
        ),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ['org_id'], ['organizations.id'], ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['created_by'], ['users.id'], ondelete='SET NULL',
        ),
        sa.CheckConstraint(
            "status IN ('laufend','fertig','fehler')",
            name='ck_import_batch_status',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_import_batches_id', 'import_batches', ['id'],
    )
    op.create_index(
        'ix_import_batches_org_id', 'import_batches', ['org_id'],
    )
    op.create_index(
        'ix_import_batches_org_created', 'import_batches',
        ['org_id', 'created_at'],
    )

    op.create_table(
        'import_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('batch_id', sa.Integer(), nullable=False),
        sa.Column('dateiname', sa.String(length=512), nullable=False),
        sa.Column('storage_key', sa.String(length=512), nullable=True),
        sa.Column('content_type', sa.String(length=120), nullable=True),
        sa.Column(
            'size_bytes', sa.Integer(),
            nullable=False, server_default='0',
        ),
        sa.Column(
            'vorgeschlagene_pflicht_id',
            sa.String(length=120), nullable=True,
        ),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('reasoning', sa.Text(), nullable=True),
        sa.Column(
            'status', sa.String(length=16),
            nullable=False, server_default='vorschlag',
        ),
        sa.Column('dokument_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ['batch_id'], ['import_batches.id'], ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['dokument_id'], ['documents.id'], ondelete='SET NULL',
        ),
        sa.CheckConstraint(
            "status IN ('vorschlag','bestaetigt','abgelehnt')",
            name='ck_import_item_status',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_import_items_id', 'import_items', ['id'],
    )
    op.create_index(
        'ix_import_items_batch_id', 'import_items', ['batch_id'],
    )
    op.create_index(
        'ix_import_items_batch_status', 'import_items',
        ['batch_id', 'status'],
    )


def downgrade() -> None:
    op.drop_index('ix_import_items_batch_status', table_name='import_items')
    op.drop_index('ix_import_items_batch_id', table_name='import_items')
    op.drop_index('ix_import_items_id', table_name='import_items')
    op.drop_table('import_items')

    op.drop_index('ix_import_batches_org_created', table_name='import_batches')
    op.drop_index('ix_import_batches_org_id', table_name='import_batches')
    op.drop_index('ix_import_batches_id', table_name='import_batches')
    op.drop_table('import_batches')
