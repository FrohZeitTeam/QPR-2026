"""org funktionstraeger and versorgungsprofil fields

Revision ID: 0007
Revises: 0006
Create Date: 2026-05-22 11:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0007'
down_revision: Union[str, None] = '0006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('organizations', sa.Column('traeger_name', sa.String(length=255), nullable=True))
    op.add_column('organizations', sa.Column('leitung_mobil', sa.String(length=50), nullable=True))
    op.add_column('organizations', sa.Column('stellv_leitung_name', sa.String(length=255), nullable=True))
    op.add_column('organizations', sa.Column('stellv_leitung_qualifikation', sa.String(length=255), nullable=True))
    op.add_column('organizations', sa.Column('hygiene_beauftragter', sa.String(length=255), nullable=True))
    op.add_column('organizations', sa.Column('qmb_name', sa.String(length=255), nullable=True))
    op.add_column('organizations', sa.Column('versorgungsgebiet', sa.String(length=500), nullable=True))
    op.add_column('organizations', sa.Column('leistungsspektrum', sa.String(length=1000), nullable=True))
    op.add_column('organizations', sa.Column('pflegesoftware', sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column('organizations', 'pflegesoftware')
    op.drop_column('organizations', 'leistungsspektrum')
    op.drop_column('organizations', 'versorgungsgebiet')
    op.drop_column('organizations', 'qmb_name')
    op.drop_column('organizations', 'hygiene_beauftragter')
    op.drop_column('organizations', 'stellv_leitung_qualifikation')
    op.drop_column('organizations', 'stellv_leitung_name')
    op.drop_column('organizations', 'leitung_mobil')
    op.drop_column('organizations', 'traeger_name')
