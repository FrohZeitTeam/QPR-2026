"""mappe_items — sortierbare Mappen-Editor-Items mit order_index (Issue #269).

Revision ID: 0040
Revises: 0039
Create Date: 2026-06-01 12:00:00.000000

Hintergrund
-----------
Der Mappen-Editor erlaubt Inhabern/Q&MB, eigene Items per Drag-and-Drop in
eine gewuenschte Reihenfolge zu bringen. Die Tabelle wird hier neu angelegt
— es gibt keine produktiven Vorgaengerdaten, weshalb der zweistufige
Backfill ("NULL erlaubt → Backfill → NOT NULL") in dieser Anlegungs-
Migration auf einen einfachen NOT-NULL-Default kollabiert.

Sollte spaeter eine bestehende ``mappe_items``-Tabelle ohne ``order_index``
hinzukommen, ist der zweistufige Pfad im Repository ``reorder()`` weiter
deckungsgleich abbildbar.

Tenant-Isolation
----------------
``org_id`` ist FK auf ``organizations`` mit ``ON DELETE CASCADE``; im
API-Layer wird ``org_id`` ausschliesslich aus ``ctx.org_id`` (Cookie-
Session) gelesen, nie aus dem Body.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0040'
down_revision: Union[str, Sequence[str], None] = '0039'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'mappe_items',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'org_id',
            sa.Integer(),
            sa.ForeignKey('organizations.id', ondelete='CASCADE'),
            nullable=False,
        ),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column(
            'content_html',
            sa.Text(),
            nullable=False,
            server_default='',
        ),
        # NOT NULL mit Default 0 — neu angelegte Tabelle, daher kein
        # separater Backfill-Schritt noetig. Der Service setzt beim Insert
        # explizit den naechsthoeheren Wert pro Org.
        sa.Column(
            'order_index',
            sa.Integer(),
            nullable=False,
            server_default='0',
        ),
        sa.Column(
            'created_at',
            sa.DateTime(),
            nullable=False,
            server_default=sa.text('CURRENT_TIMESTAMP'),
        ),
        sa.Column(
            'updated_at',
            sa.DateTime(),
            nullable=False,
            server_default=sa.text('CURRENT_TIMESTAMP'),
        ),
    )
    op.create_index(
        'ix_mappe_items_org_id',
        'mappe_items',
        ['org_id'],
    )
    op.create_index(
        'ix_mappe_items_org_order',
        'mappe_items',
        ['org_id', 'order_index'],
    )


def downgrade() -> None:
    op.drop_index('ix_mappe_items_org_order', table_name='mappe_items')
    op.drop_index('ix_mappe_items_org_id', table_name='mappe_items')
    op.drop_table('mappe_items')
