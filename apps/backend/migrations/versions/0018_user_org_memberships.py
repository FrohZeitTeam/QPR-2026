"""Multi-Org-Mitgliedschaften: user_org_memberships (+ Backfill der Heim-Org)

Revision ID: 0018
Revises: 0017
Create Date: 2026-05-25 02:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0018'
down_revision: Union[str, None] = '0017'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'user_org_memberships',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('org_id', sa.Integer(), sa.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=False),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('user_id', 'org_id', name='uq_membership_user_org'),
        sa.CheckConstraint(
            "role IN ('inhaber','qmb','pflegekraft','berater')",
            name='ck_membership_role',
        ),
    )
    op.create_index('ix_user_org_memberships_user_id', 'user_org_memberships', ['user_id'])
    op.create_index('ix_user_org_memberships_org_id', 'user_org_memberships', ['org_id'])

    # Backfill: jeder bestehende (nicht gelöschte) User bekommt seine Heim-Org als
    # primäre Mitgliedschaft (entspricht users.org_id/role) — additiv, ändert nichts
    # am bestehenden Verhalten.
    #
    # Engine-Kompat:
    # - `now()` raw ist Postgres-spezifisch und crasht auf SQLite mit
    #   "no such function: now". Standard-SQL `CURRENT_TIMESTAMP` ist in beiden ok.
    # - `is_primary BOOLEAN` ist in Postgres strikt — Integer-Literal `1` wirft
    #   "is of type boolean but expression is of type integer". SQLite akzeptiert
    #   TRUE-Keyword erst ab 3.23 (2018), darunter braucht es `1`.
    #   Loesung: pro Dialect das passende Literal.
    bind = op.get_bind()
    bool_true = "TRUE" if bind.dialect.name != "sqlite" else "1"
    op.execute(
        f"""
        INSERT INTO user_org_memberships (user_id, org_id, role, is_primary, created_at)
        SELECT id, org_id, role, {bool_true}, CURRENT_TIMESTAMP
        FROM users
        WHERE deleted_at IS NULL
        """
    )


def downgrade() -> None:
    op.drop_index('ix_user_org_memberships_org_id', table_name='user_org_memberships')
    op.drop_index('ix_user_org_memberships_user_id', table_name='user_org_memberships')
    op.drop_table('user_org_memberships')
