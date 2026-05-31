"""Org-Branding (Issue #264): logo_url + primary_color + secondary_color
+ header_text + footer_text auf organizations.

Hintergrund
-----------
Bislang trug die Org nur ein `logo_data_url` (Data-URL, in DB gehalten, für
PDF-Embedding via Migration 0015). Für das Cockpit-Branding (Header/Footer
und Farben in der Web-Oberfläche pro Träger/Standort) brauchen wir:

* logo_url           — Datei-Referenz unter `app/static/branding/{org_id}/…`
                      (kein Riesen-Data-URL im DB-Row; die alte logo_data_url
                       bleibt für PDF-Embedding bestehen — kein Breaking Change).
* primary_color      — Hex (#RRGGBB), z. B. „#0F62FE"
* secondary_color    — Hex (#RRGGBB)
* header_text        — kurzer Org-Headline-Text (Cockpit-Header)
* footer_text        — Impressum/Footer-Zeile pro Org
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0037'
down_revision: Union[str, None] = '0036'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('organizations') as batch:
        batch.add_column(sa.Column('logo_url', sa.String(length=500), nullable=True))
        batch.add_column(sa.Column('primary_color', sa.String(length=7), nullable=True))
        batch.add_column(sa.Column('secondary_color', sa.String(length=7), nullable=True))
        batch.add_column(sa.Column('header_text', sa.String(length=200), nullable=True))
        batch.add_column(sa.Column('footer_text', sa.String(length=500), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('organizations') as batch:
        batch.drop_column('footer_text')
        batch.drop_column('header_text')
        batch.drop_column('secondary_color')
        batch.drop_column('primary_color')
        batch.drop_column('logo_url')
