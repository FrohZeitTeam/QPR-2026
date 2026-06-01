"""stripe_plans — Plan-Katalog inkl. Flex-Plan (199 EUR, monatlich kuendbar) (Issue #13).

Revision ID: 0053
Revises: 0052
Create Date: 2026-06-01 22:00:00.000000

Hintergrund
-----------
Bisher hingen Preis/Commitment/Stripe-Price-ID einzelner Plaene als
Einzel-Felder in ``app/core/settings.py``. Issue #13 fuehrt einen
**Flex-Plan** ein (199 EUR/Monat, monatlich kuendbar) — der zweite
Settings-Block 'falsch herum' (Single 80 EUR vs. Multi 199 EUR) wird damit
unuebersichtlich, weil Tier `single`/`pro` jetzt **zwei** Preise hat
(80 EUR mit 24 Monaten ODER 199 EUR ohne Bindung).

Wir ziehen den Plan-Katalog deshalb in eine eigene Tabelle ``stripe_plans``
heraus. Das hat drei Vorteile:

1) `GET /api/billing/plans` kann einen kohaerenten Katalog liefern, ohne
   sich die Plaene aus drei Settings-Variablen zusammenzustueckeln.
2) Frontend (`preise.astro`) zeigt die Plaene als Quelle der Wahrheit —
   neue Plaene erscheinen ohne Frontend-Deploy.
3) Tests koennen den Katalog kontrollieren, ohne Settings zu monkey-patchen.

Stripe bleibt die Source of Truth fuer die *Abrechnung* — wir spiegeln
hier nur die anzeigerelevanten Felder.

Seed
----
Wir seeden die drei aktuell beworbenen Plaene direkt in der Migration —
ohne aktive Stripe-Price-ID (NULL), damit die Migration auch in
Stripe-losen Umgebungen (Test/Dev) durchlaeuft. Prod uebersteuert die
``stripe_price_id`` per ``scripts/stripe_setup`` oder manuellem UPDATE.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = '0053'
down_revision: Union[str, None] = '0052'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_SEED_PLANS = (
    {
        "slug": "single",
        "name": "QPR-2026 Vollzugang (24 Monate)",
        "tier": "pro",
        "price_eur": 80,
        "commitment_months": 24,
        "stripe_price_id": None,
        "description": (
            "Voller Funktionsumfang fuer einen Dienst. 24 Monate Mindestlaufzeit "
            "— guenstigster Monatspreis."
        ),
        "active": True,
        "sort_order": 10,
    },
    {
        "slug": "flex",
        "name": "QPR-2026 Vollzugang (monatlich kuendbar)",
        "tier": "pro",
        "price_eur": 199,
        "commitment_months": 0,
        "stripe_price_id": None,
        "description": (
            "Voller Funktionsumfang fuer einen Dienst. Monatlich kuendbar, keine "
            "Mindestlaufzeit — fuer alle, die sich nicht binden moechten."
        ),
        "active": True,
        "sort_order": 20,
    },
    {
        "slug": "multi",
        "name": "Multi-Zugang (Traeger)",
        "tier": "multi",
        "price_eur": 199,
        "commitment_months": 24,
        "stripe_price_id": None,
        "description": (
            "Fuer Traeger & Verbuende: unbegrenzt Standorte unter einem Konto, "
            "zentrale Portfolio-Uebersicht."
        ),
        "active": True,
        "sort_order": 30,
    },
)


def upgrade() -> None:
    op.create_table(
        "stripe_plans",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("tier", sa.String(length=32), nullable=False),
        sa.Column("price_eur", sa.Integer(), nullable=False),
        sa.Column("commitment_months", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("stripe_price_id", sa.String(length=120), nullable=True),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.current_timestamp(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.current_timestamp(),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug", name="uq_stripe_plans_slug"),
    )
    op.create_index(
        "ix_stripe_plans_slug", "stripe_plans", ["slug"], unique=False
    )
    op.create_index(
        "ix_stripe_plans_active_sort",
        "stripe_plans",
        ["active", "sort_order"],
        unique=False,
    )

    # Seed: Bestehende Plaene + neuer Flex-Plan einfuehren.
    stripe_plans = sa.table(
        "stripe_plans",
        sa.column("slug", sa.String),
        sa.column("name", sa.String),
        sa.column("tier", sa.String),
        sa.column("price_eur", sa.Integer),
        sa.column("commitment_months", sa.Integer),
        sa.column("stripe_price_id", sa.String),
        sa.column("description", sa.String),
        sa.column("active", sa.Boolean),
        sa.column("sort_order", sa.Integer),
    )
    op.bulk_insert(stripe_plans, list(_SEED_PLANS))


def downgrade() -> None:
    op.drop_index("ix_stripe_plans_active_sort", table_name="stripe_plans")
    op.drop_index("ix_stripe_plans_slug", table_name="stripe_plans")
    op.drop_table("stripe_plans")
