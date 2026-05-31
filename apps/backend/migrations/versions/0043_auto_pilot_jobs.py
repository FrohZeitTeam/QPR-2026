"""auto_pilot_jobs — Auto-Pilot fuer wiederkehrende QM-Routinen (Issue #273).

Revision ID: 0043
Revises: 0042
Create Date: 2026-06-01 13:00:00.000000

Hintergrund
-----------
Bestimmte QM-Aufgaben sind regelmaessig wiederkehrend und KI-/Regel-gestuetzt
voll automatisierbar — z.B. DGUV-Pflicht-Aushaenge jaehrlich neu generieren und
an die QMB schicken. Statt jeden Termin manuell vom Inhaber pflegen zu lassen,
verwaltet das Backend "Auto-Pilot-Jobs": je Job-Typ und Org maximal ein Eintrag
mit naechster Faelligkeit + Aktiv-Flag. Ein taeglicher Scheduler-Stub liest
faellige Jobs und delegiert an einen spezifischen Service (siehe
``app/services/auto_pilot/``).

Tenant-Isolation
----------------
``org_id`` wird im API-Layer aus ``ctx.org_id`` gesetzt, niemals aus dem
Request-Body. Die UNIQUE-Constraint (org_id, job_typ) verhindert Duplikate.

Job-Typen (aktuell)
-------------------
- ``dguv-aushaenge``: jaehrlich DGUV-Pflicht-Aushaenge generieren + QMB-Mail
- ``weiterbildungs-tracker``: Platzhalter (kommt spaeter)
- ``update-push``: Platzhalter
- ``voice-memo``: Platzhalter
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0043'
down_revision: Union[str, None] = '0042'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_JOB_TYPEN = "('dguv-aushaenge','weiterbildungs-tracker','update-push','voice-memo')"


def upgrade() -> None:
    op.create_table(
        'auto_pilot_jobs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('org_id', sa.Integer(), nullable=False),
        sa.Column('job_typ', sa.String(length=40), nullable=False),
        sa.Column('naechste_ausfuehrung', sa.Date(), nullable=False),
        sa.Column('letzte_ausfuehrung', sa.Date(), nullable=True),
        sa.Column('aktiv', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.CheckConstraint(
            f"job_typ IN {_JOB_TYPEN}",
            name='ck_auto_pilot_jobs_typ',
        ),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('org_id', 'job_typ', name='uq_auto_pilot_jobs_org_typ'),
    )
    op.create_index('ix_auto_pilot_jobs_id', 'auto_pilot_jobs', ['id'])
    op.create_index('ix_auto_pilot_jobs_org_id', 'auto_pilot_jobs', ['org_id'])
    op.create_index(
        'ix_auto_pilot_jobs_naechste_ausfuehrung',
        'auto_pilot_jobs',
        ['naechste_ausfuehrung'],
    )


def downgrade() -> None:
    op.drop_index('ix_auto_pilot_jobs_naechste_ausfuehrung', table_name='auto_pilot_jobs')
    op.drop_index('ix_auto_pilot_jobs_org_id', table_name='auto_pilot_jobs')
    op.drop_index('ix_auto_pilot_jobs_id', table_name='auto_pilot_jobs')
    op.drop_table('auto_pilot_jobs')
