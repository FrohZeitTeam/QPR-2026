"""document lifecycle / Dokumentenlenkung (Phase 2)

Revision ID: 0009
Revises: 0008
Create Date: 2026-05-22 13:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0009'
down_revision: Union[str, None] = '0008'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Hinweis: FK-Spalten werden OHNE inline ForeignKey angelegt — SQLite
    # unterstützt kein nachträgliches ALTER zum Hinzufügen einer FK-Constraint.
    # Die Beziehungen sind im ORM-Modell (models/document.py) deklariert.
    op.add_column('documents', sa.Column('version', sa.Integer(), nullable=False, server_default='1'))
    op.add_column('documents', sa.Column('status', sa.String(length=16), nullable=False, server_default='entwurf'))
    op.add_column('documents', sa.Column('reviewed_by', sa.Integer(), nullable=True))
    op.add_column('documents', sa.Column('reviewed_at', sa.DateTime(), nullable=True))
    op.add_column('documents', sa.Column('released_by', sa.Integer(), nullable=True))
    op.add_column('documents', sa.Column('review_date', sa.Date(), nullable=True))
    op.add_column('documents', sa.Column('responsible_user_id', sa.Integer(), nullable=True))
    op.add_column('documents', sa.Column('document_group_id', sa.Integer(), nullable=True))
    op.add_column('documents', sa.Column('supersedes_id', sa.Integer(), nullable=True))
    op.add_column('documents', sa.Column('change_note', sa.String(length=500), nullable=True))
    op.add_column('documents', sa.Column('bound_template_id', sa.String(length=100), nullable=True))

    # Backfill: jede Bestandszeile ist eigene Group; Status nach Herkunft/Freigabe.
    op.execute("UPDATE documents SET document_group_id = id WHERE document_group_id IS NULL")
    # Bereits "freigegebene" (released_at gesetzt durch 0008-Backfill für Uploads) → freigegeben
    op.execute("UPDATE documents SET status='freigegeben' WHERE released_at IS NOT NULL")
    # Generierte Entwürfe ohne Freigabe → entwurf
    op.execute("UPDATE documents SET status='entwurf' WHERE released_at IS NULL")

    op.create_index('ix_documents_group', 'documents', ['document_group_id'])
    op.create_index('ix_documents_org_status', 'documents', ['org_id', 'status'])
    op.create_index('ix_documents_review_date', 'documents', ['review_date'])
    # CheckConstraint ck_document_status: nur auf Backends mit ALTER-Support
    # (z. B. Postgres in Prod). SQLite (dev/test) unterstützt kein nachträgliches
    # Constraint-ALTER; die Validierung erfolgt dort über das ORM-Modell
    # (CheckConstraint in models/document.py greift bei create_all) + die Code-Logik.
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        op.create_check_constraint(
            'ck_document_status',
            'documents',
            "status IN ('entwurf','in_pruefung','freigegeben','abgelaufen','archiviert')",
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        op.drop_constraint('ck_document_status', 'documents', type_='check')
    op.drop_index('ix_documents_review_date', table_name='documents')
    op.drop_index('ix_documents_org_status', table_name='documents')
    op.drop_index('ix_documents_group', table_name='documents')
    op.drop_column('documents', 'bound_template_id')
    op.drop_column('documents', 'change_note')
    op.drop_column('documents', 'supersedes_id')
    op.drop_column('documents', 'document_group_id')
    op.drop_column('documents', 'responsible_user_id')
    op.drop_column('documents', 'review_date')
    op.drop_column('documents', 'released_by')
    op.drop_column('documents', 'reviewed_at')
    op.drop_column('documents', 'reviewed_by')
    op.drop_column('documents', 'status')
    op.drop_column('documents', 'version')
