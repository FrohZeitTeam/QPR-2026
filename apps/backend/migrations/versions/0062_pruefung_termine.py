"""pruefung_termine — Prüfmodus v0 (Produktplan §3.4, UI/UX-Plan U2).

Revision ID: 0062
Revises: 0061
Create Date: 2026-06-11 00:30:00.000000

Eine Zeile pro Org (UNIQUE org_id): der nächste MD-Prüfungstermin als
Anker für Countdown und das Lage-Aggregat GET /api/pruefung/lage.
"""
import sqlalchemy as sa
from alembic import op

revision = "0062"
down_revision = "0061"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pruefung_termine",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "org_id",
            sa.Integer(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("termin", sa.Date(), nullable=False),
        sa.Column("notiz", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("org_id", name="uq_pruefung_termin_org"),
    )
    op.create_index("ix_pruefung_termine_org_id", "pruefung_termine", ["org_id"])


def downgrade() -> None:
    op.drop_index("ix_pruefung_termine_org_id", table_name="pruefung_termine")
    op.drop_table("pruefung_termine")
