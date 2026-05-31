"""document_template_slots — eigene Absatz-Slots fuer Standard-Templates (Issue #267).

Revision ID: 0039
Revises: ('0037', '0038')
Create Date: 2026-06-01 11:00:00.000000

Hintergrund
-----------
Standard-Templates haben definierte Slot-Marker (z.B. ``<!-- slot:einleitung -->``).
Pro Draft (org_id + template_key) koennen Trager eigene Absaetze in diese
Slots fuellen, ohne das Template selbst zu ueberschreiben. Genau ein Eintrag
pro (draft_id, slot_key) — UNIQUE-Constraint.

Tenant-Isolation:
  draft_id verweist auf document_template_drafts.id (Migration 0036).
  Da der Draft via org_id+template_key (CurrentContext) gesucht wird, ist die
  Tenant-Isolation transitiv ueber den Draft gegeben. Kein Body-org_id-Trust.

Diese Migration faltet die parallelen Heads (0037 Org-Branding, 0038
document_template_versions) zusammen — ein klassischer Alembic-Merge.
Sie aendert keine Tabellen aus 0037/0038, sondern legt nur die neue
document_template_slots-Tabelle an.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0039'
# Merge-Migration: faltet 0037 (Org-Branding) + 0038 (Template-Versions) zusammen.
down_revision: Union[str, Sequence[str], None] = ('0037', '0038')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'document_template_slots',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'draft_id',
            sa.Integer(),
            sa.ForeignKey('document_template_drafts.id', ondelete='CASCADE'),
            nullable=False,
        ),
        # Slot-Key — whitelisted via Regex ^[a-z0-9-]{1,40}$ im Service-Layer.
        # Hier in der DB nur Laenge begrenzen; Hygiene erfolgt vor INSERT.
        sa.Column('slot_key', sa.String(length=40), nullable=False),
        sa.Column('content_html', sa.Text(), nullable=False, server_default=''),
        sa.Column(
            'updated_at',
            sa.DateTime(),
            nullable=False,
            server_default=sa.text('CURRENT_TIMESTAMP'),
        ),
        sa.Column(
            'updated_by',
            sa.Integer(),
            sa.ForeignKey('users.id', ondelete='SET NULL'),
            nullable=True,
        ),
        sa.UniqueConstraint('draft_id', 'slot_key', name='uq_dts_draft_slot'),
    )
    op.create_index(
        'ix_document_template_slots_draft_id',
        'document_template_slots',
        ['draft_id'],
    )


def downgrade() -> None:
    op.drop_index(
        'ix_document_template_slots_draft_id',
        table_name='document_template_slots',
    )
    op.drop_table('document_template_slots')
