"""document_template_versions — Versions-Historie pro Draft (Issue #266).

Revision ID: 0038
Revises: 0036
Create Date: 2026-06-01 09:00:00.000000

Kontext
-------
DocumentTemplateDraft (Migration 0036) wird im Cockpit via Tiptap editiert.
Bei jedem Save soll eine Version entstehen — aber Bloat-geschuetzt:
  - max. 50 Versionen pro draft_id (alte werden hart abgeschnitten)
  - kleine Edits (Diff < 100 Zeichen) ueberschreiben die juengste Version,
    statt eine neue anzulegen
  - Restore: alte Version wird KOPIERT als neue juengste Version
    (additiv, History bleibt erhalten)

draft_id -> document_template_drafts.id (CASCADE bei Drop des Drafts).
created_by -> users.id (SET NULL, Audit-Pflicht).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0038'
down_revision: Union[str, None] = '0036'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'document_template_versions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'draft_id',
            sa.Integer(),
            sa.ForeignKey('document_template_drafts.id', ondelete='CASCADE'),
            nullable=False,
        ),
        sa.Column('version_nr', sa.Integer(), nullable=False),
        sa.Column('content_html', sa.Text(), nullable=False),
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
        sa.UniqueConstraint('draft_id', 'version_nr', name='uq_dtv_draft_version'),
    )
    # DESC-Index fuer schnellen "letzte N Versionen"-Lookup.
    op.create_index(
        'ix_dtv_draft_version',
        'document_template_versions',
        ['draft_id', sa.text('version_nr DESC')],
    )


def downgrade() -> None:
    op.drop_index('ix_dtv_draft_version', table_name='document_template_versions')
    op.drop_table('document_template_versions')
