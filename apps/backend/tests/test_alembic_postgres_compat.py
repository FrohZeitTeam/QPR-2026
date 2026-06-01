"""End-to-End-Migrations-Test gegen ein echtes Postgres.

Hintergrund (Issue: Migration 0046 ging unbemerkt durch CI):
    Die Pytest-Suite läuft sonst gegen SQLite (siehe conftest.py) — d. h.
    Postgres-spezifische DDL (ENUM-Typen, partielle UNIQUE-Indexe, JSONB,
    Constraint-Reihenfolgen) wird *nie* angefasst. Eine Migration kann auf
    SQLite und in den Unit-Tests grün sein und auf Prod beim Hochfahren des
    Containers crashen — genau das ist mit 0046 passiert (Crash-Loop, 7 h
    unbemerkt).

Dieser Test fährt ALLE Alembic-Migrationen sequenziell gegen eine leere,
echte Postgres-Instanz hoch. Er ist DAS Gate, das einen 0046-artigen Bug
abfängt, bevor er Prod erreicht.

Verfügbarkeit:
    * In CI: zwingend (siehe .github/workflows/deploy.yml — startet einen
      `services: postgres` Container und setzt QPR_RUN_PG_MIGRATIONS=1).
    * Lokal: skipped, wenn weder QPR_TEST_PG_URL noch eine erreichbare
      lokale Postgres-Instanz da ist. Niemand muss extra Docker installieren,
      nur um die Suite grün zu kriegen.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

# Pfade — der Test wird aus apps/backend ausgeführt (siehe deploy.yml).
_BACKEND_DIR = Path(__file__).resolve().parents[1]
_ALEMBIC_INI = _BACKEND_DIR / "alembic.ini"


def _resolve_pg_url() -> str | None:
    """Liefert eine Postgres-DSN, falls verfügbar — sonst None (= skip)."""
    # 1) Explizit gesetzte URL hat Vorrang (z. B. testcontainers oder CI).
    url = os.environ.get("QPR_TEST_PG_URL")
    if url:
        return url
    # 2) In CI ohne explizite URL: GitHub-Actions-Standard.
    if os.environ.get("QPR_RUN_PG_MIGRATIONS") == "1":
        return "postgresql+psycopg2://postgres:postgres@localhost:5432/postgres"
    return None


_PG_URL = _resolve_pg_url()


def _pg_reachable(url: str) -> bool:
    """Best-effort-Probe — verhindert kryptische Fehler, wenn Postgres fehlt."""
    try:
        from sqlalchemy import create_engine, text

        eng = create_engine(url, pool_pre_ping=True)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        eng.dispose()
        return True
    except Exception:  # noqa: BLE001
        return False


# Skip-Reason VOR der Test-Function ausrechnen — sonst läuft pytest die
# Connection-Probe bei jedem Sammeln auch ohne URL.
_SKIP_REASON: str | None
if _PG_URL is None:
    _SKIP_REASON = (
        "Kein Postgres verfügbar (QPR_TEST_PG_URL nicht gesetzt). "
        "In CI ist der Test required (siehe .github/workflows/deploy.yml)."
    )
elif not _pg_reachable(_PG_URL):
    _SKIP_REASON = f"Postgres unter {_PG_URL} nicht erreichbar."
else:
    _SKIP_REASON = None


@pytest.mark.skipif(_SKIP_REASON is not None, reason=_SKIP_REASON or "")
def test_alembic_upgrade_head_on_postgres() -> None:
    """Fährt sämtliche Migrationen auf einer leeren Postgres-DB hoch.

    Erfolgt KEIN Downgrade — wir wollen explizit das einseitige Hochfahren
    testen, weil Prod auch nur ein hochfährt. (Ein separater Test könnte
    `downgrade -1` für die jüngste Migration prüfen; nicht Teil dieses Quick-
    Wins.)
    """
    assert _PG_URL is not None  # für mypy/lesbarkeit; skip greift sonst

    # Alembic so konfigurieren, dass es gegen unser Test-Postgres läuft.
    # Wir gehen NICHT über Settings, sondern setzen die URL direkt im Config-
    # Objekt — so wird die Prozess-globale Settings-Instanz nicht angefasst
    # (würde andere Tests verfälschen).
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, text

    # Saubere Schemafläche — falls ein vorheriger Lauf etwas zurückließ.
    admin_engine = create_engine(_PG_URL)
    with admin_engine.begin() as conn:
        conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
    admin_engine.dispose()

    cfg = Config(str(_ALEMBIC_INI))
    cfg.set_main_option("script_location", str(_BACKEND_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", _PG_URL)
    # WICHTIG: alembic/env.py liest settings.database_url; in echtem Prod-
    # Lauf wäre das DIE Quelle. Für den Test überschreiben wir die ENV-Var,
    # damit das env.py-Skript die Test-DB nutzt. (env.py wird beim
    # command.upgrade() neu importiert.)
    prev = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = _PG_URL
    try:
        command.upgrade(cfg, "head")
    finally:
        if prev is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = prev

    # Sanity: alembic_version-Tabelle existiert und enthält einen Eintrag.
    eng = create_engine(_PG_URL)
    with eng.connect() as conn:
        row = conn.execute(text("SELECT version_num FROM alembic_version")).first()
        assert row is not None, "alembic_version leer — Migration lief nicht durch."
    eng.dispose()
