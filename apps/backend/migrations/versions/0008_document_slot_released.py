"""document slot_key and released_at (Mappen-Soll-Slot-Modell Phase 1)

Revision ID: 0008
Revises: 0007
Create Date: 2026-05-22 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0008'
down_revision: Union[str, None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('documents', sa.Column('slot_key', sa.String(length=64), nullable=True))
    op.add_column('documents', sa.Column('released_at', sa.DateTime(), nullable=True))
    op.create_index('ix_documents_org_slot_key', 'documents', ['org_id', 'slot_key'])
    # Backfill: hochgeladene Bestandsdokumente gelten als freigegeben (wurden bisher
    # implizit als "fertig" behandelt); generierte Entwürfe bleiben released_at = NULL.
    op.execute(
        "UPDATE documents SET released_at = created_at "
        "WHERE generator_template_id IS NULL AND released_at IS NULL"
    )


def downgrade() -> None:
    op.drop_index('ix_documents_org_slot_key', table_name='documents')
    op.drop_column('documents', 'released_at')
    op.drop_column('documents', 'slot_key')
