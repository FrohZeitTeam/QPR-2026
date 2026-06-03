import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool, text

from alembic import context

# Models importieren, damit Base.metadata alle Tabellen kennt.
import app.models  # noqa: F401

from app.core.settings import settings
from app.db.base import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# URL-Resolution (in dieser Reihenfolge):
# 1. RUNTIME-ENV `DATABASE_URL` — fuer Tests (test_alembic_postgres_compat
#    setzt sie nach Modul-Import; settings ist schon Singleton).
# 2. Bereits via Config gesetzte URL (z.B. command.upgrade(cfg, ...) mit
#    cfg.set_main_option vor Import).
# 3. settings.database_url — Default-Pfad fuer Prod-Boot via entrypoint.
_runtime_url = os.environ.get("DATABASE_URL")
if _runtime_url:
    config.set_main_option("sqlalchemy.url", _runtime_url)
elif not config.get_main_option("sqlalchemy.url"):
    config.set_main_option("sqlalchemy.url", settings.database_url)


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        # Migration-Härtung: kein langer Lock + Statement-Timeout. Bricht
        # lieber ab, als die App während eines Deploys einzufrieren.
        try:
            connection.execute(text("SET lock_timeout = '5s'"))
            connection.execute(text("SET statement_timeout = '60s'"))
            connection.commit()
        except Exception:  # noqa: BLE001
            try:
                connection.rollback()
            except Exception:  # noqa: BLE001
                pass

        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
