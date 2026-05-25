"""Org-Onboarding, Member-Management, Role-Guards."""

from __future__ import annotations


def test_onboard_creates_inhaber(client):
    r = client.post(
        "/api/org/onboard",
        json={
            "org_name": "Pflegedienst A",
            "pruefteil": "1a",
            "email": "chef@dienst-a.de",
            "password": "verysecret123",
            "first_name": "Chef",
            "last_name": "A",
            "agb_accepted": True,
            "avv_accepted": True,
        },
    )
    assert r.status_code == 201
    user = r.json()["user"]
    assert user["role"] == "inhaber"
    assert user["org_id"] is not None


def test_onboard_without_consent_is_422(client):
    """Ohne AGB/AVV-Zustimmung darf KEINE Org angelegt werden (Server-Gate, nicht
    nur UI) — verhindert Bypass per Direkt-Request und falsches Zustimmungs-Protokoll."""
    r = client.post(
        "/api/org/onboard",
        json={
            "org_name": "Ohne Zustimmung",
            "pruefteil": "1a",
            "email": "chef@ohne.de",
            "password": "verysecret123",
            "first_name": "Ohne",
            "last_name": "Consent",
        },
    )
    assert r.status_code == 422, r.text


def test_onboard_records_avv_acceptance(client):
    """AVV/Datenschutz werden bei der Registrierung protokolliert (Checkbox-Flow) →
    avv_accepted=true ab Start, kein Nag-Banner mehr nötig."""
    r = client.post(
        "/api/org/onboard",
        json={
            "org_name": "Pflegedienst AVV",
            "pruefteil": "1a",
            "email": "chef@avv-dienst.de",
            "password": "verysecret123",
            "first_name": "Chef",
            "last_name": "AVV",
            "agb_accepted": True,
            "avv_accepted": True,
        },
    )
    assert r.status_code == 201
    org = client.get("/api/org").json()
    assert org["avv_accepted"] is True


def test_onboard_persists_ik_number(client):
    r = client.post(
        "/api/org/onboard",
        json={
            "org_name": "Pflegedienst IK",
            "pruefteil": "1a",
            "email": "chef@ik-dienst.de",
            "password": "verysecret123",
            "first_name": "Chef",
            "last_name": "IK",
            "ik_number": "461234567",
            "agb_accepted": True,
            "avv_accepted": True,
        },
    )
    assert r.status_code == 201
    org = client.get("/api/org").json()
    assert org["ik_number"] == "461234567"


def test_onboard_persists_address(client):
    """Anschrift aus dem Onboarding landet in den Org-Stammdaten (Issue #7:
    sonst Platzhalter auf dem Mappen-Deckblatt)."""
    r = client.post(
        "/api/org/onboard",
        json={
            "org_name": "Pflegedienst Adresse",
            "pruefteil": "1a",
            "email": "chef@adr-dienst.de",
            "password": "verysecret123",
            "first_name": "Chef",
            "last_name": "Adr",
            "street": "Hauptstraße 12",
            "postal_code": "12345",
            "city": "Musterstadt",
            "agb_accepted": True,
            "avv_accepted": True,
        },
    )
    assert r.status_code == 201
    org = client.get("/api/org").json()
    assert org["street"] == "Hauptstraße 12"
    assert org["postal_code"] == "12345"
    assert org["city"] == "Musterstadt"


def test_inhaber_can_invite_member(client, onboarded_org):
    r = client.post(
        "/api/org/members/invite",
        json={
            "email": "qmb@muster.de",
            "password": "verysecret123",
            "first_name": "Qualität",
            "last_name": "Beauftragter",
            "role": "qmb",
        },
    )
    assert r.status_code == 201
    assert r.json()["role"] == "qmb"


def test_pflegekraft_cannot_invite(client, onboarded_org):
    # Als Inhaber erst Pflegekraft anlegen
    client.post(
        "/api/org/members/invite",
        json={
            "email": "pflege@muster.de",
            "password": "verysecret123",
            "first_name": "Pflegerin",
            "last_name": "Test",
            "role": "pflegekraft",
        },
    )

    # Als Pflegekraft einloggen
    client.post("/auth/logout")
    login_r = client.post(
        "/auth/login",
        json={"email": "pflege@muster.de", "password": "verysecret123"},
    )
    assert login_r.status_code == 200

    # Invite versuchen → 403
    r = client.post(
        "/api/org/members/invite",
        json={
            "email": "new@muster.de",
            "password": "verysecret123",
            "first_name": "Neu",
            "last_name": "User",
            "role": "pflegekraft",
        },
    )
    assert r.status_code == 403


def test_last_inhaber_cannot_be_deactivated(client, onboarded_org):
    """Der letzte aktive Inhaber kann nicht deaktiviert werden."""
    # User-ID des einzigen Inhabers
    members = client.get("/api/org/members").json()
    inhaber = next(m for m in members if m["role"] == "inhaber")

    r = client.delete(f"/api/org/members/{inhaber['id']}")
    assert r.status_code == 409


def test_patch_org_as_pflegekraft_is_403(client, onboarded_org):
    # Pflegekraft anlegen und einloggen
    client.post(
        "/api/org/members/invite",
        json={
            "email": "pflege2@muster.de",
            "password": "verysecret123",
            "first_name": "Pflege",
            "last_name": "Zwei",
            "role": "pflegekraft",
        },
    )
    client.post("/auth/logout")
    client.post(
        "/auth/login",
        json={"email": "pflege2@muster.de", "password": "verysecret123"},
    )

    r = client.patch("/api/org", json={"name": "Manipulierter Name"})
    assert r.status_code == 403


def test_members_list(client, onboarded_org):
    r = client.get("/api/org/members")
    assert r.status_code == 200
    members = r.json()
    assert len(members) >= 1
    assert any(m["role"] == "inhaber" for m in members)


def test_invite_duplicate_email_is_409(client, onboarded_org):
    client.post(
        "/api/org/members/invite",
        json={
            "email": "dup@muster.de",
            "password": "verysecret123",
            "first_name": "Dup",
            "last_name": "User",
            "role": "qmb",
        },
    )
    r = client.post(
        "/api/org/members/invite",
        json={
            "email": "dup@muster.de",
            "password": "verysecret123",
            "first_name": "Dup",
            "last_name": "User2",
            "role": "pflegekraft",
        },
    )
    assert r.status_code == 409
