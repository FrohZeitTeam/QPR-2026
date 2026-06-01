"""pflicht_delegations — Pflicht an MA delegieren mit Self-Service-Upload (Issue #260).

Revision ID: 0047
Revises: 0046
Create Date: 2026-06-01 16:00:00.000000

Hintergrund
-----------
Der QMB/Inhaber kann eine Pflicht (z. B. "Erste-Hilfe-Nachweis") an eine:n
konkrete:n Mitarbeiter:in delegieren. Statt der MA einen Vollkonto-Login
zu geben, generiert das System einen Token-Link
(``/upload/<token>``), den die Person per E-Mail erhaelt. Ueber diesen
Link kann sie OHNE Login ein PDF/Bild hochladen — Backend pruefst Token,
Token-Alter (max 14 Tage) und Dateigroesse (max 20 MB) und legt einen
Document-Eintrag in der richtigen Org an.

Konzept
-------
1. ``pflicht_delegations`` haelt PRO Delegation einen Eintrag. ``upload_token``
   ist 32-stelliger Hex-String (UUID4 ohne Bindestriche), per UNIQUE-Index
   eindeutig durchsuchbar.
2. Status-Flow:
   ``offen``        — gerade angelegt, E-Mail-Link verschickt
   ``hochgeladen``  — MA hat Datei hochgeladen, wartet auf QMB-Freigabe
   ``bestaetigt``   — QMB hat geprueft und ``dokument_id`` zugeordnet
3. ``dokument_id`` ist nullable: bei ``offen``/``hochgeladen`` nicht gesetzt;
   ab ``hochgeladen`` zeigt sie auf den frischen Document-Eintrag.

Tenant-Isolation
----------------
* ``org_id`` ist non-null FK auf ``organizations`` mit ``ON DELETE CASCADE``.
* Authentifizierte Endpoints lesen ``org_id`` AUSSCHLIESSLICH aus
  ``ctx.org_id`` — niemals aus Body/Path/Query.
* Public Token-Endpoints sind scope-loose (kein Login), aber resolve liefert
  die ``org_id`` aus der Delegations-Zeile selbst (Token = Tenant-Anchor).
* ``upload_token`` ist UNIQUE — keine Kollisionen, keine Brute-Force-Spielraeume
  (32 Hex = 128 Bit).

Revisions-Kette
---------------
Linear: 0045 → 0046 → 0047. Andere parallele Welle-5-Issues bauen auf 0047
auf (0048, 0049). Damit kein neues Multi-Head-Drama wie in Welle-4.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0047'
down_revision: Union[str, None] = '0046'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'pflicht_delegations',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'org_id',
            sa.Integer(),
            sa.ForeignKey('organizations.id', ondelete='CASCADE'),
            nullable=False,
        ),
        # Atlas-Pflicht-ID (String — Atlas ist read-only und liegt nicht in der DB)
        sa.Column('pflicht_id', sa.String(length=120), nullable=False),
        sa.Column(
            'mitarbeiter_id',
            sa.Integer(),
            sa.ForeignKey('staff_members.id', ondelete='CASCADE'),
            nullable=False,
        ),
        # 32 hex chars = 128 bit randomness (uuid4.hex)
        sa.Column('upload_token', sa.String(length=32), nullable=False),
        sa.Column(
            'status',
            sa.String(length=16),
            nullable=False,
            server_default='offen',
        ),
        sa.Column(
            'erstellt_am',
            sa.DateTime(),
            nullable=False,
            server_default=sa.text('CURRENT_TIMESTAMP'),
        ),
        sa.Column(
            'erstellt_durch',
            sa.Integer(),
            sa.ForeignKey('users.id', ondelete='SET NULL'),
            nullable=True,
        ),
        sa.Column('hochgeladen_am', sa.DateTime(), nullable=True),
        sa.Column('bestaetigt_am', sa.DateTime(), nullable=True),
        sa.Column(
            'bestaetigt_durch',
            sa.Integer(),
            sa.ForeignKey('users.id', ondelete='SET NULL'),
            nullable=True,
        ),
        sa.Column(
            'dokument_id',
            sa.Integer(),
            sa.ForeignKey('documents.id', ondelete='SET NULL'),
            nullable=True,
        ),
        sa.CheckConstraint(
            "status IN ('offen','hochgeladen','bestaetigt')",
            name='ck_pflicht_delegations_status',
        ),
        sa.UniqueConstraint(
            'upload_token', name='uq_pflicht_delegations_upload_token',
        ),
    )
    op.create_index(
        'ix_pflicht_delegations_org_id',
        'pflicht_delegations',
        ['org_id'],
    )
    op.create_index(
        'ix_pflicht_delegations_org_status',
        'pflicht_delegations',
        ['org_id', 'status'],
    )
    op.create_index(
        'ix_pflicht_delegations_mitarbeiter',
        'pflicht_delegations',
        ['mitarbeiter_id'],
    )


def downgrade() -> None:
    op.drop_index(
        'ix_pflicht_delegations_mitarbeiter',
        table_name='pflicht_delegations',
    )
    op.drop_index(
        'ix_pflicht_delegations_org_status',
        table_name='pflicht_delegations',
    )
    op.drop_index(
        'ix_pflicht_delegations_org_id',
        table_name='pflicht_delegations',
    )
    op.drop_table('pflicht_delegations')
