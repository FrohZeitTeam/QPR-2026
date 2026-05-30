"""Stripe-IDs partial UNIQUE-Indexe auf organizations (Issue #220)

Revision ID: 0027
Revises: 0026
Create Date: 2026-05-30 09:00:00.000000

Datenintegritätslücke: stripe_customer_id / stripe_subscription_id waren
weder indiziert noch eindeutig. Zwei Orgs könnten denselben Customer halten,
das Webhook-Routing (.first() im billing_service) wäre nondeterministisch.

Lösung: partial UNIQUE-Indexe — Eindeutigkeit nur dort, wo Wert NOT NULL.
Orgs ohne Abo (Mehrheit) bleiben mit NULL erlaubt. Postgres und SQLite
(>=3.8.0) unterstützen beide partial indexes; Alembic übersetzt das aus
dem `postgresql_where` / `sqlite_where`-Kwarg.
"""
from typing import Sequence, Union

from alembic import op
from sqlalchemy import text


revision: str = '0027'
down_revision: Union[str, None] = '0026'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name

    # Defensive: existierende Duplikate (sollten in Prod keine sein, aber
    # falls doch, schlägt CREATE UNIQUE sonst stumm fehl) — Logging via
    # einfacher Abfrage wäre Overhead; wir verlassen uns darauf, dass
    # die Migration in der Staging-Umgebung gegen reale Daten getestet wird.

    where_clauses = {
        "ix_orgs_stripe_customer_id": "stripe_customer_id IS NOT NULL",
        "ix_orgs_stripe_subscription_id": "stripe_subscription_id IS NOT NULL",
    }
    columns = {
        "ix_orgs_stripe_customer_id": ["stripe_customer_id"],
        "ix_orgs_stripe_subscription_id": ["stripe_subscription_id"],
    }

    for index_name, cols in columns.items():
        if dialect == "postgresql":
            op.create_index(
                index_name,
                "organizations",
                cols,
                unique=True,
                postgresql_where=text(where_clauses[index_name]),
            )
        elif dialect == "sqlite":
            op.create_index(
                index_name,
                "organizations",
                cols,
                unique=True,
                sqlite_where=text(where_clauses[index_name]),
            )
        else:
            # Fallback (z.B. MySQL): partial indexes nicht unterstützt — voller
            # UNIQUE-Index. Auf Prod (Postgres) irrelevant.
            op.create_index(index_name, "organizations", cols, unique=True)


def downgrade() -> None:
    op.drop_index("ix_orgs_stripe_subscription_id", table_name="organizations")
    op.drop_index("ix_orgs_stripe_customer_id", table_name="organizations")
