"""atlas_updates + org_update_notifications — Push neue Pflichten (Issue #276).

Revision ID: 0046
Revises: 0045
Create Date: 2026-06-01 14:00:00.000000

Hintergrund
-----------
Wenn qm-research neue Pflichten in den Atlas einfuegt (neuer Snapshot-Commit
mit zusaetzlichen ``pflicht_ids``), sollen alle Orgs dies sofort sehen — ohne
manuelles Re-Onboarding. Pro Atlas-Reload werden die neuen IDs gespeichert
(``atlas_updates``); pro Org wird eine ungelesene Benachrichtigung
(``org_update_notifications``) erzeugt.

Konzept
-------
1. ``atlas_updates`` haelt einen Eintrag PRO Atlas-Version, in der neue
   Pflichten aufgetaucht sind. ``atlas_version`` ist der qm-research-
   Commit-SHA (string).
2. ``org_update_notifications`` verknuepft jede Org mit jedem Update —
   ``gelesen`` ist per-Org pro Update.

Tenant-Isolation
----------------
``org_id`` ist in ``org_update_notifications`` nicht-null und wird im
API-Layer ausschliesslich aus ``ctx.org_id`` gelesen (nie aus dem Request).
Beim Mark-Gelesen-Endpoint wird zusaetzlich gegen ``org_id`` gefiltert,
damit fremde Notifications nicht manipuliert werden koennen.

Revisions-Kette
---------------
Linear: 0042 → 0043 → 0044 → 0045 → 0046. Welle-4 hatte ursprünglich 0042
als Down-Revision je Parallel-Issue gewählt — das führt zu vier Heads und
bricht ``alembic upgrade head``. Wurde nachträglich linearisiert.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0046'
down_revision: Union[str, None] = '0045'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'atlas_updates',
        sa.Column('id', sa.Integer(), nullable=False),
        # qm-research-Commit-SHA (kurz oder lang, max 64).
        sa.Column('atlas_version', sa.String(length=64), nullable=False),
        # Liste der neu hinzugefuegten pflicht_ids (JSON-Array von Strings).
        sa.Column('neu_hinzugefuegt', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('atlas_version', name='uq_atlas_updates_version'),
    )
    op.create_index('ix_atlas_updates_id', 'atlas_updates', ['id'])
    op.create_index(
        'ix_atlas_updates_created_at', 'atlas_updates', ['created_at'],
    )

    op.create_table(
        'org_update_notifications',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('org_id', sa.Integer(), nullable=False),
        sa.Column('atlas_update_id', sa.Integer(), nullable=False),
        sa.Column(
            'gelesen', sa.Boolean(),
            nullable=False, server_default=sa.text('0'),
        ),
        sa.Column('gelesen_am', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ['org_id'], ['organizations.id'], ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['atlas_update_id'], ['atlas_updates.id'], ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'org_id', 'atlas_update_id', name='uq_org_update_notification',
        ),
    )
    op.create_index(
        'ix_org_update_notifications_id', 'org_update_notifications', ['id'],
    )
    op.create_index(
        'ix_org_update_notifications_org_id',
        'org_update_notifications', ['org_id'],
    )
    op.create_index(
        'ix_org_update_notifications_atlas_update_id',
        'org_update_notifications', ['atlas_update_id'],
    )


def downgrade() -> None:
    op.drop_index(
        'ix_org_update_notifications_atlas_update_id',
        table_name='org_update_notifications',
    )
    op.drop_index(
        'ix_org_update_notifications_org_id',
        table_name='org_update_notifications',
    )
    op.drop_index(
        'ix_org_update_notifications_id',
        table_name='org_update_notifications',
    )
    op.drop_table('org_update_notifications')

    op.drop_index('ix_atlas_updates_created_at', table_name='atlas_updates')
    op.drop_index('ix_atlas_updates_id', table_name='atlas_updates')
    op.drop_table('atlas_updates')
