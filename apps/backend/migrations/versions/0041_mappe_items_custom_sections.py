"""mappe_items custom-sections — eigene Trennblaetter ohne Pflicht-Bindung (Issue #270).

Revision ID: 0041
Revises: 0040
Create Date: 2026-06-01 13:00:00.000000

Hintergrund
-----------
Inhaber wollen in der Mappe eigene Abschnitte/Trennblaetter anlegen, die NICHT
an einen Atlas-Pflicht-Slot gebunden sind (z.B. „Eigene Hausordnung",
„Hinweise fuer den MD-Pruefer"). Migration 0040 hat ``mappe_items`` als
atlas-gebundene Liste angelegt; diese Migration erweitert das Schema additiv
um drei Spalten, damit dasselbe Item-Konzept beide Typen tragen kann:

  * ``section_typ`` (default ``standard``) — diskriminiert atlas-gebundene
    Items (``standard``) von eigenen Abschnitten (``custom-section``).
  * ``custom_titel`` / ``custom_beschreibung`` — nullable, NUR fuer
    ``custom-section`` gesetzt. Bewusst eigene Spalten, damit ``title`` und
    ``content_html`` ihre Semantik fuer atlas-gebundene Items behalten und
    die Custom-Daten nicht versehentlich in die Pflicht-Rendering-Pipeline
    rutschen.

Tenant-Isolation
----------------
Aenderungen sind reine Spalten-Erweiterungen; die bestehende ``org_id``-
Tenant-Isolation aus 0040 bleibt unveraendert. Im API-Layer wird ``org_id``
ausschliesslich aus ``ctx.org_id`` (Cookie-Session) gelesen.

Backfill
--------
Alte Datensaetze (sofern in Bestand) bekommen via ``server_default='standard'``
und einem expliziten UPDATE-Statement den korrekten Typ — niemand verliert
seine atlas-Bindung.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0041'
down_revision: Union[str, Sequence[str], None] = '0040'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # SQLite kennt kein ALTER COLUMN — batch_alter_table noetig, falls spaeter
    # ein DEFAULT entfernt werden soll. Hier reicht ein simpler ADD COLUMN.
    op.add_column(
        'mappe_items',
        sa.Column(
            'section_typ',
            sa.String(length=32),
            nullable=False,
            server_default='standard',
        ),
    )
    op.add_column(
        'mappe_items',
        sa.Column('custom_titel', sa.String(length=200), nullable=True),
    )
    op.add_column(
        'mappe_items',
        sa.Column('custom_beschreibung', sa.Text(), nullable=True),
    )

    # Defensiver Backfill (idempotent): falls die server_default-Setzung
    # auf einer aelteren SQLite-Version nicht greift, setzen wir den Typ
    # explizit fuer alle Bestandszeilen.
    op.execute(
        "UPDATE mappe_items SET section_typ = 'standard' WHERE section_typ IS NULL"
    )


def downgrade() -> None:
    with op.batch_alter_table('mappe_items') as batch:
        batch.drop_column('custom_beschreibung')
        batch.drop_column('custom_titel')
        batch.drop_column('section_typ')
