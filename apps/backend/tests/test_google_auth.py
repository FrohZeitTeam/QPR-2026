"""Tests für Google-Login (Sign in with Google).

Die ID-Token-Verifikation (`verify_id_token`) wird gemockt — wir testen die
Anwendungslogik: Login bestehender Nutzer, needs_onboarding für neue, Org-
Registrierung mit Google (ohne Passwort, E-Mail vorbestätigt) und die Sperre
des Passwort-Logins für reine Google-Konten.
"""

from __future__ import annotations

import pytest

from app.models.user import User
from app.repositories.user_repository import get_user_by_email_global
from app.services import google_auth_service


_CLAIMS = {
    "sub": "google-sub-123",
    "email": "chefin@beispiel-pflege.de",
    "email_verified": True,
    "given_name": "Petra",
    "family_name": "Berg",
    "iss": "https://accounts.google.com",
}


@pytest.fixture
def fake_google(monkeypatch):
    monkeypatch.setattr(google_auth_service, "verify_id_token", lambda credential: dict(_CLAIMS))


def test_google_login_unknown_user_needs_onboarding(client, fake_google):
    r = client.post("/auth/google", json={"credential": "tok"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["needs_onboarding"] is True
    assert body["email"] == _CLAIMS["email"]
    assert body["first_name"] == "Petra"


def test_google_onboarding_creates_passwordless_verified_user(client, db_session, fake_google):
    r = client.post(
        "/api/org/onboard-google",
        json={
            "credential": "tok", "org_name": "Beispiel Pflege", "pruefteil": "1a",
            "agb_accepted": True, "avv_accepted": True,
        },
    )
    assert r.status_code == 201, r.text
    user = get_user_by_email_global(db_session, _CLAIMS["email"])
    assert user is not None
    assert user.auth_provider == "google"
    assert user.password_hash is None
    assert user.google_sub == "google-sub-123"
    assert user.verified_email_at is not None      # Google liefert email_verified
    assert user.role == "inhaber"


def test_google_login_existing_user_sets_cookie(client, db_session, fake_google):
    # Erst registrieren …
    client.post(
        "/api/org/onboard-google",
        json={
            "credential": "tok", "org_name": "Beispiel Pflege", "pruefteil": "1a",
            "agb_accepted": True, "avv_accepted": True,
        },
    )
    # … dann erneut „Mit Google anmelden" → Login (kein needs_onboarding).
    r = client.post("/auth/google", json={"credential": "tok"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert "needs_onboarding" not in body
    assert body["user"]["email"] == _CLAIMS["email"]
    assert client.cookies.get("qpr_access")


def test_google_onboarding_without_consent_is_422(client, fake_google):
    # Direkter API-Aufruf ohne Zustimmung darf KEIN Konto anlegen (Server-Gate).
    r = client.post(
        "/api/org/onboard-google",
        json={"credential": "tok", "org_name": "Ohne Zustimmung", "pruefteil": "1a"},
    )
    assert r.status_code == 422, r.text


def test_password_login_blocked_for_google_only_account(client, db_session, fake_google):
    client.post(
        "/api/org/onboard-google",
        json={
            "credential": "tok", "org_name": "Beispiel Pflege", "pruefteil": "1a",
            "agb_accepted": True, "avv_accepted": True,
        },
    )
    r = client.post("/auth/login", json={"email": _CLAIMS["email"], "password": "irgendwas123"})
    assert r.status_code == 401, r.text
    assert "Google" in r.json()["detail"]
