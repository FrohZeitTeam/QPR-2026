"""Test-Fixtures. SQLite in-memory pro Test, isolierte FastAPI-App, TestClient."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.rate_limit import limiter
from app.core.settings import settings
from app.db.base import Base
from app.db.session import get_db

# Models importieren, damit Base.metadata sie kennt.
import app.models  # noqa: F401

# slowapi-Rate-Limit in Tests komplett aus — sonst kollidieren parallele
# Login-Aufrufe von verschiedenen Tests, weil alle dieselbe TestClient-IP teilen.
limiter.enabled = False

# TestClient spricht HTTP; mit Secure-Cookies (Prod-Default) würden die
# Auth-Cookies nicht zurückgesendet. In Tests daher deaktivieren.
settings.cookie_secure = False

_ONBOARD_PAYLOAD = {
    "org_name": "Pflegedienst Muster GmbH",
    "pruefteil": "1a",
    "email": "inhaber@muster.de",
    "password": "verysecret123",
    "first_name": "Max",
    "last_name": "Muster",
    "agb_accepted": True,
    "avv_accepted": True,
}


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session):
    from app.main import app

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _mark_email_verified(db, email: str) -> None:
    """E-Mail-Verifikation in Tests direkt setzen (kein SMTP). Sonst greift das
    Upload-Gate (require_verified_email) und Bestandstests sähen 403."""
    from datetime import datetime
    from app.models.user import User

    u = db.query(User).filter(User.email == email).first()
    if u is not None and u.verified_email_at is None:
        u.verified_email_at = datetime.utcnow()
        db.commit()


@pytest.fixture()
def onboarded_org(client, db_session):
    """Onboardet eine Org und gibt das User-JSON zurück.

    TestClient hält die Cookies in seiner Session — Folge-Requests sind
    damit ohne weiteres authentifiziert. Der Inhaber wird als E-Mail-verifiziert
    markiert (Tests haben kein SMTP), damit das Upload-Gate nicht greift.
    """
    response = client.post("/api/org/onboard", json=_ONBOARD_PAYLOAD)
    assert response.status_code == 201, response.text
    _mark_email_verified(db_session, _ONBOARD_PAYLOAD["email"])
    return response.json()["user"]


@pytest.fixture()
def second_org_client(db_session):
    """Zweiter TestClient mit separater Cookie-Jar für Tenant-Isolations-Tests."""
    from app.main import app

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        response = c.post(
            "/api/org/onboard",
            json={
                "org_name": "Zweiter Pflegedienst GmbH",
                "pruefteil": "1b",
                "email": "inhaber@zweiter.de",
                "password": "verysecret123",
                "first_name": "Eva",
                "last_name": "Zweiter",
                "agb_accepted": True,
                "avv_accepted": True,
            },
        )
        assert response.status_code == 201, response.text
        _mark_email_verified(db_session, "inhaber@zweiter.de")
        yield c
    app.dependency_overrides.clear()
