"""Issue #220 — Migration 0050: partial UNIQUE-Indexe stripe_customer_id /
stripe_subscription_id mit Issue-konformen Namen (``uq_org_stripe_*``).

Strategie analog ``test_migration_0019.py``: Migration ueber echten
Alembic-Operations-Context gegen eine isolierte SQLite-Datei laufen
lassen — wir bauen das relevante Schema-Fragment (``organizations`` +
die zwei aus 0027 erwarteten alten Indexe) selbst auf, weil die volle
Migrationskette gegen SQLite nicht durchlaeuft (frueheres Backfill
nutzt ``now()`` etc.).

Verifiziert:
* Upgrade legt ``uq_org_stripe_customer`` + ``uq_org_stripe_subscription``
  an und entfernt die alten ``ix_orgs_stripe_*``-Indexe.
* Indexe sind UNIQUE.
* NULL-Werte verletzen den partial UNIQUE NICHT (mehrere Orgs ohne Abo).
* Doppelter NOT-NULL-Wert wirft IntegrityError.
* Downgrade dreht zurueck auf 0027-Namen.
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError


def _load_migration():
    path = (
        pathlib.Path(__file__).resolve().parents[1]
        / "migrations" / "versions" / "0050_stripe_ids_partial_unique.py"
    )
    spec = importlib.util.spec_from_file_location("mig_0050", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _organizations_pre_0050(engine) -> None:
    """Minimal-Schema im Zustand NACH 0027 (alte Indexnamen vorhanden)."""
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE organizations (
                    id INTEGER PRIMARY KEY,
                    name VARCHAR(200) NOT NULL,
                    pruefteil VARCHAR(2) NOT NULL,
                    stripe_customer_id VARCHAR(64),
                    stripe_subscription_id VARCHAR(64)
                )
                """
            )
        )
        # Alte 0027-Indexe — sollen durch 0050 ersetzt werden.
        conn.execute(
            text(
                "CREATE UNIQUE INDEX ix_orgs_stripe_customer_id "
                "ON organizations (stripe_customer_id) "
                "WHERE stripe_customer_id IS NOT NULL"
            )
        )
        conn.execute(
            text(
                "CREATE UNIQUE INDEX ix_orgs_stripe_subscription_id "
                "ON organizations (stripe_subscription_id) "
                "WHERE stripe_subscription_id IS NOT NULL"
            )
        )


def _run(migration_callable, engine) -> None:
    with engine.connect() as conn:
        ctx = MigrationContext.configure(conn)
        with Operations.context(ctx):
            migration_callable()
        conn.commit()


def test_migration_0050_revision_metadata():
    mig = _load_migration()
    assert mig.revision == "0050"
    assert mig.down_revision == "0049"


def test_migration_0050_upgrade_renames_indexes(tmp_path):
    mig = _load_migration()
    db_url = f"sqlite:///{tmp_path / 'mig.db'}"
    engine = create_engine(db_url)
    _organizations_pre_0050(engine)

    _run(mig.upgrade, engine)

    insp = inspect(engine)
    idx_by_name = {ix["name"]: ix for ix in insp.get_indexes("organizations")}

    # Neue Namen vorhanden, alt weg.
    assert "uq_org_stripe_customer" in idx_by_name
    assert "uq_org_stripe_subscription" in idx_by_name
    assert "ix_orgs_stripe_customer_id" not in idx_by_name
    assert "ix_orgs_stripe_subscription_id" not in idx_by_name

    # UNIQUE (SQLite gibt 1/0, daher truthy-Check statt `is True`).
    assert bool(idx_by_name["uq_org_stripe_customer"]["unique"]) is True
    assert bool(idx_by_name["uq_org_stripe_subscription"]["unique"]) is True
    engine.dispose()


def test_migration_0050_partial_unique_semantics(tmp_path):
    """Nach Upgrade: doppelte NOT-NULL-Werte werfen, NULLs sind frei."""
    mig = _load_migration()
    db_url = f"sqlite:///{tmp_path / 'mig.db'}"
    engine = create_engine(db_url)
    _organizations_pre_0050(engine)
    _run(mig.upgrade, engine)

    # Mehrere NULLs duerfen koexistieren.
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO organizations (name, pruefteil) VALUES "
                "('A', '1a'), ('B', '1a'), ('C', '1b')"
            )
        )

    # Doppelter stripe_customer_id muss werfen.
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO organizations (name, pruefteil, stripe_customer_id) "
                "VALUES ('X', '1a', 'cus_dup')"
            )
        )
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO organizations (name, pruefteil, stripe_customer_id) "
                    "VALUES ('Y', '1a', 'cus_dup')"
                )
            )

    # Analog stripe_subscription_id.
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO organizations (name, pruefteil, stripe_subscription_id) "
                "VALUES ('P', '1a', 'sub_dup')"
            )
        )
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO organizations (name, pruefteil, stripe_subscription_id) "
                    "VALUES ('Q', '1a', 'sub_dup')"
                )
            )
    engine.dispose()


def test_migration_0050_upgrade_idempotent_without_old_indexes(tmp_path):
    """Wenn 0027 nicht lief (alte Indexe fehlen), darf 0050 nicht crashen."""
    mig = _load_migration()
    db_url = f"sqlite:///{tmp_path / 'mig.db'}"
    engine = create_engine(db_url)
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE organizations (
                    id INTEGER PRIMARY KEY,
                    name VARCHAR(200) NOT NULL,
                    pruefteil VARCHAR(2) NOT NULL,
                    stripe_customer_id VARCHAR(64),
                    stripe_subscription_id VARCHAR(64)
                )
                """
            )
        )

    _run(mig.upgrade, engine)  # darf NICHT werfen — drop_index nutzt if_exists

    insp = inspect(engine)
    idx = {ix["name"] for ix in insp.get_indexes("organizations")}
    assert "uq_org_stripe_customer" in idx
    assert "uq_org_stripe_subscription" in idx
    engine.dispose()


def test_migration_0050_downgrade_restores_old_names(tmp_path):
    mig = _load_migration()
    db_url = f"sqlite:///{tmp_path / 'mig.db'}"
    engine = create_engine(db_url)
    _organizations_pre_0050(engine)
    _run(mig.upgrade, engine)

    _run(mig.downgrade, engine)

    insp = inspect(engine)
    idx = {ix["name"] for ix in insp.get_indexes("organizations")}
    assert "uq_org_stripe_customer" not in idx
    assert "uq_org_stripe_subscription" not in idx
    assert "ix_orgs_stripe_customer_id" in idx
    assert "ix_orgs_stripe_subscription_id" in idx
    engine.dispose()
