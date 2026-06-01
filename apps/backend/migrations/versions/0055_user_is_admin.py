"""users.is_admin — R&D-Whitelist-Flag (R&D-Team statt org-Inhaber).

Revision ID: 0055
Revises: 0054
Create Date: 2026-06-01 12:00:00.000000

Hintergrund
-----------
`role` (inhaber|qmb|pflegekraft) beschreibt die Org-Rolle und ist fuer JEDEN
Kunden gesetzt. Der R&D-Admin-Bereich (/api/admin/research, kuenftig weitere)
soll aber NUR einer kleinen Whitelist aus dem R&D-Team zugaenglich sein.

Wir trennen daher die org-interne Rolle ("inhaber") von der globalen
Plattform-Berechtigung ("is_admin"). Per Default `false`; das Setzen passiert
ausschliesslich serverseitig (admin_bootstrap via ENV-Whitelist, siehe
services/admin_bootstrap.py). Keine API setzt das Flag.

Index
-----
Wir verzichten bewusst auf einen Index: das Flag wird im Hot-Path (require_admin)
ueber den primaer-key-Lookup des Users gelesen, nicht ueber WHERE is_admin=...
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = '0055'
down_revision: Union[str, None] = '0054'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'users',
        sa.Column(
            'is_admin',
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    op.drop_column('users', 'is_admin')
