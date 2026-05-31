"""Atlas-Status-Modell: org_pflicht_status + History-Audit (Issue #246).

Revision ID: 0035
Revises: 0034
Create Date: 2026-05-31 16:00:00.000000

Hintergrund
-----------
Der qm-research-Atlas ist read-only (apps/backend/atlas/, VERSION-Pin).
Status pro Pflicht pro Org gehört NICHT in den Atlas, sondern in die
Produkt-DB. ADR 0004 verlangt volle Transparenz: status_quelle, Override-
Tracking, jeder Wechsel im Append-Only-History-Trail.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0035'
down_revision: Union[str, None] = '0034'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Aktueller Status pro (org, pflicht_id)
    op.create_table(
        'org_pflicht_status',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('org_id', sa.Integer(),
                  sa.ForeignKey('organizations.id', ondelete='CASCADE'),
                  nullable=False, index=True),
        sa.Column('pflicht_id', sa.String(length=120), nullable=False, index=True),
        sa.Column('status', sa.String(length=40), nullable=False,
                  server_default='klaerung-noetig'),
        sa.Column('status_quelle', sa.String(length=40), nullable=False,
                  server_default='default'),
        sa.Column('ueberschrieben_durch', sa.Integer(),
                  sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('ueberschrieben_am', sa.DateTime(), nullable=True),
        sa.Column('naechste_pruefung', sa.Date(), nullable=True, index=True),
        sa.Column('dokumente_links', sa.JSON(), nullable=False,
                  server_default=sa.text("'[]'")),
        sa.Column('notiz', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False,
                  server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False,
                  server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.UniqueConstraint('org_id', 'pflicht_id', name='uq_org_pflicht'),
    )

    # Append-Only-History
    op.create_table(
        'org_pflicht_status_history',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('org_pflicht_status_id', sa.Integer(),
                  sa.ForeignKey('org_pflicht_status.id', ondelete='SET NULL'),
                  nullable=True, index=True),
        sa.Column('org_id', sa.Integer(), nullable=False, index=True),
        sa.Column('pflicht_id', sa.String(length=120), nullable=False, index=True),
        sa.Column('alt_status', sa.String(length=40), nullable=True),
        sa.Column('alt_status_quelle', sa.String(length=40), nullable=True),
        sa.Column('neu_status', sa.String(length=40), nullable=False),
        sa.Column('neu_status_quelle', sa.String(length=40), nullable=False),
        sa.Column('geaendert_durch', sa.Integer(),
                  sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('grund', sa.Text(), nullable=True),
        sa.Column('geaendert_am', sa.DateTime(), nullable=False,
                  server_default=sa.text('CURRENT_TIMESTAMP'), index=True),
    )

    # Append-Only-Trigger (analog audit_logs Migration 0002)
    bind = op.get_bind()
    dialect = bind.dialect.name
    if dialect == 'sqlite':
        op.execute(
            "CREATE TRIGGER IF NOT EXISTS org_pflicht_status_history_no_update "
            "BEFORE UPDATE ON org_pflicht_status_history "
            "BEGIN SELECT RAISE(ABORT, 'org_pflicht_status_history ist append-only'); END;"
        )
        op.execute(
            "CREATE TRIGGER IF NOT EXISTS org_pflicht_status_history_no_delete "
            "BEFORE DELETE ON org_pflicht_status_history "
            "BEGIN SELECT RAISE(ABORT, 'org_pflicht_status_history ist append-only'); END;"
        )
    elif dialect == 'postgresql':
        # qpr_audit_log_immutable() wird in Migration 0002 (audit_logs) erzeugt
        op.execute(
            "CREATE TRIGGER org_pflicht_status_history_no_update "
            "BEFORE UPDATE ON org_pflicht_status_history "
            "FOR EACH ROW EXECUTE FUNCTION qpr_audit_log_immutable();"
        )
        op.execute(
            "CREATE TRIGGER org_pflicht_status_history_no_delete "
            "BEFORE DELETE ON org_pflicht_status_history "
            "FOR EACH ROW EXECUTE FUNCTION qpr_audit_log_immutable();"
        )


def downgrade() -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name
    if dialect == 'postgresql':
        op.execute("DROP TRIGGER IF EXISTS org_pflicht_status_history_no_delete ON org_pflicht_status_history;")
        op.execute("DROP TRIGGER IF EXISTS org_pflicht_status_history_no_update ON org_pflicht_status_history;")
    elif dialect == 'sqlite':
        op.execute("DROP TRIGGER IF EXISTS org_pflicht_status_history_no_delete;")
        op.execute("DROP TRIGGER IF EXISTS org_pflicht_status_history_no_update;")

    op.drop_table('org_pflicht_status_history')
    op.drop_table('org_pflicht_status')
