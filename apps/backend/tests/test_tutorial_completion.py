"""Tests für den Tutorial-Wizard (Issue #299).

- GET /api/me/tutorial-completion nach Registrierung → completed=false.
- PUT /api/me/tutorial-completion mit use_case → completed=true + completed_at.
- PUT mit completed=false → Reset-Mode (alle drei Felder zurück).
- /api/me liefert tutorial_completed und tutorial_use_case im Body.
- Auth-Gate: ohne Login → 401/403.
- 422 wenn completed=true ohne use_case.
"""
from __future__ import annotations

from fastapi.testclient import TestClient


_ONBOARD = {
    "org_name": "Pflegedienst Wizard GmbH",
    "pruefteil": "1a",
    "email": "inhaber@wizard.de",
    "password": "verysecret123",
    "first_name": "Wanda",
    "last_name": "Wizard",
    "agb_accepted": True,
    "avv_accepted": True,
}


def _onboard(client: TestClient) -> None:
    r = client.post("/api/org/onboard", json=_ONBOARD)
    assert r.status_code == 201, r.text


# ─── Schema/Migration Smoke ───────────────────────────────────────────────────

def test_user_model_has_tutorial_columns(db_session):
    """Migration 0058: alle drei Spalten existieren am User-Modell."""
    from app.models.user import User

    cols = User.__table__.columns
    assert "tutorial_completed" in cols
    assert "tutorial_use_case" in cols
    assert "tutorial_completed_at" in cols

    assert cols["tutorial_completed"].nullable is False
    assert cols["tutorial_use_case"].nullable is True
    assert cols["tutorial_completed_at"].nullable is True


# ─── GET nach Registrierung ───────────────────────────────────────────────────

def test_get_tutorial_completion_default(client):
    """Frisch onboardeter User → completed=false, use_case=None."""
    _onboard(client)
    r = client.get("/api/me/tutorial-completion")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["completed"] is False
    assert body["use_case"] is None
    assert body["completed_at"] is None


def test_get_me_returns_tutorial_fields_default(client):
    """/api/me liefert tutorial_completed=false, tutorial_use_case=None."""
    _onboard(client)
    r = client.get("/api/me")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["tutorial_completed"] is False
    assert body["tutorial_use_case"] is None


# ─── PUT setzt Wizard auf "abgeschlossen" ─────────────────────────────────────

def test_put_tutorial_completion_marks_completed(client):
    """PUT mit use_case=md-prep → completed=true, completed_at gesetzt."""
    _onboard(client)

    r = client.put(
        "/api/me/tutorial-completion",
        json={"use_case": "md-prep", "completed": True},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["completed"] is True
    assert body["use_case"] == "md-prep"
    assert body["completed_at"] is not None

    # Folge-GET zeigt persistierten Status
    r2 = client.get("/api/me/tutorial-completion")
    assert r2.status_code == 200
    body2 = r2.json()
    assert body2["completed"] is True
    assert body2["use_case"] == "md-prep"
    assert body2["completed_at"] is not None

    # /api/me reflektiert ebenfalls
    r3 = client.get("/api/me")
    assert r3.json()["tutorial_completed"] is True
    assert r3.json()["tutorial_use_case"] == "md-prep"


def test_put_tutorial_completion_accepts_all_use_cases(client):
    """Alle fünf erlaubten Use-Case-Slugs werden akzeptiert."""
    _onboard(client)
    for uc in ("md-prep", "compliance-laufend", "konkrete-frage", "vorlagen", "alles"):
        r = client.put(
            "/api/me/tutorial-completion",
            json={"use_case": uc, "completed": True},
        )
        assert r.status_code == 200, f"{uc}: {r.text}"
        assert r.json()["use_case"] == uc


def test_put_tutorial_completion_rejects_unknown_use_case(client):
    """Unbekannte Use-Case-Slugs → 422 (Pydantic-Literal-Validation)."""
    _onboard(client)
    r = client.put(
        "/api/me/tutorial-completion",
        json={"use_case": "frei-erfunden", "completed": True},
    )
    assert r.status_code == 422, r.text


def test_put_tutorial_completion_requires_use_case_when_completed(client):
    """completed=true ohne use_case → 422 mit sprechender Message."""
    _onboard(client)
    r = client.put(
        "/api/me/tutorial-completion",
        json={"completed": True},
    )
    assert r.status_code == 422, r.text


# ─── Reset-Mode ───────────────────────────────────────────────────────────────

def test_put_tutorial_completion_reset(client):
    """PUT mit completed=false setzt alle Felder zurück."""
    _onboard(client)

    # erst abschliessen
    r1 = client.put(
        "/api/me/tutorial-completion",
        json={"use_case": "alles", "completed": True},
    )
    assert r1.status_code == 200
    assert r1.json()["completed"] is True

    # dann reset
    r2 = client.put(
        "/api/me/tutorial-completion",
        json={"completed": False},
    )
    assert r2.status_code == 200, r2.text
    body = r2.json()
    assert body["completed"] is False
    assert body["use_case"] is None
    assert body["completed_at"] is None

    # Persistenz
    r3 = client.get("/api/me/tutorial-completion")
    assert r3.json() == {"completed": False, "use_case": None, "completed_at": None}


# ─── Auth-Gate ────────────────────────────────────────────────────────────────

def test_get_tutorial_completion_requires_auth(client):
    r = client.get("/api/me/tutorial-completion")
    assert r.status_code in (401, 403), r.text


def test_put_tutorial_completion_requires_auth(client):
    r = client.put(
        "/api/me/tutorial-completion",
        json={"use_case": "md-prep", "completed": True},
    )
    assert r.status_code in (401, 403), r.text
