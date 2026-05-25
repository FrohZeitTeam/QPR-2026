"""Google-Login: users.auth_provider + google_sub, password_hash nullable

Revision ID: 0026
Revises: 0025
Create Date: 2026-05-25 21:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0026'
down_revision: Union[str, None] = '0025'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # batch_alter_table: SQLite kann Spalten-Nullability nur per Tabellen-Rebuild
    # ändern; auf Postgres werden daraus normale ALTER-Statements.
    with op.batch_alter_table('users') as batch:
        batch.alter_column('password_hash', existing_type=sa.String(255), nullable=True)
        batch.add_column(
            sa.Column('auth_provider', sa.String(20), nullable=False, server_default='password')
        )
        batch.add_column(sa.Column('google_sub', sa.String(255), nullable=True))
    op.create_index('ix_users_google_sub', 'users', ['google_sub'])


def downgrade() -> None:
    op.drop_index('ix_users_google_sub', table_name='users')
    with op.batch_alter_table('users') as batch:
        batch.drop_column('google_sub')
        batch.drop_column('auth_provider')
        # Bestehende NULL-Passwörter (Google-Nutzer) auf Platzhalter setzen wäre
        # nötig, bevor NOT NULL wieder erzwungen wird — Downgrade hier bewusst
        # tolerant (lässt nullable), da Prod nicht zurückgerollt wird.
        batch.alter_column('password_hash', existing_type=sa.String(255), nullable=True)
