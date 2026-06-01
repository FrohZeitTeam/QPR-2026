"""atlas_reife_audit — Append-only-Trail aller Reifegrad-Wechsel (Sprint 3 Reife-Audit).

Revision ID: 0057
Revises: 0056
Create Date: 2026-06-01 19:00:00.000000

Hintergrund
-----------
Jede Atlas-Pflicht traegt einen ``atlas_reife``-Wert (``entwurf`` |
``review`` | ``freigegeben``, siehe ADR 0005). Wechsel dieses Wertes sind
juristisch relevant: ``freigegeben`` macht eine Pflicht im Live-Cockpit
sichtbar und damit haftungswirksam. Wer das wann gemacht hat, MUSS
nachvollziehbar sein — sowohl bei manueller Aenderung durch den R&D-Reviewer
als auch beim ``sync_atlas.sh``-Reload, der ein neues YAML aus
``qm-research`` ueberbuegelt.

Tabelle
-------
* ``id``                 — PK, Integer
* ``pflicht_id``         — Pflicht-Slug (String, kein FK, weil Atlas read-only)
* ``alt_reife``          — voriger Wert ('entwurf'|'review'|'freigegeben'|None
                           wenn die Pflicht neu ist und noch keinen Vorzustand
                           in unserem Audit hat).
* ``neu_reife``          — neuer Wert (NOT NULL, gleiche Enum-Werte).
* ``geaendert_durch``    — User-FK ON DELETE SET NULL. ``NULL`` markiert
                           System-Aenderungen (Atlas-Sync).
* ``grund``              — Freitext (z. B. Sprint-Notiz, Tickett, "atlas-sync").
* ``atlas_version_sha``  — qm-research-Commit-SHA zur Zeit des Wechsels.
                           Macht den Audit-Trail an einen Atlas-Snapshot pinn-
                           bar (Forensik: "welcher Reviewer hat in welcher
                           Welle was hochgestuft?").
* ``created_at``         — Default ``CURRENT_TIMESTAMP``, INDEX.

INDEX ``(pflicht_id, created_at DESC)``
---------------------------------------
Der Default-Read ist ``get_history(pflicht_id)`` und liefert die History
NEUESTE ZUERST. Ohne den Composite-Index muesste Postgres bei einem grossen
Audit-Bestand jede Zeile lesen + sortieren — der Index liefert die Order
schon richtig sortiert und ist deshalb effektiv ein Covering-Index fuer
den Hot-Path.

Append-Only
-----------
Wir folgen dem Muster aus ``audit_logs``: keine Trigger fuer Plain-SQL-
Append-Only-Enforcement, weil unser Service-Layer die einzige Einfuegestelle
ist und die Tabelle deutlich kleiner ist. Sollte sich das aendern (z. B.
externe ETL), kommen analog die ``before update/delete``-Trigger dazu.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = '0057'
down_revision: Union[str, None] = '0056'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_REIFE_VALUES = ('entwurf', 'review', 'freigegeben')


def upgrade() -> None:
    op.create_table(
        'atlas_reife_audit',
        sa.Column('id', sa.Integer(), primary_key=True),
        # Pflicht-Slug — kein FK, Atlas ist read-only YAML, nicht DB-Tabelle.
        sa.Column('pflicht_id', sa.String(length=120), nullable=False),
        # alt_reife darf NULL sein: erster Audit-Eintrag fuer eine neue Pflicht
        # hat keinen Vorzustand in der Tabelle.
        sa.Column('alt_reife', sa.String(length=20), nullable=True),
        sa.Column('neu_reife', sa.String(length=20), nullable=False),
        sa.Column(
            'geaendert_durch',
            sa.Integer(),
            sa.ForeignKey('users.id', ondelete='SET NULL'),
            nullable=True,
        ),
        sa.Column('grund', sa.Text(), nullable=True),
        # qm-research-Commit-SHA. Wir lassen NULL zu, falls der Atlas-Loader
        # (sehr alte Snapshots) keine VERSION-Datei hat — Standard 'unknown'.
        sa.Column('atlas_version_sha', sa.String(length=64), nullable=True),
        sa.Column(
            'created_at',
            sa.DateTime(),
            nullable=False,
            server_default=sa.text('CURRENT_TIMESTAMP'),
        ),
        sa.CheckConstraint(
            "alt_reife IS NULL OR alt_reife IN ('entwurf','review','freigegeben')",
            name='ck_atlas_reife_audit_alt',
        ),
        sa.CheckConstraint(
            "neu_reife IN ('entwurf','review','freigegeben')",
            name='ck_atlas_reife_audit_neu',
        ),
    )
    # Composite-Index passend zum Hot-Path get_history(pflicht_id) ORDER BY
    # created_at DESC. SQLite ignoriert die ``postgresql_ops``-Direktive
    # gnaedig — wir geben sie nicht an, damit der Index auf beiden Dialekten
    # gleich funktioniert.
    op.create_index(
        'ix_atlas_reife_audit_pflicht_id_created_at',
        'atlas_reife_audit',
        ['pflicht_id', sa.text('created_at DESC')],
    )


def downgrade() -> None:
    op.drop_index(
        'ix_atlas_reife_audit_pflicht_id_created_at',
        table_name='atlas_reife_audit',
    )
    op.drop_table('atlas_reife_audit')
