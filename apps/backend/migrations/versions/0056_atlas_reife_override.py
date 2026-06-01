"""atlas_reife_override — Admin-Toggle fuer Pflicht-Reifegrad (Sprint 3).

Revision ID: 0056
Revises: 0055
Create Date: 2026-06-01 18:50:00.000000

Hintergrund
-----------
``atlas_reife`` steht im Pflicht-YAML (qm-research-Submodule) und ist damit
nicht "live" aenderbar — eine echte Aenderung waere ein Git-Commit in einem
externen Repo, kein UI-Knopfdruck. Admin-Reviewer (Lucas et al.) brauchen
aber den schnellen Weg, eine Pflicht von ``entwurf`` auf ``review`` oder
``freigegeben`` zu heben, sobald sie juristisch durchgesehen wurde.

Loesung: Override-Tabelle, die der Loader beim Berechnen der "effektiven"
Reife dazuholt. Pro Pflicht maximal EIN Override (UNIQUE auf pflicht_id) —
die History pro Wechsel lebt in der typisierten ``atlas_reife_audit``-Tabelle
(angelegt in Migration 0057, parallel zum generischen ``audit_logs``).

Felder
------
* ``pflicht_id``        — Atlas-Slug (kein DB-FK; Atlas liegt im YAML).
* ``override_reife``    — Ziel-Reifegrad (entwurf|review|freigegeben).
* ``geaendert_durch``   — User-FK (ON DELETE SET NULL, damit ein
                          deaktivierter Admin-Account die Override-Spur
                          nicht zerstoert).
* ``grund``             — Pflichtfeld als Audit-Begruendung im DB-Eintrag.
* ``created_at``/``updated_at`` — Standard-Zeitstempel.

CHECK-Constraint
----------------
Wir validieren ``override_reife`` direkt in der DB, damit ein fehlerhafter
INSERT (z.B. aus einem Schema-Drift) nicht still durchgeht.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = '0056'
down_revision: Union[str, None] = '0055'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'atlas_reife_override',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('pflicht_id', sa.String(length=120), nullable=False),
        sa.Column('override_reife', sa.String(length=20), nullable=False),
        sa.Column(
            'geaendert_durch',
            sa.Integer(),
            sa.ForeignKey('users.id', ondelete='SET NULL'),
            nullable=True,
        ),
        sa.Column('grund', sa.Text(), nullable=False),
        sa.Column(
            'created_at',
            sa.DateTime(),
            nullable=False,
            server_default=sa.text('CURRENT_TIMESTAMP'),
        ),
        sa.Column(
            'updated_at',
            sa.DateTime(),
            nullable=False,
            server_default=sa.text('CURRENT_TIMESTAMP'),
        ),
        sa.UniqueConstraint('pflicht_id', name='uq_atlas_reife_override_pflicht_id'),
        sa.CheckConstraint(
            "override_reife IN ('entwurf','review','freigegeben')",
            name='ck_atlas_reife_override_value',
        ),
    )



def downgrade() -> None:
    op.drop_table('atlas_reife_override')
