"""In-Process-App + DB + Seed + Org-1a/1b-Fixtures für die PDF-QA.

Abgeleitet aus apps/backend/tests/conftest.py: eigene SQLite-Engine (StaticPool),
``Base.metadata.create_all``, ``dependency_overrides[get_db]`` und Onboarding zweier
Orgs (1a + 1b) via TestClient. Im Gegensatz zu den Tests wird *eine* Session über den
gesamten QA-Lauf gehalten, weil wir danach direkt mit Repositories arbeiten.

Voraussetzungen (siehe README): apps/backend/.venv aktiv und
``DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib`` gesetzt (WeasyPrint-Systembibliotheken).
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

# ── apps/backend auf den Importpfad legen ────────────────────────────────────
_BACKEND = Path(__file__).resolve().parents[2] / "apps" / "backend"
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))
# WeasyPrint/Seed-Pfade sind __file__-relativ; chdir schadet nicht und macht
# etwaige relative Template-Auflösung robust.
os.chdir(_BACKEND)

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.models  # noqa: F401,E402  — registriert alle Tabellen an Base.metadata
from app.core.rate_limit import limiter  # noqa: E402
from app.core.settings import settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.models.organization import Organization  # noqa: E402
from seed.seed_checklists import seed_from_files  # noqa: E402


@dataclass
class OrgFixture:
    pruefteil: str
    org_id: int
    user_id: int


_ONBOARD = {
    "1a": {
        "org_name": "QA Pflegedienst 1a GmbH",
        "pruefteil": "1a",
        "email": "qa-1a@example.com",
        "password": "verysecret123",
        "first_name": "Qa",
        "last_name": "Eins-A",
    },
    "1b": {
        "org_name": "QA Betreuungsdienst 1b GmbH",
        "pruefteil": "1b",
        "email": "qa-1b@example.com",
        "password": "verysecret123",
        "first_name": "Qa",
        "last_name": "Eins-B",
    },
}


def build_environment() -> tuple[Session, dict[str, OrgFixture]]:
    """Baut DB + geseedeten Katalog + zwei onboardete Orgs. Gibt (session, orgs) zurück.

    Bewusst KEINE echte Server-/Auth-Runde: deterministisch und reproduzierbar.
    """
    limiter.enabled = False
    settings.cookie_secure = False  # TestClient spricht HTTP

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False)()

    # Katalog seeden (1a + 1b, beide Versionen; neueste = aktiv)
    seed_from_files(session)

    from app.main import app

    def _override_get_db():
        yield session

    app.dependency_overrides[get_db] = _override_get_db

    orgs: dict[str, OrgFixture] = {}
    with TestClient(app) as client:
        for pruefteil, payload in _ONBOARD.items():
            resp = client.post("/api/org/onboard", json=payload)
            if resp.status_code != 201:
                raise RuntimeError(f"Onboard {pruefteil} fehlgeschlagen: {resp.status_code} {resp.text}")
            org = (
                session.query(Organization)
                .filter(Organization.pruefteil == pruefteil)
                .order_by(Organization.id.desc())
                .first()
            )
            user_id = resp.json().get("user", {}).get("id")
            orgs[pruefteil] = OrgFixture(pruefteil=pruefteil, org_id=org.id, user_id=user_id)

    app.dependency_overrides.clear()
    return session, orgs
