"""Tests für Multi-Org / Berater-Kanal (#19) — Membership + aktive Org per X-Org-Id."""

from __future__ import annotations


def test_onboard_creates_primary_membership(client, onboarded_org):
    """Nach dem Onboarding gibt es genau eine (primäre) Heim-Mitgliedschaft."""
    orgs = client.get("/api/me/orgs").json()
    assert len(orgs) == 1
    assert orgs[0]["org_id"] == onboarded_org["org_id"]
    assert orgs[0]["is_primary"] is True
    assert orgs[0]["role"] == "inhaber"


def test_x_org_id_non_member_is_404(client, onboarded_org):
    """Ein X-Org-Id-Header auf eine fremde/nicht-zugewiesene Org → 404 (existenz-verbergend)."""
    r = client.get("/api/org", headers={"X-Org-Id": "9999999"})
    assert r.status_code == 404


def test_berater_cross_org_access(client, onboarded_org, second_org_client):
    """Org A (1a) gibt dem Inhaber von Org B (1b) Berater-Zugriff; dieser kann Org A
    dann unter seinem eigenen Login über den X-Org-Id-Header bedienen."""
    org_a = onboarded_org["org_id"]

    # Org A (Inhaber) gewährt Berater-Zugriff an die E-Mail des B-Inhabers.
    grant = client.post("/api/org/berater", json={"email": "inhaber@zweiter.de"})
    assert grant.status_code == 201, grant.text

    # User B sieht jetzt beide Orgs; Org A mit Rolle berater.
    orgs_b = second_org_client.get("/api/me/orgs").json()
    by_id = {o["org_id"]: o for o in orgs_b}
    assert org_a in by_id
    assert by_id[org_a]["role"] == "berater"
    assert by_id[org_a]["is_primary"] is False

    # Ohne Header → Heim-Org B (1b).
    home = second_org_client.get("/api/org").json()
    assert home["pruefteil"] == "1b"

    # Mit X-Org-Id: A → aktive Org ist A (1a).
    active = second_org_client.get("/api/org", headers={"X-Org-Id": str(org_a)})
    assert active.status_code == 200, active.text
    assert active.json()["pruefteil"] == "1a"


def test_berater_grant_unknown_email_404(client, onboarded_org):
    r = client.post("/api/org/berater", json={"email": "niemand@example.com"})
    assert r.status_code == 404
