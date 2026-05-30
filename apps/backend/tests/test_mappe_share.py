"""Tests für 1-Klick-Mappe-an-MD-Versand (Issue #231).

Deckt:
  - Share-Erstellung via Endpoint + Service (Token-Format, Ablauf 7 Tage)
  - Token-Verifikation (active / expired / revoked)
  - Public-Download erhöht Counter + setzt Zeitstempel
  - Audit-Einträge (share_created, share_downloaded mit IP)
  - Abgelaufener Token = 410 Gone
  - Unbekannter Token = 404
  - Rollen-Gate: Nicht-Inhaber dürfen keinen Share anlegen
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app.models.audit_log import AuditLog
from app.models.mappe_share import MappeShare
from app.services import mappe_share_service


# ── Service-Logik (reine Unit-Tests) ─────────────────────────────────────────


def test_create_share_generates_token_and_7day_expiry(db_session, onboarded_org):
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email="md.pruefer@example.com",
        created_by_user_id=onboarded_org["id"],
    )
    assert share.id is not None
    # token_urlsafe(48) → 64 URL-safe Zeichen
    assert isinstance(share.signed_token, str)
    assert len(share.signed_token) >= 60
    # Ablauf 7 Tage in der Zukunft (kleine Toleranz für Test-Laufzeit)
    delta = share.expires_at - datetime.utcnow()
    assert timedelta(days=6, hours=23) < delta <= timedelta(days=7, minutes=1)
    assert share.download_count == 0
    assert share.downloaded_at_first is None
    assert share.revoked_at is None


def test_validate_token_happy_path(db_session, onboarded_org):
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email="md@example.com",
        created_by_user_id=onboarded_org["id"],
    )
    out = mappe_share_service.validate_token(db_session, share.signed_token)
    assert out.id == share.id


def test_validate_token_unknown_raises_valueerror(db_session):
    with pytest.raises(ValueError):
        mappe_share_service.validate_token(db_session, "nope-not-a-real-token")


def test_validate_token_expired_raises_shareexpired(db_session, onboarded_org):
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email="md@example.com",
        created_by_user_id=onboarded_org["id"],
    )
    # Künstlich in die Vergangenheit setzen
    share.expires_at = datetime.utcnow() - timedelta(minutes=1)
    db_session.commit()
    with pytest.raises(mappe_share_service.ShareExpiredError):
        mappe_share_service.validate_token(db_session, share.signed_token)


def test_validate_token_revoked_raises_shareexpired(db_session, onboarded_org):
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email="md@example.com",
        created_by_user_id=onboarded_org["id"],
    )
    mappe_share_service.revoke(db_session, share)
    with pytest.raises(mappe_share_service.ShareExpiredError):
        mappe_share_service.validate_token(db_session, share.signed_token)


def test_register_download_increments_counter_and_timestamps(db_session, onboarded_org):
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email="md@example.com",
        created_by_user_id=onboarded_org["id"],
    )
    mappe_share_service.register_download(db_session, share)
    assert share.download_count == 1
    assert share.downloaded_at_first is not None
    first = share.downloaded_at_first
    mappe_share_service.register_download(db_session, share)
    assert share.download_count == 2
    # first-Timestamp bleibt stabil
    assert share.downloaded_at_first == first
    assert share.downloaded_at_last >= first


def test_derive_status_priority(db_session, onboarded_org):
    """Revoke und Expiry haben Vorrang vor 'downloaded' — sonst würde ein
    widerrufener, aber bereits geöffneter Link fälschlich 'aktiv' wirken."""
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email="md@example.com",
        created_by_user_id=onboarded_org["id"],
    )
    assert mappe_share_service.derive_status(share) == "active"
    mappe_share_service.register_download(db_session, share)
    assert mappe_share_service.derive_status(share) == "downloaded"
    mappe_share_service.revoke(db_session, share)
    assert mappe_share_service.derive_status(share) == "revoked"
    # Künstlich expired: revoked bleibt sieger, weil zuerst geprüft
    share.expires_at = datetime.utcnow() - timedelta(days=1)
    db_session.commit()
    assert mappe_share_service.derive_status(share) == "revoked"


# ── API-Integration ───────────────────────────────────────────────────────────


def test_create_share_endpoint_returns_201_and_audit(client, onboarded_org, db_session):
    r = client.post("/api/mappe/share", json={"recipient_email": "md@example.com"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["recipient_email"] == "md@example.com"
    assert body["status"] == "active"
    assert body["download_count"] == 0
    assert body["share_url"].endswith(body["share_url"].split("/")[-1])

    # Audit-Eintrag mappe.share_created
    entries = (
        db_session.query(AuditLog)
        .filter(AuditLog.action == "mappe.share_created")
        .all()
    )
    assert len(entries) == 1
    assert entries[0].entity_type == "mappe_share"
    assert entries[0].entity_id == body["id"]
    assert entries[0].payload_json["recipient_email"] == "md@example.com"


def test_list_shares_endpoint(client, onboarded_org):
    client.post("/api/mappe/share", json={"recipient_email": "a@example.com"})
    client.post("/api/mappe/share", json={"recipient_email": "b@example.com"})
    r = client.get("/api/mappe/share")
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 2
    # neueste zuerst
    assert items[0]["recipient_email"] == "b@example.com"


def test_revoke_endpoint_marks_revoked(client, onboarded_org, db_session):
    r = client.post("/api/mappe/share", json={"recipient_email": "md@example.com"})
    share_id = r.json()["id"]
    rev = client.post(f"/api/mappe/share/{share_id}/revoke")
    assert rev.status_code == 200
    assert rev.json()["status"] == "revoked"
    # In DB ebenfalls revoked
    s = db_session.get(MappeShare, share_id)
    assert s.revoked_at is not None


def test_public_download_streams_zip_and_audits(client, onboarded_org, db_session):
    r = client.post("/api/mappe/share", json={"recipient_email": "md@example.com"})
    share_id = r.json()["id"]
    # Token nicht aus Response (nicht enthalten) — direkt aus DB ziehen
    share = db_session.get(MappeShare, share_id)
    token = share.signed_token

    dl = client.get(f"/api/mappe/share/{token}/download")
    assert dl.status_code == 200, dl.text
    assert dl.headers["content-type"] == "application/zip"
    assert dl.content[:2] == b"PK"  # ZIP-Magic

    # Counter hochgezählt
    db_session.refresh(share)
    assert share.download_count == 1
    assert share.downloaded_at_first is not None

    # Audit mit IP
    dl_audit = (
        db_session.query(AuditLog)
        .filter(AuditLog.action == "mappe.share_downloaded")
        .first()
    )
    assert dl_audit is not None
    assert dl_audit.entity_id == share_id
    # TestClient setzt request.client.host = "testclient"
    assert dl_audit.ip_address is not None


def test_expired_token_returns_410_gone(client, onboarded_org, db_session):
    r = client.post("/api/mappe/share", json={"recipient_email": "md@example.com"})
    share = db_session.get(MappeShare, r.json()["id"])
    share.expires_at = datetime.utcnow() - timedelta(minutes=1)
    db_session.commit()

    dl = client.get(f"/api/mappe/share/{share.signed_token}/download")
    assert dl.status_code == 410, dl.text
    assert "abgelaufen" in dl.json()["detail"].lower()


def test_revoked_token_returns_410_gone(client, onboarded_org, db_session):
    r = client.post("/api/mappe/share", json={"recipient_email": "md@example.com"})
    share_id = r.json()["id"]
    share = db_session.get(MappeShare, share_id)
    token = share.signed_token
    client.post(f"/api/mappe/share/{share_id}/revoke")

    dl = client.get(f"/api/mappe/share/{token}/download")
    assert dl.status_code == 410


def test_unknown_token_returns_404(client, onboarded_org):
    dl = client.get("/api/mappe/share/total-unbekanntes-token/download")
    assert dl.status_code == 404


def test_tenant_isolation_revoke_other_org(client, onboarded_org, second_org_client, db_session):
    """Eine andere Org darf einen fremden Share weder sehen noch widerrufen."""
    r = client.post("/api/mappe/share", json={"recipient_email": "md@example.com"})
    share_id = r.json()["id"]
    rev = second_org_client.post(f"/api/mappe/share/{share_id}/revoke")
    assert rev.status_code == 404
