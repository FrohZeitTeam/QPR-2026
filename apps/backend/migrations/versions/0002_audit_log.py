"""audit_logs — append-only mit org_id + Trigger-Härtung

Revision ID: 0002
Revises: 0001
Create Date: 2026-05-21

Analog zu famora Migration 0009, aber mit org_id-Spalte und
umbenennen der Trigger-Funktion auf qpr_audit_log_immutable.
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_PG_FN = """
CREATE OR REPLACE FUNCTION qpr_audit_log_immutable()
RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'audit_logs ist append-only — UPDATE/DELETE verboten'
        USING ERRCODE = 'check_violation';
END;
$$ LANGUAGE plpgsql;
"""

_PG_TRIGGERS = [
    "CREATE TRIGGER audit_log_no_update BEFORE UPDATE ON audit_logs "
    "FOR EACH ROW EXECUTE FUNCTION qpr_audit_log_immutable();",
    "CREATE TRIGGER audit_log_no_delete BEFORE DELETE ON audit_logs "
    "FOR EACH ROW EXECUTE FUNCTION qpr_audit_log_immutable();",
]

_SQLITE_TRIGGERS = [
    "CREATE TRIGGER IF NOT EXISTS audit_log_no_update BEFORE UPDATE ON audit_logs "
    "BEGIN SELECT RAISE(ABORT, 'audit_logs ist append-only'); END;",
    "CREATE TRIGGER IF NOT EXISTS audit_log_no_delete BEFORE DELETE ON audit_logs "
    "BEGIN SELECT RAISE(ABORT, 'audit_logs ist append-only'); END;",
]


def upgrade() -> None:
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("org_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("entity_type", sa.String(60), nullable=True),
        sa.Column("entity_id", sa.Integer(), nullable=True),
        sa.Column("ip_address", sa.String(64), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("payload_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["org_id"], ["organizations.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_audit_logs_id", "audit_logs", ["id"])
    op.create_index("ix_audit_logs_user_id", "audit_logs", ["user_id"])
    op.create_index("ix_audit_logs_org_id", "audit_logs", ["org_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_entity_type", "audit_logs", ["entity_type"])
    op.create_index("ix_audit_logs_entity_id", "audit_logs", ["entity_id"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])

    # Append-Only-Trigger
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(_PG_FN)
        for stmt in _PG_TRIGGERS:
            op.execute(stmt)
    elif bind.dialect.name == "sqlite":
        for stmt in _SQLITE_TRIGGERS:
            op.execute(stmt)


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS audit_log_no_update ON audit_logs;")
        op.execute("DROP TRIGGER IF EXISTS audit_log_no_delete ON audit_logs;")
        op.execute("DROP FUNCTION IF EXISTS qpr_audit_log_immutable();")
    elif bind.dialect.name == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS audit_log_no_update;")
        op.execute("DROP TRIGGER IF EXISTS audit_log_no_delete;")
    op.drop_table("audit_logs")
