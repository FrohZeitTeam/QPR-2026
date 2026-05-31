"""Editierbare Vorlagen-Entwurfe (Issue #263) — Tiptap-Foundation.

Revision ID: 0036
Revises: 0035
Create Date: 2026-06-01 10:00:00.000000

Hintergrund
-----------
QM-Cockpit braucht editierbare Dokumenten-Vorlagen mit Auto-Save. Jede Org
soll eigene Drafts pro Template-Key halten koennen, ohne dass die statischen
Generator-Templates aus dem Atlas/Code beruehrt werden. Drafts sind reiner
Tiptap-HTML-Content, der spaeter (in spaeteren Issues) zu echten Dokumenten
ueber Documents-Pipeline gerendert werden kann.

Tenant-Isolation:
  UNIQUE(org_id, template_key) — jede Org hat genau einen Draft pro Key.
  org_id kommt IMMER aus dem Session-Context (CurrentContext), nie aus dem
  Body. Damit kein Cross-Tenant-Leak moeglich.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0036'
down_revision: Union[str, None] = '0035'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'document_template_drafts',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('org_id', sa.Integer(),
                  sa.ForeignKey('organizations.id', ondelete='CASCADE'),
                  nullable=False, index=True),
        sa.Column('template_key', sa.String(length=120), nullable=False, index=True),
        sa.Column('content_html', sa.Text(), nullable=False, server_default=''),
        sa.Column('updated_at', sa.DateTime(), nullable=False,
                  server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_by', sa.Integer(),
                  sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.UniqueConstraint('org_id', 'template_key',
                            name='uq_document_template_drafts_org_key'),
    )


def downgrade() -> None:
    op.drop_table('document_template_drafts')
