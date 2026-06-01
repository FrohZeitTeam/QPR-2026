"""Atlas-Performance: Composite-Indexe auf org_pflicht_status (Issue #223).

Revision ID: 0051
Revises: 0050
Create Date: 2026-06-01 20:00:00.000000

Hintergrund
-----------
Die Atlas-Cockpit-Endpunkte schießen pro Render mehrere Queries gegen
``org_pflicht_status`` ab:

* ``get_by_org(org_id)`` für ``/relevante-pflichten`` und ``/score``
  und ``/calendar`` — N1 + N2-Read-Pfad.
* ``get(org_id, pflicht_id)`` im ``upsert``-Loop des Inferenz-Runs (eine
  Lookup pro evaluierter Pflicht — bei 200+ Pflichten relevant).
* Audit-/Filter-Sweeps die nach Quelle filtern (z.B. „nur User-Overrides
  dieser Org" für Score-Brüche oder Erklärungs-Banner).

Die heutige Schema-Lage:

* ``org_id`` ist Einzel-Index (Spalte ``index=True`` im Modell)
* ``pflicht_id`` ist Einzel-Index (dito)
* ``uq_org_pflicht`` (UNIQUE org_id+pflicht_id) — Postgres legt dafür
  AUTO einen Index an (UNIQUE → btree); SQLite ebenfalls. Trotzdem
  ergänzen wir hier einen explizit benannten ``ix_org_pflicht_status_org_pflicht``-
  Composite-Index. Grund:

  1) Sichtbarkeit im Schema-Inventar (Migrations-konformes Naming).
  2) Idempotenter Rebuild ohne UNIQUE-Constraint-Komplikationen — falls
     wir später partial-Indexe oder INCLUDE-Kolumnen draufpacken wollen.
  3) Tests können die Existenz prüfen, ohne die UNIQUE-Index-Heuristik
     der jeweiligen Engine erraten zu müssen.

Zusätzlich neu: ``ix_org_pflicht_status_org_quelle (org_id, status_quelle)``
— dient dem Filter „nur Inferenz-Status / nur Overrides einer Org".

Idempotenz
----------
``if_not_exists=True`` beim Create — falls die Indexe in einer Umgebung
über ``Base.metadata.create_all`` (z.B. SQLite-Test-DB) schon angelegt
wurden, kollidieren wir nicht. Downgrade droppt defensiv mit
``if_exists=True``.
"""
from typing import Sequence, Union

from alembic import op


revision: str = '0051'
down_revision: Union[str, None] = '0050'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_TABLE = "org_pflicht_status"
_NEW_INDEXES: tuple[tuple[str, list[str]], ...] = (
    ("ix_org_pflicht_status_org_pflicht", ["org_id", "pflicht_id"]),
    ("ix_org_pflicht_status_org_quelle", ["org_id", "status_quelle"]),
)


def upgrade() -> None:
    for name, cols in _NEW_INDEXES:
        op.create_index(name, _TABLE, cols, if_not_exists=True)


def downgrade() -> None:
    for name, _cols in _NEW_INDEXES:
        op.drop_index(name, table_name=_TABLE, if_exists=True)
