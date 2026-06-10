"""documents.doc_type: 'bestellungsurkunde' im CHECK zulassen (B5).

Revision ID: 0060
Revises: 0059
Create Date: 2026-06-10 21:10:00.000000

Hintergrund
-----------
Der Bestellungsurkunden-Generator (B5, Produktplan §3.1) legt Urkunden als
gelenkte Dokumente mit ``doc_type='bestellungsurkunde'`` im Mappen-Slot
``qb5.bestellungen_beauftragte`` ab. Der CHECK ``ck_document_doc_type``
stammt aus Migration 0003 und kennt den Wert noch nicht.

Batch-Ops, damit die Migration auch auf SQLite-Dev-DBs laeuft (Prod ist
Postgres — dort sind es regulaere DROP/ADD CONSTRAINT).
"""
from alembic import op

revision = "0060"
down_revision = "0059"
branch_labels = None
depends_on = None

_ALT = (
    "doc_type IN ('qm_handbuch','hygieneplan','dienstplan','fortbildungsnachweis',"
    "'pflegevertrag','pflegekonzept','beschwerdemanagement',"
    "'risikomanagement','sonstiges')"
)
_NEU = (
    "doc_type IN ('qm_handbuch','hygieneplan','dienstplan','fortbildungsnachweis',"
    "'pflegevertrag','pflegekonzept','beschwerdemanagement',"
    "'risikomanagement','bestellungsurkunde','sonstiges')"
)


def upgrade() -> None:
    with op.batch_alter_table("documents") as batch:
        batch.drop_constraint("ck_document_doc_type", type_="check")
        batch.create_check_constraint("ck_document_doc_type", _NEU)


def downgrade() -> None:
    # Vorhandene bestellungsurkunde-Zeilen wuerden den alten CHECK verletzen —
    # vor dem Downgrade auf 'sonstiges' umschreiben.
    op.execute(
        "UPDATE documents SET doc_type = 'sonstiges' "
        "WHERE doc_type = 'bestellungsurkunde'"
    )
    with op.batch_alter_table("documents") as batch:
        batch.drop_constraint("ck_document_doc_type", type_="check")
        batch.create_check_constraint("ck_document_doc_type", _ALT)
