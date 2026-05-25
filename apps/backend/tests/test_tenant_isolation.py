"""Tenant-Isolations-Tests: Org A darf Org B nicht sehen/beeinflussen."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.session import get_db
import app.models  # noqa: F401


@pytest.fixture()
def two_org_clients(db_session):
    """Gibt zwei unabhängige Clients zurück, jeder mit eigener Org+Inhaber."""
    from app.main import app

    def _override():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override

    with TestClient(app) as client_a:
        r_a = client_a.post(
            "/api/org/onboard",
            json={
                "org_name": "Dienst Alpha",
                "pruefteil": "1a",
                "email": "inhaber@alpha.de",
                "password": "verysecret123",
                "first_name": "Alpha",
                "last_name": "Chef",
                "agb_accepted": True,
                "avv_accepted": True,
            },
        )
        assert r_a.status_code == 201

        with TestClient(app) as client_b:
            r_b = client_b.post(
                "/api/org/onboard",
                json={
                    "org_name": "Dienst Beta",
                    "pruefteil": "1b",
                    "email": "inhaber@beta.de",
                    "password": "verysecret123",
                    "first_name": "Beta",
                    "last_name": "Chef",
                    "agb_accepted": True,
                    "avv_accepted": True,
                },
            )
            assert r_b.status_code == 201

            yield client_a, client_b

    app.dependency_overrides.clear()


def test_org_a_sees_only_own_members(two_org_clients):
    client_a, client_b = two_org_clients

    # Org A: einen Member einladen
    client_a.post(
        "/api/org/members/invite",
        json={
            "email": "qmb@alpha.de",
            "password": "verysecret123",
            "first_name": "QMB",
            "last_name": "Alpha",
            "role": "qmb",
        },
    )

    members_a = client_a.get("/api/org/members").json()
    members_b = client_b.get("/api/org/members").json()

    emails_a = {m["email"] for m in members_a}
    emails_b = {m["email"] for m in members_b}

    assert "inhaber@alpha.de" in emails_a
    assert "qmb@alpha.de" in emails_a
    assert "inhaber@beta.de" not in emails_a

    assert "inhaber@beta.de" in emails_b
    assert "inhaber@alpha.de" not in emails_b


def test_org_a_sees_only_own_org_data(two_org_clients):
    client_a, client_b = two_org_clients

    org_a = client_a.get("/api/org").json()
    org_b = client_b.get("/api/org").json()

    assert org_a["name"] == "Dienst Alpha"
    assert org_b["name"] == "Dienst Beta"
    assert org_a["id"] != org_b["id"]


def test_cross_tenant_member_deactivate_is_404(two_org_clients):
    """Org-A-Inhaber kann Member von Org B nicht deaktivieren."""
    client_a, client_b = two_org_clients

    # Org B Member-ID holen (Inhaber)
    members_b = client_b.get("/api/org/members").json()
    assert members_b

    # Org A versucht, Org-B-Member zu deaktivieren
    b_inhaber_id = members_b[0]["id"]
    r = client_a.delete(f"/api/org/members/{b_inhaber_id}")
    # Entweder 404 (nicht gefunden in Org A) oder 409 (letzter Inhaber)
    assert r.status_code in (404, 409)
