"""P1 §9.1/§10 — Migration 0019 additiv & reversibel (SQLite).

Testet die 0019-Operationen (add_column reason/superseded_by_id + create_index)
isoliert über einen echten Alembic-Operations-Kontext gegen eine SQLite-Datei mit
einer minimalen org_facts-Tabelle im 0018-Zustand (ohne die neuen Spalten). Prüft:
upgrade fügt Spalten+Index hinzu, downgrade entfernt sie wieder restlos. Die
gesamte Migrationskette gegen SQLite ist nicht testbar (0018-Backfill nutzt now()),
daher wird gezielt die einzige Schemaänderung von P1 verifiziert.
"""

from __future__ import annotations

import importlib.util
import pathlib

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text


def _load_migration():
    path = (
        pathlib.Path(__file__).resolve().parents[1]
        / "migrations" / "versions" / "0019_org_fact_provenance.py"
    )
    spec = importlib.util.spec_from_file_location("mig_0019", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _org_facts_0018(engine):
    """Minimale org_facts-Tabelle im 0018-Zustand (vor 0019)."""
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE org_facts (
                    id INTEGER PRIMARY KEY,
                    org_id INTEGER NOT NULL,
                    fact_key VARCHAR(64) NOT NULL,
                    value_json JSON,
                    source VARCHAR(16) NOT NULL,
                    source_ref_id INTEGER,
                    confidence VARCHAR(8) NOT NULL DEFAULT 'explizit',
                    valid_at DATETIME NOT NULL,
                    created_at DATETIME NOT NULL,
                    updated_at DATETIME NOT NULL
                )
                """
            )
        )
        conn.execute(text("CREATE INDEX ix_org_facts_org_id ON org_facts (org_id)"))


def test_migration_0019_upgrade_then_downgrade(tmp_path):
    mig = _load_migration()
    assert mig.revision == "0019"
    assert mig.down_revision == "0018"

    db_url = f"sqlite:///{tmp_path / 'mig.db'}"
    engine = create_engine(db_url)
    _org_facts_0018(engine)

    # upgrade — 0019 nutzt das globale alembic.op; binde es an unseren Kontext.
    with engine.connect() as conn:
        ctx = MigrationContext.configure(conn)
        with Operations.context(ctx):
            mig.upgrade()
        conn.commit()

    insp = inspect(engine)
    cols = {c["name"] for c in insp.get_columns("org_facts")}
    assert "reason" in cols and "superseded_by_id" in cols
    idx = {ix["name"] for ix in insp.get_indexes("org_facts")}
    assert "ix_org_facts_org_factkey" in idx
    engine.dispose()

    # downgrade
    engine = create_engine(db_url)
    with engine.connect() as conn:
        ctx = MigrationContext.configure(conn)
        with Operations.context(ctx):
            mig.downgrade()
        conn.commit()

    insp = inspect(engine)
    cols = {c["name"] for c in insp.get_columns("org_facts")}
    assert "reason" not in cols and "superseded_by_id" not in cols
    idx = {ix["name"] for ix in insp.get_indexes("org_facts")}
    assert "ix_org_facts_org_factkey" not in idx
    assert insp.has_table("org_facts")  # Tabelle bleibt (nur 0019 zurückgerollt)
    engine.dispose()
