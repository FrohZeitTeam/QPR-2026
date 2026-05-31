"""mappe_snapshots — Snapshot-Export der Pruefungsmappe (Issue #272).

Revision ID: 0042
Revises: 0039
Create Date: 2026-06-01 12:00:00.000000

Hintergrund
-----------
Inhaber wollen den aktuellen Stand der Mappe (PDFs + Manifest) als ZIP
einfrieren — z.B. vor einer MD-Pruefung oder zum jaehrlichen Cut-Off.
Pro Org max. 10 Snapshots; aelteste werden im Service-Layer automatisch
geloescht.

Tenant-Isolation
----------------
``org_id`` wird im API-Layer aus ``ctx.org_id`` gesetzt, niemals aus dem
Request-Body. Der ``zip_path`` liegt unter
``app/static/snapshots/{org_id}/{snapshot_id}.zip`` und wird vom Service
konstruiert.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0042'
down_revision: Union[str, None] = '0041'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'mappe_snapshots',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('org_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('label', sa.String(length=120), nullable=True),
        sa.Column('zip_path', sa.String(length=512), nullable=False),
        sa.Column('size_bytes', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('item_count', sa.Integer(), nullable=False, server_default='0'),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_mappe_snapshots_id', 'mappe_snapshots', ['id'])
    op.create_index('ix_mappe_snapshots_org_id', 'mappe_snapshots', ['org_id'])


def downgrade() -> None:
    op.drop_index('ix_mappe_snapshots_org_id', table_name='mappe_snapshots')
    op.drop_index('ix_mappe_snapshots_id', table_name='mappe_snapshots')
    op.drop_table('mappe_snapshots')
