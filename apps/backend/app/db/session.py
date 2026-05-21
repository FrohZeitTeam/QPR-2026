from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.settings import settings

_is_sqlite = settings.database_url.startswith("sqlite")
_engine_kwargs = {"echo": settings.sql_echo, "pool_pre_ping": True}
if not _is_sqlite:
    _engine_kwargs.update(
        pool_size=20,
        max_overflow=40,
        pool_recycle=3600,
        pool_timeout=10,
    )

engine = create_engine(settings.database_url, **_engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
