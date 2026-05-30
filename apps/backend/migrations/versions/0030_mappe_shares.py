"""1-Klick-Mappe an MD: signierter 7-Tage-Download-Link (Issue #231).

Revision ID: 0030
Revises: 0029
Create Date: 2026-05-30 15:00:00.000000

Hintergrund
-----------
Heute lädt der Inhaber die Mappe als ZIP runter und sendet sie selbst per
Mail an den Medizinischen Dienst — ein bremsender Bruch im Pre-Audit-Flow.
Mit dieser Tabelle erhält ein autorisierter Empfänger einen signierten
URL-Token (``secrets.token_urlsafe(48)``, 7 Tage gültig). Beim Aufruf des
Public-Endpoints wird das Token geprüft und das aktuelle Mappen-ZIP
ausgeliefert. Jeder Download zählt hoch — das gibt dem Inhaber das Signal
„Der MD hat den Link geöffnet" ohne dass der Inhaber dem Empfänger nochmal
hinterhertelefonieren muss.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0030'
down_revision: Union[str, None] = '0029'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'mappe_shares',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('org_id', sa.Integer(), nullable=False),
        sa.Column('recipient_email', sa.String(length=255), nullable=False),
        sa.Column('signed_token', sa.String(length=128), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('downloaded_at_first', sa.DateTime(), nullable=True),
        sa.Column('downloaded_at_last', sa.DateTime(), nullable=True),
        sa.Column(
            'download_count', sa.Integer(),
            nullable=False, server_default='0',
        ),
        sa.Column('revoked_at', sa.DateTime(), nullable=True),
        sa.Column('created_by_user_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_mappe_shares_id', 'mappe_shares', ['id'])
    op.create_index('ix_mappe_shares_org_id', 'mappe_shares', ['org_id'])
    op.create_index(
        'ix_mappe_shares_signed_token', 'mappe_shares',
        ['signed_token'], unique=True,
    )


def downgrade() -> None:
    op.drop_index('ix_mappe_shares_signed_token', table_name='mappe_shares')
    op.drop_index('ix_mappe_shares_org_id', table_name='mappe_shares')
    op.drop_index('ix_mappe_shares_id', table_name='mappe_shares')
    op.drop_table('mappe_shares')
