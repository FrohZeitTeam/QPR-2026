"""md_funnel_sends + users.receive_md_funnel — MD-Stichtag-Drip (T-30..T-1).

Revision ID: 0059
Revises: 0058
Create Date: 2026-06-01 22:00:00.000000

Hintergrund
-----------
Drip-Sequenz vor dem MD-Stichtag (1.7.2026): T-30, T-14, T-7, T-1 — pro Org
genau einmal, gesteuert ueber den stuendlichen Cron. Diese Migration legt:

* `md_funnel_sends`        — Idempotenz-Tabelle (UNIQUE org_id + milestone).
* `users.receive_md_funnel`— Opt-Out-Flag, default true.

Warum eigene Tabelle (statt email_funnel_sent)
----------------------------------------------
Der Stichtag-Funnel ist zeitlich befristet — nach 1.7.2026 koennen Daten als
Block archiviert werden. Eine gemeinsame Tabelle haette das Aufraeumen
verkompliziert und die Auswertbarkeit reduziert.

Idempotenz
----------
UNIQUE(org_id, milestone) ist die Vertrags-Garantie: der stuendliche Cron
darf risikofrei mehrfach am selben Tag laufen — duplizierte Inserts werden
durch den Constraint blockiert; die Anwendung prueft zusaetzlich vor dem
Send.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "0059"
down_revision: Union[str, None] = "0058"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "md_funnel_sends",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "org_id",
            sa.Integer(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("milestone", sa.String(length=8), nullable=False),
        sa.Column(
            "sent_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("org_id", "milestone", name="uq_md_funnel_org_milestone"),
    )
    op.create_index(
        "ix_md_funnel_sends_org_id", "md_funnel_sends", ["org_id"], unique=False
    )
    op.add_column(
        "users",
        sa.Column(
            "receive_md_funnel",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "receive_md_funnel")
    op.drop_index("ix_md_funnel_sends_org_id", table_name="md_funnel_sends")
    op.drop_table("md_funnel_sends")
