"""users.tutorial_completed/use_case/completed_at — Tutorial-Wizard (Issue #299).

Revision ID: 0058
Revises: 0057
Create Date: 2026-06-01 20:00:00.000000

Hintergrund
-----------
Nach dem Erst-Login bekommt der/die Nutzer:in einen Tutorial-Wizard mit fünf
Use-Cases (`md-prep`, `compliance-laufend`, `konkrete-frage`, `vorlagen`,
`alles`). Der Wizard läuft serverseitig persistiert pro User — anders als der
Onboarding-Coach (Issue #232), der nur ein einzelnes Dismiss-Flag kennt.

Spalten
-------
* ``tutorial_completed``    — Boolean, default false, NOT NULL.
* ``tutorial_use_case``     — VARCHAR(40), nullable; einer der oben genannten
                              Slugs. Kein CHECK-Constraint, weil sich die
                              Use-Case-Liste in nahen Sprints noch ändert
                              (App-seitige Pydantic-Validierung).
* ``tutorial_completed_at`` — DateTime, nullable. Gesetzt wenn der Wizard
                              durchlaufen wurde; auf NULL zurückgesetzt im
                              Reset-Mode.

Reset-Mode
----------
PUT mit ``completed=false`` setzt completed=false, use_case=NULL,
completed_at=NULL — z. B. wenn Support den Wizard erneut zeigen will.

Kein Index
----------
Beide Spalten werden nur über PK-Lookup (require_role + ctx.user.id) gelesen,
nie als Filter. Wir verzichten daher auf einen Index.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = '0058'
down_revision: Union[str, None] = '0057'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'users',
        sa.Column(
            'tutorial_completed',
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        'users',
        sa.Column('tutorial_use_case', sa.String(length=40), nullable=True),
    )
    op.add_column(
        'users',
        sa.Column('tutorial_completed_at', sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('users', 'tutorial_completed_at')
    op.drop_column('users', 'tutorial_use_case')
    op.drop_column('users', 'tutorial_completed')
