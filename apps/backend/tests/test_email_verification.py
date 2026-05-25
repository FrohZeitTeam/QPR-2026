"""Tests für die E-Mail-Verifikation (sanftes Gate fürs Hochladen echter Daten).

SMTP ist in Tests aus → send_verification_email legt kein Token an; daher wird das
Token für den Bestätigungs-Pfad direkt über das Repository erzeugt.
"""

from __future__ import annotations

import io
from datetime import datetime, timedelta

import pytest

from app.models.user import User
from app.repositories import email_verification_repository as ev_repo

_PAYLOAD = {
    "org_name": "Verify Test GmbH",
    "pruefteil": "1a",
    "email": "verify@test.de",
    "password": "verysecret123",
    "first_name": "Vera",
    "last_name": "Verify",
    "agb_accepted": True,
    "avv_accepted": True,
}


@pytest.fixture()
def fresh_client(client):
    """Onboardet einen Inhaber OHNE E-Mail-Verifikation (Gate aktiv)."""
    r = client.post("/api/org/onboard", json=_PAYLOAD)
    assert r.status_code == 201, r.text
    return client


def _mint_token(db, email: str) -> str:
    user = db.query(User).filter(User.email == email).first()
    assert user is not None
    token = "tok_" + "x" * 36
    ev_repo.create_verification_token(
        db, user_id=user.id, token=token,
        expires_at=datetime.utcnow() + timedelta(hours=1),
    )
    return token


def _upload(client):
    return client.post(
        "/api/documents",
        files={"file": ("t.pdf", io.BytesIO(b"%PDF-1.4 test"), "application/pdf")},
        data={"title": "Test", "doc_type": "sonstiges"},
    )


class TestEmailVerificationGate:
    def test_me_initially_unverified(self, fresh_client):
        me = fresh_client.get("/api/me").json()
        assert me["verified_email"] is False

    def test_upload_blocked_when_unverified(self, fresh_client):
        resp = _upload(fresh_client)
        assert resp.status_code == 403, resp.text
        assert "E-Mail" in resp.json()["detail"]

    def test_verify_then_upload_allowed(self, fresh_client, db_session):
        token = _mint_token(db_session, _PAYLOAD["email"])
        r = fresh_client.post("/auth/verify-email", json={"token": token})
        assert r.status_code == 200, r.text

        me = fresh_client.get("/api/me").json()
        assert me["verified_email"] is True

        up = _upload(fresh_client)
        assert up.status_code in (200, 201), up.text

    def test_verify_bad_token_400(self, fresh_client):
        r = fresh_client.post("/auth/verify-email", json={"token": "tok_" + "z" * 36})
        assert r.status_code == 400

    def test_verify_token_single_use(self, fresh_client, db_session):
        token = _mint_token(db_session, _PAYLOAD["email"])
        assert fresh_client.post("/auth/verify-email", json={"token": token}).status_code == 200
        # Zweiter Versuch mit demselben Token → 400 (genutzt)
        assert fresh_client.post("/auth/verify-email", json={"token": token}).status_code == 400

    def test_resend_when_unverified_ok(self, fresh_client):
        r = fresh_client.post("/api/me/resend-verification")
        assert r.status_code == 200, r.text
        assert r.json()["ok"] is True
