"""refund_requests — 30-Tage-Geld-zurueck-Garantie als Risiko-Umkehr (Issue #91).

Revision ID: 0052
Revises: 0051
Create Date: 2026-06-01 21:00:00.000000

Hintergrund
-----------
Marketing-seitig versprechen wir "30 Tage Geld zurueck" als Risiko-Umkehr
fuer Neukunden. Damit wir diese Zusage operativ einloesen koennen, brauchen
wir einen Audit-faehigen Erstattungs-Antrag:

* Inhaber stellt im Konto-Bereich einen Antrag (Self-Service).
* Der Service-Layer prueft, ob der Antrag innerhalb von 30 Tagen
  seit Abo-Start (``commitment_until - 24 Monate`` bzw. Stripe-Webhook-
  Zeitpunkt) gestellt wurde — sonst HTTP 403.
* Support arbeitet den Antrag manuell ab, setzt ``status`` und
  ``processed_at``/``processed_by``. ``stripe-erstattet`` markiert die
  abgeschlossene Refund-Buchung.

Tenant-Isolation
----------------
``org_id`` ist FK auf ``organizations`` (CASCADE) — die einzige Quelle
fuer Mandantenzuordnung. ``subscription_id`` ist ein freier Stripe-String
(``sub_...``), damit wir auch bei zwischenzeitlich gewechselter Sub-ID
die historische Zuordnung behalten. ``status`` ist per CHECK-Constraint
auf die Zustandsmaschine begrenzt.

Status-Maschine
---------------
``offen``           — Antrag eingereicht, Support hat noch nicht reagiert.
``bearbeitet``      — Support hat den Antrag geprueft (Zwischenstatus).
``stripe-erstattet``— Auszahlung via Stripe ausgeloest (Abschluss).
``abgelehnt``       — Antrag liegt ausserhalb der 30-Tage-Frist o.ae.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0052'
down_revision: Union[str, None] = '0051'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'refund_requests',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'org_id',
            sa.Integer(),
            sa.ForeignKey('organizations.id', ondelete='CASCADE'),
            nullable=False,
        ),
        # Stripe-Subscription-ID zum Zeitpunkt des Antrags (sub_...).
        # KEIN FK — Stripe-IDs leben extern; wir wollen historisch nachweisen
        # koennen, fuer welches Abo der Antrag galt.
        sa.Column('subscription_id', sa.String(length=64), nullable=True),
        sa.Column(
            'created_at',
            sa.DateTime(),
            nullable=False,
            server_default=sa.text('CURRENT_TIMESTAMP'),
        ),
        sa.Column(
            'requested_by',
            sa.Integer(),
            sa.ForeignKey('users.id', ondelete='SET NULL'),
            nullable=True,
        ),
        sa.Column('reason', sa.Text(), nullable=False, server_default=''),
        sa.Column(
            'status',
            sa.String(length=24),
            nullable=False,
            server_default='offen',
        ),
        sa.Column('processed_at', sa.DateTime(), nullable=True),
        sa.Column(
            'processed_by',
            sa.Integer(),
            sa.ForeignKey('users.id', ondelete='SET NULL'),
            nullable=True,
        ),
        sa.CheckConstraint(
            "status IN ('offen','bearbeitet','stripe-erstattet','abgelehnt')",
            name='ck_refund_requests_status',
        ),
    )
    op.create_index('ix_refund_requests_org_id', 'refund_requests', ['org_id'])
    op.create_index(
        'ix_refund_requests_org_status',
        'refund_requests',
        ['org_id', 'status'],
    )


def downgrade() -> None:
    op.drop_index('ix_refund_requests_org_status', table_name='refund_requests')
    op.drop_index('ix_refund_requests_org_id', table_name='refund_requests')
    op.drop_table('refund_requests')
