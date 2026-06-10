"""documents.doc_type: 'protokoll' im CHECK zulassen (Protokoll-Generator).

Revision ID: 0061
Revises: 0060
Create Date: 2026-06-10 22:30:00.000000

Teambesprechungs- und Schulungsprotokolle werden als gelenkte Dokumente in
den Slots qb5.audit_protokolle bzw. qb5.fortbildungsnachweise abgelegt.
"""
from alembic import op

revision = "0061"
down_revision = "0060"
branch_labels = None
depends_on = None

_ALT = (
    "doc_type IN ('qm_handbuch','hygieneplan','dienstplan','fortbildungsnachweis',"
    "'pflegevertrag','pflegekonzept','beschwerdemanagement',"
    "'risikomanagement','bestellungsurkunde','sonstiges')"
)
_NEU = (
    "doc_type IN ('qm_handbuch','hygieneplan','dienstplan','fortbildungsnachweis',"
    "'pflegevertrag','pflegekonzept','beschwerdemanagement',"
    "'risikomanagement','bestellungsurkunde','protokoll','sonstiges')"
)


def upgrade() -> None:
    with op.batch_alter_table("documents") as batch:
        batch.drop_constraint("ck_document_doc_type", type_="check")
        batch.create_check_constraint("ck_document_doc_type", _NEU)


def downgrade() -> None:
    op.execute(
        "UPDATE documents SET doc_type = 'sonstiges' WHERE doc_type = 'protokoll'"
    )
    with op.batch_alter_table("documents") as batch:
        batch.drop_constraint("ck_document_doc_type", type_="check")
        batch.create_check_constraint("ck_document_doc_type", _ALT)
