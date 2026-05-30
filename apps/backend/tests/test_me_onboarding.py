"""Tests für den Onboarding-Coach (Issue #232).

- Dismiss-Endpoint setzt das User-Flag dauerhaft auf true und ist idempotent.
- /api/me liefert das Flag im Response (Frontend liest es zum Initial-Render).
- Migration 0033 ist im Schema vorhanden (Spalte users.onboarding_coach_dismissed).
- Auth-Gate: ohne Login → 401.
"""
from __future__ import annotations

from fastapi.testclient import TestClient


_ONBOARD = {
    "org_name": "Pflegedienst Coach GmbH",
    "pruefteil": "1a",
    "email": "inhaber@coach.de",
    "password": "verysecret123",
    "first_name": "Carla",
    "last_name": "Coach",
    "agb_accepted": True,
    "avv_accepted": True,
}


def _onboard(client: TestClient) -> None:
    r = client.post("/api/org/onboard", json=_ONBOARD)
    assert r.status_code == 201, r.text


# ─── Schema/Migration Smoke ───────────────────────────────────────────────────

def test_user_model_has_onboarding_coach_column(db_session):
    """Migration 0033: Spalte onboarding_coach_dismissed existiert mit Default
    false. Smoke-Test über das ORM-Modell + frische SQLite-Tabelle aus conftest.
    """
    from app.models.user import User

    # ORM-Mapping enthält die Spalte
    assert "onboarding_coach_dismissed" in User.__table__.columns

    col = User.__table__.columns["onboarding_coach_dismissed"]
    assert col.nullable is False


# ─── /api/me liefert das Flag ─────────────────────────────────────────────────

def test_get_me_returns_onboarding_flag_default_false(client):
    """Frisch onboardeter User → Flag default false (Coach soll erscheinen)."""
    _onboard(client)
    r = client.get("/api/me")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["onboarding_coach_dismissed"] is False


# ─── Dismiss-Endpoint ─────────────────────────────────────────────────────────

def test_dismiss_endpoint_sets_flag(client):
    """POST /api/me/onboarding-coach/dismiss setzt das Flag auf true."""
    _onboard(client)

    r = client.post("/api/me/onboarding-coach/dismiss")
    assert r.status_code == 200, r.text
    assert r.json() == {"ok": True, "onboarding_coach_dismissed": True}

    # Folge-GET zeigt jetzt true
    r2 = client.get("/api/me")
    assert r2.status_code == 200
    assert r2.json()["onboarding_coach_dismissed"] is True


def test_dismiss_endpoint_is_idempotent(client):
    """Mehrfacher Aufruf bleibt 200, Flag bleibt true (kein Crash, kein Toggle)."""
    _onboard(client)

    r1 = client.post("/api/me/onboarding-coach/dismiss")
    assert r1.status_code == 200
    r2 = client.post("/api/me/onboarding-coach/dismiss")
    assert r2.status_code == 200
    assert r2.json()["onboarding_coach_dismissed"] is True

    r3 = client.get("/api/me")
    assert r3.json()["onboarding_coach_dismissed"] is True


def test_dismiss_requires_auth(client):
    """Ohne Login → 401 (oder 403, je nach Auth-Layer)."""
    r = client.post("/api/me/onboarding-coach/dismiss")
    assert r.status_code in (401, 403), r.text
