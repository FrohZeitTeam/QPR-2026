"""Public Seal Opt-In für /siegel-Verzeichnis (Issue #230).

Revision ID: 0030
Revises: 0029
Create Date: 2026-05-30 14:00:00.000000

Hintergrund
-----------
Bisher ist das öffentliche QM-Prüfsiegel (/siegel/[code]) nur per Direkt-Code
erreichbar — Kunden müssen den Link selbst weiterverbreiten. Mit dem öffentlichen
Verzeichnis /siegel (Issue #230, SEO/Backlink-Strategie) wird jeder Eintrag
**ausdrücklich opt-in**: nur Orgs mit ``public_seal_optin = TRUE`` erscheinen.

Default ``false`` ist bewusst — wir veröffentlichen NICHTS ungefragt.
Toggle steckt im Konto-Tab „Siegel" (PATCH /api/org/seal-optin).

Schema-only: bestehende Orgs bekommen den Default ``false`` (kein Backfill nötig).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0030'
down_revision: Union[str, None] = '0029'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Opt-in-Flag: nur Orgs mit TRUE erscheinen im öffentlichen /siegel-Verzeichnis.
    # server_default sorgt dafür, dass bestehende Zeilen einen definierten Wert
    # bekommen (sonst NOT NULL Add-Column-Fehler auf Postgres).
    op.add_column(
        'organizations',
        sa.Column(
            'public_seal_optin',
            sa.Boolean(),
            nullable=False,
            server_default=sa.text('false'),
        ),
    )
    # Partial-Index für den Verzeichnis-Endpoint (where public_seal_optin = TRUE).
    # Spart Sequential-Scan: i. d. R. listen nur sehr wenige Prozent der Orgs ihr
    # Siegel öffentlich — ein partieller Index ist deutlich kleiner als ein voller.
    op.create_index(
        'ix_orgs_public_seal_optin',
        'organizations',
        ['public_seal_optin'],
        postgresql_where=sa.text('public_seal_optin = true'),
        sqlite_where=sa.text('public_seal_optin = 1'),
    )


def downgrade() -> None:
    op.drop_index('ix_orgs_public_seal_optin', table_name='organizations')
    op.drop_column('organizations', 'public_seal_optin')
