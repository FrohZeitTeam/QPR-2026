"""voice_memos — Sprachnotizen mit Whisper-Transkript (Issue #274).

Revision ID: 0044
Revises: 0043
Create Date: 2026-06-01 14:00:00.000000

Hintergrund
-----------
Inhaber/QMB wollen im Pflicht-Drawer eine kurze Sprachnotiz aufnehmen
("Heute MD-Vorbesprechung gemacht, Hygienestandards noch offen"), die per
Whisper transkribiert und als Protokoll-Notiz an die Pflicht angehaengt
wird. Die Tabelle haelt das Transkript dauerhaft (Audit-Spur) — der
Audio-Blob ist optional, weil im MVP nur das Transkript persistiert wird.

Tenant-Isolation
----------------
``org_id`` ist FK auf ``organizations`` mit ``ON DELETE CASCADE``; im
API-Layer wird ``org_id`` ausschliesslich aus ``ctx.org_id`` (Cookie-
Session) gelesen, nie aus dem Body. ``pflicht_id`` ist Atlas-String (kein
FK — Atlas lebt nicht in der DB).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0044'
down_revision: Union[str, None] = '0043'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'voice_memos',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'org_id',
            sa.Integer(),
            sa.ForeignKey('organizations.id', ondelete='CASCADE'),
            nullable=False,
        ),
        sa.Column('pflicht_id', sa.String(length=120), nullable=False),
        sa.Column('transcript', sa.Text(), nullable=False, server_default=''),
        sa.Column('audio_path', sa.String(length=512), nullable=True),
        sa.Column(
            'created_by',
            sa.Integer(),
            sa.ForeignKey('users.id', ondelete='SET NULL'),
            nullable=True,
        ),
        sa.Column(
            'created_at',
            sa.DateTime(),
            nullable=False,
            server_default=sa.text('CURRENT_TIMESTAMP'),
        ),
    )
    op.create_index('ix_voice_memos_org_id', 'voice_memos', ['org_id'])
    op.create_index(
        'ix_voice_memos_org_pflicht',
        'voice_memos',
        ['org_id', 'pflicht_id'],
    )


def downgrade() -> None:
    op.drop_index('ix_voice_memos_org_pflicht', table_name='voice_memos')
    op.drop_index('ix_voice_memos_org_id', table_name='voice_memos')
    op.drop_table('voice_memos')
