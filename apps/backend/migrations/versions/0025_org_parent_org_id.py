"""Mehr-Standort/Träger-Bündel: organizations.parent_org_id (#100)

Revision ID: 0025
Revises: 0024
Create Date: 2026-05-25 19:10:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0025'
down_revision: Union[str, None] = '0024'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('organizations', sa.Column('parent_org_id', sa.Integer(), nullable=True))
    op.create_index('ix_organizations_parent_org_id', 'organizations', ['parent_org_id'])
    # FK self-reference: SQLite kann FKs nicht per ALTER ergänzen → nur auf Postgres.
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        op.create_foreign_key(
            'fk_organizations_parent', 'organizations', 'organizations',
            ['parent_org_id'], ['id'], ondelete='RESTRICT',
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        op.drop_constraint('fk_organizations_parent', 'organizations', type_='foreignkey')
    op.drop_index('ix_organizations_parent_org_id', table_name='organizations')
    op.drop_column('organizations', 'parent_org_id')
