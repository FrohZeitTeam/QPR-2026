"""Mappe-Share — Domain-Allowlist + Two-Step-Confirm + Versand-Status (Issue #240).

Revision ID: 0034
Revises: 0033
Create Date: 2026-05-30 17:00:00.000000

Hintergrund
-----------
Hansen R13-4: Heute reicht ein Tippfehler in der Empfängeradresse, damit eine
volle Patientenmappe 7 Tage lang an einer falschen, fremden E-Mail-Adresse
landet — Art.-9-DSGVO-Risiko. Drei zusätzliche Sicherheitsschichten:

1. **Domain-Allowlist** für vertrauenswürdige MD-/IKK-Domains. Wer nicht
   auf der Liste steht, bekommt zuerst eine Confirm-Mail mit einem Klick
   („Ich bin der berechtigte Empfänger") — erst nach Klick wird die echte
   Download-Mail generiert.
2. **Two-Step-Confirm-Token** (``confirm_token``): nicht-trusted Empfänger
   erhalten erst nach Klick ein gültiges ``signed_token``. Bis dahin ist
   ``recipient_confirmed_at`` NULL und der Download-Endpoint liefert 403.
3. **Versand-Status** wird nicht mehr stumm geschluckt — ``email_sent_at``,
   ``email_failed_at``, ``email_error`` machen sichtbar, ob die Mail
   tatsächlich rausging oder SMTP gestorben ist.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0034'
down_revision: Union[str, None] = '0033'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Two-Step-Confirm
    op.add_column(
        'mappe_shares',
        sa.Column('confirm_token', sa.String(length=128), nullable=True),
    )
    op.add_column(
        'mappe_shares',
        sa.Column('recipient_confirmed_at', sa.DateTime(), nullable=True),
    )
    op.create_index(
        'ix_mappe_shares_confirm_token',
        'mappe_shares',
        ['confirm_token'],
        unique=True,
    )
    # Versand-Status — nicht mehr stumm
    op.add_column(
        'mappe_shares',
        sa.Column('email_sent_at', sa.DateTime(), nullable=True),
    )
    op.add_column(
        'mappe_shares',
        sa.Column('email_failed_at', sa.DateTime(), nullable=True),
    )
    op.add_column(
        'mappe_shares',
        sa.Column('email_error', sa.Text(), nullable=True),
    )
    # signed_token wird für nicht-trusted Empfänger erst nach Confirm gesetzt
    # → muss optional werden. Bestand bleibt unverändert (alte Shares sind
    # immer trusted geboren, also haben weiterhin ein signed_token).
    with op.batch_alter_table('mappe_shares') as batch:
        batch.alter_column(
            'signed_token',
            existing_type=sa.String(length=128),
            nullable=True,
        )


def downgrade() -> None:
    with op.batch_alter_table('mappe_shares') as batch:
        batch.alter_column(
            'signed_token',
            existing_type=sa.String(length=128),
            nullable=False,
        )
    op.drop_column('mappe_shares', 'email_error')
    op.drop_column('mappe_shares', 'email_failed_at')
    op.drop_column('mappe_shares', 'email_sent_at')
    op.drop_index('ix_mappe_shares_confirm_token', table_name='mappe_shares')
    op.drop_column('mappe_shares', 'recipient_confirmed_at')
    op.drop_column('mappe_shares', 'confirm_token')
