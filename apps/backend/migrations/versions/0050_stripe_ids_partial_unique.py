"""Stripe-IDs partial UNIQUE-Indexe — Namens-Vereinheitlichung (Issue #220).

Revision ID: 0050
Revises: 0049
Create Date: 2026-06-01 18:00:00.000000

Hintergrund
-----------
Issue #220 wurde in 0027 erstmals umgesetzt: partial UNIQUE-Indexe auf
``organizations.stripe_customer_id`` / ``stripe_subscription_id`` (WHERE
NOT NULL), damit das Webhook-Routing (.first() im billing_service)
nicht durch Duplikate non-deterministisch wird.

Diese Migration normalisiert die Indexnamen auf das im Issue gefordere
``uq_org_stripe_customer`` / ``uq_org_stripe_subscription``-Schema
(``uq_`` statt ``ix_`` markiert die UNIQUE-Semantik; Singular ``org``
folgt der jüngeren Index-Konvention im Repo, z.B. ``ix_org_facts_*``).

Postgres / SQLite — Dialekt-Pfade
---------------------------------
* Postgres / SQLite (>=3.8.0): nativer partial UNIQUE-Index via
  ``postgresql_where`` bzw. ``sqlite_where`` — NULL-Werte zählen NICHT
  zur Eindeutigkeit (Orgs ohne Abo dürfen weiter mehrfach NULL halten).
* Fallback (z.B. MySQL): voller UNIQUE-Index. SQL-Standard behandelt
  NULL als „distinct" — mehrere NULLs bleiben erlaubt. In Prod
  irrelevant (wir laufen Postgres), aber Tests fahren auf SQLite, also
  ist der partial-Pfad de-facto auch hier aktiv.

Idempotenz
----------
Wir droppen die alten ``ix_orgs_stripe_*``-Indexe defensiv mit
``if_exists`` (DROP INDEX IF EXISTS) — falls die Vorgänger-Migration
0027 in einer Umgebung nicht durchgelaufen ist (z.B. frisches
SQLite-Test-DB ausschließlich aus ORM-``create_all``), schlägt die
Migration nicht fehl. Das CREATE selbst ist nicht ``if_not_exists``,
denn ein Konflikt hier wäre ein echter Fehler (gleicher Index zwei
Mal definiert).
"""
from typing import Sequence, Union

from alembic import op
from sqlalchemy import text


revision: str = '0050'
down_revision: Union[str, None] = '0049'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Neue, Issue-konforme Namen.
_NEW_INDEXES = {
    "uq_org_stripe_customer": (
        ["stripe_customer_id"],
        "stripe_customer_id IS NOT NULL",
    ),
    "uq_org_stripe_subscription": (
        ["stripe_subscription_id"],
        "stripe_subscription_id IS NOT NULL",
    ),
}

# Alte Namen aus 0027 — werden hier abgelöst.
_OLD_INDEX_NAMES = (
    "ix_orgs_stripe_customer_id",
    "ix_orgs_stripe_subscription_id",
)


def _create_partial_unique(index_name: str, cols: list[str], where: str) -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name
    if dialect == "postgresql":
        op.create_index(
            index_name, "organizations", cols,
            unique=True, postgresql_where=text(where),
        )
    elif dialect == "sqlite":
        op.create_index(
            index_name, "organizations", cols,
            unique=True, sqlite_where=text(where),
        )
    else:
        # MySQL & Co. — kein partial; voller UNIQUE. NULL ist im
        # SQL-Standard „distinct", mehrere NULLs bleiben damit erlaubt.
        op.create_index(index_name, "organizations", cols, unique=True)


def upgrade() -> None:
    # 1) Alte Indexe defensiv entfernen — falls 0027 lief; sonst no-op.
    for old in _OLD_INDEX_NAMES:
        op.drop_index(old, table_name="organizations", if_exists=True)

    # 2) Neue, Issue-konforme partial UNIQUE-Indexe anlegen.
    for name, (cols, where) in _NEW_INDEXES.items():
        _create_partial_unique(name, cols, where)


def downgrade() -> None:
    # Neue Indexe wieder weg.
    for name in _NEW_INDEXES:
        op.drop_index(name, table_name="organizations", if_exists=True)

    # Alte Namen wiederherstellen — 0027-Zustand.
    _create_partial_unique(
        "ix_orgs_stripe_customer_id",
        ["stripe_customer_id"],
        "stripe_customer_id IS NOT NULL",
    )
    _create_partial_unique(
        "ix_orgs_stripe_subscription_id",
        ["stripe_subscription_id"],
        "stripe_subscription_id IS NOT NULL",
    )
