"""Onboarding-Coach Dismiss-Flag pro User (Issue #232).

Revision ID: 0033
Revises: 0032
Create Date: 2026-05-30 16:00:00.000000

Hintergrund
-----------
Nach erstem Login sieht der/die Inhaber:in heute eine volle App ohne Anleitung
— hohes Abbruchrisiko in den ersten 90 Sekunden. Der neue Onboarding-Coach ist
ein leichtgewichtiger 4-5-Schritte-Walkthrough mit Pointer/Tooltip auf
bestehende UI-Elemente (Readiness, Dokumente, Siegel, MD-Versand, Hilfe).

Damit der Coach **einmalig** angezeigt wird (und nicht bei jedem Reload
nervt), persistieren wir das Dismiss-Flag pro User in ``users``. Pragmatisch:
einfache Boolean-Spalte, Default ``false`` — bestehende Nutzer sehen den Coach
einmal beim nächsten Login (Reaktivierung; Aufwand minimal). Wer abdrückt
(„Nicht mehr zeigen") setzt das Flag per POST /api/me/onboarding-coach/dismiss
auf TRUE.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0033'
down_revision: Union[str, None] = '0032'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Default false: bestehende Nutzer bekommen den Coach beim nächsten Login.
    # server_default zwingend (NOT NULL Add-Column auf Postgres ohne Default
    # würde sonst auf vollen Bestands-Tabellen scheitern).
    op.add_column(
        'users',
        sa.Column(
            'onboarding_coach_dismissed',
            sa.Boolean(),
            nullable=False,
            server_default=sa.text('false'),
        ),
    )


def downgrade() -> None:
    op.drop_column('users', 'onboarding_coach_dismissed')
