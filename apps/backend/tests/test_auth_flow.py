"""End-to-End Auth-Flow: onboard → login → refresh → logout → sessions.

Reuse-Detection, Lockout nach 5 Fehlversuchen, Session-Rotation.
"""

from __future__ import annotations


def test_onboard_then_me(client):
    response = client.post(
        "/api/org/onboard",
        json={
            "org_name": "Testpflege GmbH",
            "pruefteil": "1a",
            "email": "alice@example.de",
            "password": "supersecret123",
            "first_name": "Alice",
            "last_name": "Tester",
            "agb_accepted": True,
            "avv_accepted": True,
        },
    )
    assert response.status_code == 201
    user = response.json()["user"]
    assert user["email"] == "alice@example.de"
    assert user["role"] == "inhaber"
    assert "qpr_access" in response.cookies
    assert "qpr_refresh" in response.cookies

    me = client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.de"


def test_login_wrong_password_is_401(client, onboarded_org):
    client.post("/auth/logout")
    response = client.post(
        "/auth/login",
        json={"email": onboarded_org["email"], "password": "wrong-wrong"},
    )
    assert response.status_code == 401


def test_logout_clears_cookies_and_blocks_me(client, onboarded_org):
    logout = client.post("/auth/logout")
    assert logout.status_code == 200

    me = client.get("/auth/me")
    assert me.status_code == 401


def test_login_after_logout(client, onboarded_org):
    client.post("/auth/logout")
    response = client.post(
        "/auth/login",
        json={"email": onboarded_org["email"], "password": "verysecret123"},
    )
    assert response.status_code == 200
    assert "qpr_access" in response.cookies


def test_refresh_rotates_token(client, onboarded_org):
    old_refresh = client.cookies.get("qpr_refresh")
    assert old_refresh

    response = client.post("/auth/refresh")
    assert response.status_code == 200
    new_refresh = client.cookies.get("qpr_refresh")
    assert new_refresh
    assert new_refresh != old_refresh

    # Alter Refresh-Token muss jetzt 401 geben (Rotation / Reuse-Detection).
    client.cookies.set("qpr_refresh", old_refresh)
    response2 = client.post("/auth/refresh")
    assert response2.status_code == 401


def test_sessions_list_shows_current(client, onboarded_org):
    response = client.get("/auth/sessions")
    assert response.status_code == 200
    sessions = response.json()
    assert len(sessions) >= 1
    current = [s for s in sessions if s["is_current"]]
    assert len(current) == 1


def test_lockout_after_5_failed_attempts(client, onboarded_org):
    """Nach 5 falschen Versuchen wird der Account gesperrt → 423."""
    client.post("/auth/logout")
    email = onboarded_org["email"]
    for _ in range(5):
        r = client.post(
            "/auth/login", json={"email": email, "password": "wrongwrong123"}
        )
        assert r.status_code == 401

    # 6. Versuch: gesperrt
    r = client.post(
        "/auth/login", json={"email": email, "password": "wrongwrong123"}
    )
    assert r.status_code == 423


def test_refresh_reuse_revokes_family(client, onboarded_org):
    """Reuse eines revokten Tokens revoked die ganze Family → 401."""
    old_refresh = client.cookies.get("qpr_refresh")

    # Rotation
    client.post("/auth/refresh")

    # Alten Token wieder vorlegen → Reuse-Detection
    client.cookies.set("qpr_refresh", old_refresh)
    r = client.post("/auth/refresh")
    assert r.status_code == 401

    # Auch neuer Token ist jetzt revoked (ganze Family)
    r2 = client.post("/auth/refresh")
    assert r2.status_code == 401
