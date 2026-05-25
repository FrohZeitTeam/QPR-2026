"""Tests für Org-Stammdaten, Rechtliche Vereinbarungen und Passwort-Funktionen."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.settings import settings

# ── Fixtures ──────────────────────────────────────────────────────────────────

_ONBOARD = {
    "org_name": "Pflegedienst Profil GmbH",
    "pruefteil": "1a",
    "email": "inhaber@profil.de",
    "password": "verysecret123",
    "first_name": "Hans",
    "last_name": "Profil",
    "agb_accepted": True,
    "avv_accepted": True,
}


@pytest.fixture()
def inhaber_client(client):
    """Onboardet die Profil-Org und gibt den Client (mit Inhaber-Cookies) zurück."""
    r = client.post("/api/org/onboard", json=_ONBOARD)
    assert r.status_code == 201, r.text
    return client


@pytest.fixture()
def pflegekraft_client(client, inhaber_client):
    """Legt einen Pflegekraft-User an und gibt einen separaten Client zurück."""
    # Inhaber legt Pflegekraft an
    r = inhaber_client.post(
        "/api/org/members/invite",
        json={
            "email": "pflegekraft@profil.de",
            "password": "verysecret123",
            "first_name": "Petra",
            "last_name": "Pflege",
            "role": "pflegekraft",
        },
    )
    assert r.status_code == 201, r.text

    # Neuer Client mit Pflegekraft-Session
    from app.db.session import get_db
    from app.main import app

    # Re-use same db override as client fixture provides
    pk_client = TestClient(app)
    # Login als Pflegekraft
    r2 = pk_client.post(
        "/auth/login",
        json={"email": "pflegekraft@profil.de", "password": "verysecret123"},
    )
    assert r2.status_code == 200, r2.text
    return pk_client


# ═════════════════════════════════════════════════════════════════════════════
# 1) Org-Stammdaten
# ═════════════════════════════════════════════════════════════════════════════

class TestOrgStammdaten:
    def test_patch_new_fields_as_inhaber(self, inhaber_client):
        """Inhaber kann neue Stammdaten-Felder setzen."""
        r = inhaber_client.patch(
            "/api/org",
            json={
                "legal_name": "Pflegedienst Profil GmbH & Co. KG",
                "rechtsform": "GmbH & Co. KG",
                "ust_id": "DE123456789",
                "register_no": "HRB 12345",
                "manager_name": "Hans Profil",
                "dsb_name": "Datenschutz Müller",
                "dsb_contact": "dsb@profil.de",
                "leitung_name": "PDL Profil",
                "leitung_qualifikation": "Pflegedienstleitung §71 SGB XI",
                "phone": "+49 30 123456",
                "website": "https://profil.de",
                "billing_email": "rechnung@profil.de",
                "billing_address": "Rechnungsstraße 1, 10115 Berlin",
            },
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["legal_name"] == "Pflegedienst Profil GmbH & Co. KG"
        assert data["rechtsform"] == "GmbH & Co. KG"
        assert data["ust_id"] == "DE123456789"
        assert data["register_no"] == "HRB 12345"
        assert data["manager_name"] == "Hans Profil"
        assert data["dsb_name"] == "Datenschutz Müller"
        assert data["dsb_contact"] == "dsb@profil.de"
        assert data["leitung_name"] == "PDL Profil"
        assert data["leitung_qualifikation"] == "Pflegedienstleitung §71 SGB XI"
        assert data["phone"] == "+49 30 123456"
        assert data["website"] == "https://profil.de"
        assert data["billing_email"] == "rechnung@profil.de"
        assert data["billing_address"] == "Rechnungsstraße 1, 10115 Berlin"

    def test_get_org_shows_new_fields(self, inhaber_client):
        """GET /api/org zeigt die gepatchten Felder."""
        inhaber_client.patch("/api/org", json={"leitung_name": "Test-PDL"})
        r = inhaber_client.get("/api/org")
        assert r.status_code == 200, r.text
        assert r.json()["leitung_name"] == "Test-PDL"

    def test_patch_as_pflegekraft_forbidden(self, pflegekraft_client):
        """Pflegekraft darf PATCH /api/org nicht aufrufen → 403."""
        r = pflegekraft_client.patch("/api/org", json={"legal_name": "Hacker"})
        assert r.status_code == 403, r.text

    def test_get_org_has_avv_accepted_field(self, inhaber_client):
        """GET /api/org enthält avv_accepted (initial false)."""
        r = inhaber_client.get("/api/org")
        assert r.status_code == 200
        assert "avv_accepted" in r.json()


# ═════════════════════════════════════════════════════════════════════════════
# 2) Rechtliche Vereinbarungen / AVV
# ═════════════════════════════════════════════════════════════════════════════

class TestAgreements:
    def test_agreements_accepted_after_onboarding(self, inhaber_client):
        """Nach dem Onboarding sind AVV/Datenschutz/AGB protokolliert (Checkbox-Flow
        bei der Registrierung): up_to_date=true, accepted_version gesetzt."""
        r = inhaber_client.get("/api/org/agreements")
        assert r.status_code == 200, r.text
        items = r.json()
        assert len(items) == 3
        for item in items:
            assert item["up_to_date"] is True
            assert item["accepted_version"] is not None

    def test_accept_wrong_version_returns_400(self, inhaber_client):
        """Falsche Version → 400."""
        r = inhaber_client.post(
            "/api/org/agreements/accept",
            json={"doc_type": "avv", "version": "1999.0"},
        )
        assert r.status_code == 400, r.text

    def test_accept_avv_correct_version(self, inhaber_client):
        """Korrekte AVV-Version annehmen → 201, anschließend up_to_date=true."""
        current_ver = settings.current_avv_version
        r = inhaber_client.post(
            "/api/org/agreements/accept",
            json={"doc_type": "avv", "version": current_ver},
        )
        assert r.status_code == 201, r.text

        # Status prüfen
        r2 = inhaber_client.get("/api/org/agreements")
        assert r2.status_code == 200
        avv_item = next(i for i in r2.json() if i["doc_type"] == "avv")
        assert avv_item["up_to_date"] is True
        assert avv_item["accepted_version"] == current_ver
        assert avv_item["accepted_at"] is not None

    def test_avv_accepted_flag_on_org_endpoint(self, inhaber_client):
        """Nach AVV-Annahme zeigt GET /api/org avv_accepted=true."""
        current_ver = settings.current_avv_version
        r = inhaber_client.post(
            "/api/org/agreements/accept",
            json={"doc_type": "avv", "version": current_ver},
        )
        assert r.status_code == 201

        r2 = inhaber_client.get("/api/org")
        assert r2.status_code == 200
        assert r2.json()["avv_accepted"] is True

    def test_accept_as_pflegekraft_forbidden(self, pflegekraft_client):
        """Pflegekraft darf keine Vereinbarungen annehmen → 403."""
        r = pflegekraft_client.post(
            "/api/org/agreements/accept",
            json={"doc_type": "avv", "version": settings.current_avv_version},
        )
        assert r.status_code == 403, r.text

    def test_accept_all_three_types(self, inhaber_client):
        """Alle drei Dokument-Typen können angenommen werden."""
        for doc_type, ver_attr in [
            ("avv", "current_avv_version"),
            ("agb", "current_agb_version"),
            ("datenschutz", "current_privacy_version"),
        ]:
            ver = getattr(settings, ver_attr)
            r = inhaber_client.post(
                "/api/org/agreements/accept",
                json={"doc_type": doc_type, "version": ver},
            )
            assert r.status_code == 201, f"{doc_type}: {r.text}"

        # Alle up_to_date
        r2 = inhaber_client.get("/api/org/agreements")
        for item in r2.json():
            assert item["up_to_date"] is True, f"{item['doc_type']} not up_to_date"


# ═════════════════════════════════════════════════════════════════════════════
# 3) Passwort ändern (eingeloggt)
# ═════════════════════════════════════════════════════════════════════════════

class TestChangePassword:
    def test_wrong_current_password_returns_400(self, inhaber_client):
        """Falsches aktuelles Passwort → 400."""
        r = inhaber_client.post(
            "/api/me/change-password",
            json={"current_password": "falsch12345", "new_password": "neuespasswort99"},
        )
        assert r.status_code == 400, r.text

    def test_change_password_success(self, inhaber_client):
        """Passwort erfolgreich ändern, dann Login mit neuem Passwort möglich."""
        r = inhaber_client.post(
            "/api/me/change-password",
            json={
                "current_password": _ONBOARD["password"],
                "new_password": "neuesgeheimnis99",
            },
        )
        assert r.status_code == 200, r.text
        assert r.json()["ok"] is True

        # Login mit neuem Passwort muss klappen
        r2 = inhaber_client.post(
            "/auth/login",
            json={"email": _ONBOARD["email"], "password": "neuesgeheimnis99"},
        )
        assert r2.status_code == 200, r2.text

    def test_change_password_revokes_old_sessions(self, client):
        """Nach Passwort-Änderung sind alte Refresh-Sessions revoked."""
        # Onboard und einloggen
        client.post("/api/org/onboard", json=_ONBOARD)

        # Einen weiteren Login durchführen (damit 2 Sessions existieren)
        r_login2 = client.post(
            "/auth/login",
            json={"email": _ONBOARD["email"], "password": _ONBOARD["password"]},
        )
        assert r_login2.status_code == 200

        # Passwort ändern (löscht alle Refresh-Sessions)
        r_change = client.post(
            "/api/me/change-password",
            json={
                "current_password": _ONBOARD["password"],
                "new_password": "neuesgeheimnis99",
            },
        )
        assert r_change.status_code == 200

        # Refresh (mit jetzt revociertem Token) muss scheitern
        r_refresh = client.post("/auth/refresh")
        assert r_refresh.status_code in (401, 403), r_refresh.text


# ═════════════════════════════════════════════════════════════════════════════
# 4) Passwort-Reset (Forgot / Reset)
# ═════════════════════════════════════════════════════════════════════════════

class TestForgotResetPassword:
    def test_forgot_password_existing_email_returns_200(self, inhaber_client):
        """Existierende E-Mail → immer 200 (keine Enumeration)."""
        r = inhaber_client.post(
            "/auth/forgot-password",
            json={"email": _ONBOARD["email"]},
        )
        assert r.status_code == 200, r.text
        assert r.json()["ok"] is True

    def test_forgot_password_nonexistent_email_returns_200(self, inhaber_client):
        """Nicht-existierende E-Mail → auch 200 (keine Enumeration)."""
        r = inhaber_client.post(
            "/auth/forgot-password",
            json={"email": "nichtda@example.com"},
        )
        assert r.status_code == 200, r.text
        assert r.json()["ok"] is True

    def test_reset_with_valid_token(self, client, db_session):
        """Gültiger Token → neues Passwort wirkt, Login möglich."""
        # Onboard
        client.post("/api/org/onboard", json=_ONBOARD)

        # Token erzeugen
        import secrets as _secrets
        from datetime import datetime, timedelta
        from app.repositories.password_reset_repository import create_reset_token
        from app.repositories.user_repository import get_user_by_email_global

        user = get_user_by_email_global(db_session, _ONBOARD["email"])
        assert user is not None
        token = _secrets.token_urlsafe(32)
        create_reset_token(
            db_session,
            user_id=user.id,
            token=token,
            expires_at=datetime.utcnow() + timedelta(minutes=30),
        )

        # Reset durchführen
        r = client.post(
            "/auth/reset-password",
            json={"token": token, "new_password": "resetpasswort99"},
        )
        assert r.status_code == 200, r.text
        assert r.json()["ok"] is True

        # Login mit neuem Passwort
        r2 = client.post(
            "/auth/login",
            json={"email": _ONBOARD["email"], "password": "resetpasswort99"},
        )
        assert r2.status_code == 200, r2.text

    def test_reset_with_expired_token_returns_400(self, client, db_session):
        """Abgelaufener Token → 400."""
        client.post("/api/org/onboard", json=_ONBOARD)

        import secrets as _secrets
        from datetime import datetime, timedelta
        from app.repositories.password_reset_repository import create_reset_token
        from app.repositories.user_repository import get_user_by_email_global

        user = get_user_by_email_global(db_session, _ONBOARD["email"])
        token = _secrets.token_urlsafe(32)
        # bereits abgelaufen
        create_reset_token(
            db_session,
            user_id=user.id,
            token=token,
            expires_at=datetime.utcnow() - timedelta(minutes=1),
        )

        r = client.post(
            "/auth/reset-password",
            json={"token": token, "new_password": "resetpasswort99"},
        )
        assert r.status_code == 400, r.text

    def test_reset_with_used_token_returns_400(self, client, db_session):
        """Bereits genutzter Token → 400."""
        client.post("/api/org/onboard", json=_ONBOARD)

        import secrets as _secrets
        from datetime import datetime, timedelta
        from app.repositories.password_reset_repository import create_reset_token, mark_used, get_reset_token_by_value
        from app.repositories.user_repository import get_user_by_email_global

        user = get_user_by_email_global(db_session, _ONBOARD["email"])
        token = _secrets.token_urlsafe(32)
        entry = create_reset_token(
            db_session,
            user_id=user.id,
            token=token,
            expires_at=datetime.utcnow() + timedelta(minutes=30),
        )
        mark_used(db_session, entry)

        r = client.post(
            "/auth/reset-password",
            json={"token": token, "new_password": "resetpasswort99"},
        )
        assert r.status_code == 400, r.text

    def test_reset_with_invalid_token_returns_400(self, client):
        """Komplett ungültiger Token → 400."""
        client.post("/api/org/onboard", json=_ONBOARD)
        r = client.post(
            "/auth/reset-password",
            json={"token": "nichtexistierend", "new_password": "resetpasswort99"},
        )
        assert r.status_code == 400, r.text

    def test_reset_revokes_all_sessions(self, client, db_session):
        """Nach Reset sind alle Refresh-Sessions revoked."""
        client.post("/api/org/onboard", json=_ONBOARD)

        import secrets as _secrets
        from datetime import datetime, timedelta
        from app.repositories.password_reset_repository import create_reset_token
        from app.repositories.user_repository import get_user_by_email_global

        user = get_user_by_email_global(db_session, _ONBOARD["email"])
        token = _secrets.token_urlsafe(32)
        create_reset_token(
            db_session,
            user_id=user.id,
            token=token,
            expires_at=datetime.utcnow() + timedelta(minutes=30),
        )

        r = client.post(
            "/auth/reset-password",
            json={"token": token, "new_password": "resetpasswort99"},
        )
        assert r.status_code == 200

        # Refresh muss fehlschlagen
        r_refresh = client.post("/auth/refresh")
        assert r_refresh.status_code in (401, 403), r_refresh.text
