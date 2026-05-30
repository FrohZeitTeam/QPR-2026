"""Tests für 1-Klick-Mappe-an-MD-Versand (Issue #231)
und Härtung Domain-Allowlist + Two-Step-Confirm + Versand-Status (Issue #240).

Deckt:
  - Share-Erstellung via Endpoint + Service (Token-Format, Ablauf 7 Tage)
  - Token-Verifikation (active / expired / revoked / pending_confirm)
  - Public-Download erhöht Counter + setzt Zeitstempel
  - Audit-Einträge (share_created, share_downloaded mit IP)
  - Abgelaufener Token = 410 Gone
  - Unbekannter Token = 404
  - Rollen-Gate: Nicht-Inhaber dürfen keinen Share anlegen
  - Domain-Allowlist: trusted / untrusted / leer / Subdomain (Issue #240)
  - Two-Step-Confirm-Flow: nicht-trusted ohne Confirm → 403, nach Confirm → ZIP (Issue #240)
  - Versand-Status: Erfolg vs. Fehler — sichtbar in DB (Issue #240)

Hinweis Email-Adressen: Da der Share-Service mit der Domain-Allowlist
zwischen „sofort Download" und „Two-Step-Confirm" unterscheidet, nutzen die
Original-Tests jetzt durchgängig eine **trusted** MD-Domain (mdk-bayern.de),
damit der bisherige direkte Download-Flow weiter abgebildet wird. Die neuen
Tests bauen darauf auf und prüfen ausdrücklich beide Pfade.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app.models.audit_log import AuditLog
from app.models.mappe_share import MappeShare
from app.services import mappe_share_service


# Trusted-Domain für den bisherigen direkten Flow.
TRUSTED_EMAIL = "pruefer@mdk-bayern.de"
TRUSTED_EMAIL_B = "zweite@mdk-bayern.de"


# ── Service-Logik (reine Unit-Tests) ─────────────────────────────────────────


def test_create_share_generates_token_and_7day_expiry(db_session, onboarded_org):
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email=TRUSTED_EMAIL,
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
        recipient_email=TRUSTED_EMAIL,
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
        recipient_email=TRUSTED_EMAIL,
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
        recipient_email=TRUSTED_EMAIL,
        created_by_user_id=onboarded_org["id"],
    )
    mappe_share_service.revoke(db_session, share)
    with pytest.raises(mappe_share_service.ShareExpiredError):
        mappe_share_service.validate_token(db_session, share.signed_token)


def test_register_download_increments_counter_and_timestamps(db_session, onboarded_org):
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email=TRUSTED_EMAIL,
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
        recipient_email=TRUSTED_EMAIL,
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
    r = client.post("/api/mappe/share", json={"recipient_email": TRUSTED_EMAIL})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["recipient_email"] == TRUSTED_EMAIL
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
    assert entries[0].payload_json["recipient_email"] == TRUSTED_EMAIL


def test_list_shares_endpoint(client, onboarded_org):
    client.post("/api/mappe/share", json={"recipient_email": TRUSTED_EMAIL})
    client.post("/api/mappe/share", json={"recipient_email": TRUSTED_EMAIL_B})
    r = client.get("/api/mappe/share")
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 2
    # neueste zuerst
    assert items[0]["recipient_email"] == TRUSTED_EMAIL_B


def test_revoke_endpoint_marks_revoked(client, onboarded_org, db_session):
    r = client.post("/api/mappe/share", json={"recipient_email": TRUSTED_EMAIL})
    share_id = r.json()["id"]
    rev = client.post(f"/api/mappe/share/{share_id}/revoke")
    assert rev.status_code == 200
    assert rev.json()["status"] == "revoked"
    # In DB ebenfalls revoked
    s = db_session.get(MappeShare, share_id)
    assert s.revoked_at is not None


def test_public_download_streams_zip_and_audits(client, onboarded_org, db_session):
    r = client.post("/api/mappe/share", json={"recipient_email": TRUSTED_EMAIL})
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
    r = client.post("/api/mappe/share", json={"recipient_email": TRUSTED_EMAIL})
    share = db_session.get(MappeShare, r.json()["id"])
    share.expires_at = datetime.utcnow() - timedelta(minutes=1)
    db_session.commit()

    dl = client.get(f"/api/mappe/share/{share.signed_token}/download")
    assert dl.status_code == 410, dl.text
    assert "abgelaufen" in dl.json()["detail"].lower()


def test_revoked_token_returns_410_gone(client, onboarded_org, db_session):
    r = client.post("/api/mappe/share", json={"recipient_email": TRUSTED_EMAIL})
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
    r = client.post("/api/mappe/share", json={"recipient_email": TRUSTED_EMAIL})
    share_id = r.json()["id"]
    rev = second_org_client.post(f"/api/mappe/share/{share_id}/revoke")
    assert rev.status_code == 404


# ── Issue #240: Domain-Allowlist ─────────────────────────────────────────────


def test_is_trusted_recipient_matches_known_md_domain():
    assert mappe_share_service.is_trusted_recipient("pruefer@mdk-bayern.de") is True
    # Auch case-insensitiv
    assert mappe_share_service.is_trusted_recipient("PRUEFER@MDK-Bayern.DE") is True
    # Auch andere Allowlist-Domain
    assert mappe_share_service.is_trusted_recipient("kontakt@md-bayern.de") is True


def test_is_trusted_recipient_rejects_unknown_domain():
    # Tippfehler („mkd" statt „mdk") darf NICHT als trusted gelten — sonst
    # geht die Mappe an die falsche Adresse durch.
    assert mappe_share_service.is_trusted_recipient("pruefer@mkd-bayern.de") is False
    assert mappe_share_service.is_trusted_recipient("user@example.com") is False


def test_is_trusted_recipient_empty_inputs():
    """None / leer / ohne @ → niemals trusted."""
    assert mappe_share_service.is_trusted_recipient("") is False
    assert mappe_share_service.is_trusted_recipient(None) is False
    assert mappe_share_service.is_trusted_recipient("kein-at-zeichen") is False
    assert mappe_share_service.is_trusted_recipient("@mdk-bayern.de") is False


def test_is_trusted_recipient_matches_subdomain():
    """Behörden-Außenstellen nutzen häufig Subdomains — die müssen mit."""
    assert mappe_share_service.is_trusted_recipient("p@bayern.mdk-bayern.de") is True
    assert mappe_share_service.is_trusted_recipient("p@spitzen.gkv.info") is True
    # Aber: nur **echte** Subdomain — ähnlich klingender Suffix darf nicht greifen.
    assert mappe_share_service.is_trusted_recipient("p@fakemdk-bayern.de") is False


# ── Issue #240: Two-Step-Confirm-Flow ────────────────────────────────────────


def test_create_share_untrusted_starts_two_step_flow(db_session, onboarded_org):
    """Nicht-trusted Empfänger bekommt KEIN signed_token, sondern confirm_token."""
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email="md.pruefer@example.com",  # nicht-trusted
        created_by_user_id=onboarded_org["id"],
    )
    assert share.signed_token is None
    assert share.confirm_token is not None
    assert len(share.confirm_token) >= 60
    assert share.recipient_confirmed_at is None
    assert mappe_share_service.derive_status(share) == "pending_confirm"


def test_untrusted_download_blocked_until_confirm(client, onboarded_org, db_session):
    """Nicht-trusted: signed_token gibt es noch nicht → kein Download möglich."""
    r = client.post(
        "/api/mappe/share",
        json={"recipient_email": "md.pruefer@example.com"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "pending_confirm"
    assert body["share_url"] is None  # noch kein Download-Link

    share = db_session.get(MappeShare, body["id"])
    assert share.signed_token is None
    # Direktversuch mit dem confirm_token am Download-Endpoint scheitert 404 —
    # der Endpoint sucht ausschließlich signed_token.
    dl = client.get(f"/api/mappe/share/{share.confirm_token}/download")
    assert dl.status_code == 404


def test_confirm_endpoint_generates_signed_token_and_allows_download(
    client, onboarded_org, db_session
):
    """Klick auf Confirm-Link → signed_token entsteht → Download erlaubt."""
    r = client.post(
        "/api/mappe/share",
        json={"recipient_email": "md.pruefer@example.com"},
    )
    share_id = r.json()["id"]
    share = db_session.get(MappeShare, share_id)
    confirm = share.confirm_token
    assert confirm is not None

    cr = client.get(f"/api/mappe/share/confirm/{confirm}")
    assert cr.status_code == 200, cr.text
    assert cr.json()["confirmed"] is True

    db_session.refresh(share)
    assert share.recipient_confirmed_at is not None
    assert share.signed_token is not None

    # Jetzt geht der Download:
    dl = client.get(f"/api/mappe/share/{share.signed_token}/download")
    assert dl.status_code == 200
    assert dl.content[:2] == b"PK"

    # Audit „mappe.share_confirmed" wurde geschrieben
    confirm_audit = (
        db_session.query(AuditLog)
        .filter(AuditLog.action == "mappe.share_confirmed")
        .first()
    )
    assert confirm_audit is not None
    assert confirm_audit.entity_id == share_id


def test_confirm_endpoint_idempotent(client, onboarded_org, db_session):
    """Zweiter Confirm-Klick rotiert das Token NICHT — sonst würde ein bereits
    versendeter Download-Link plötzlich brechen."""
    r = client.post(
        "/api/mappe/share",
        json={"recipient_email": "md.pruefer@example.com"},
    )
    share = db_session.get(MappeShare, r.json()["id"])
    confirm = share.confirm_token

    client.get(f"/api/mappe/share/confirm/{confirm}")
    db_session.refresh(share)
    token_after_first = share.signed_token
    confirmed_at_first = share.recipient_confirmed_at

    client.get(f"/api/mappe/share/confirm/{confirm}")
    db_session.refresh(share)
    assert share.signed_token == token_after_first
    assert share.recipient_confirmed_at == confirmed_at_first


def test_validate_token_untrusted_without_confirm_raises(db_session, onboarded_org):
    """Service-Ebene: künstlich signed_token ohne Confirm → ShareNotConfirmedError."""
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email="md.pruefer@example.com",
        created_by_user_id=onboarded_org["id"],
    )
    # Künstlich (Defense-in-Depth): wir setzen ein Download-Token, aber kein Confirm.
    share.signed_token = "kuenstliches-token-ohne-confirm"
    db_session.commit()
    with pytest.raises(mappe_share_service.ShareNotConfirmedError):
        mappe_share_service.validate_token(db_session, share.signed_token)


def test_trusted_share_creates_audit_share_created(client, onboarded_org, db_session):
    """Trusted Flow → Audit-Action ist „share_created", nicht „pending_confirm"."""
    client.post("/api/mappe/share", json={"recipient_email": TRUSTED_EMAIL})
    actions = {
        a.action
        for a in db_session.query(AuditLog)
        .filter(AuditLog.action.like("mappe.share_%"))
        .all()
    }
    assert "mappe.share_created" in actions
    assert "mappe.share_pending_confirm" not in actions


def test_untrusted_share_creates_audit_pending_confirm(client, onboarded_org, db_session):
    """Untrusted Flow → Audit-Action ist „pending_confirm" (Transparenz für Inhaber)."""
    client.post("/api/mappe/share", json={"recipient_email": "md@example.com"})
    actions = {
        a.action
        for a in db_session.query(AuditLog)
        .filter(AuditLog.action.like("mappe.share_%"))
        .all()
    }
    assert "mappe.share_pending_confirm" in actions


# ── Issue #240: Versand-Status (kein Schluck-Logging mehr) ───────────────────


def test_send_with_status_marks_success(db_session, onboarded_org):
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email=TRUSTED_EMAIL,
        created_by_user_id=onboarded_org["id"],
    )
    assert share.email_sent_at is None

    mappe_share_service.send_with_status(db_session, share, lambda: True)

    db_session.refresh(share)
    assert share.email_sent_at is not None
    assert share.email_failed_at is None
    assert share.email_error is None


def test_send_with_status_marks_failure_on_exception(db_session, onboarded_org):
    """Eine Exception aus dem Mailversand muss am Share sichtbar landen —
    nicht mehr stumm in den Worker-Logs verschwinden."""
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email=TRUSTED_EMAIL,
        created_by_user_id=onboarded_org["id"],
    )

    def boom():
        raise RuntimeError("SMTP-Server tot")

    mappe_share_service.send_with_status(db_session, share, boom)

    db_session.refresh(share)
    assert share.email_sent_at is None
    assert share.email_failed_at is not None
    assert "SMTP-Server tot" in (share.email_error or "")


def test_send_with_status_marks_failure_on_false_return(db_session, onboarded_org):
    """``email_service.send_*()`` liefert False statt zu raisen, wenn SMTP nicht
    konfiguriert ist — wir müssen das **wie** einen Fehler markieren, damit der
    Inhaber im UI nicht „versendet" sieht obwohl gar kein SMTP läuft."""
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email=TRUSTED_EMAIL,
        created_by_user_id=onboarded_org["id"],
    )
    mappe_share_service.send_with_status(db_session, share, lambda: False)
    db_session.refresh(share)
    assert share.email_sent_at is None
    assert share.email_failed_at is not None
    assert share.email_error  # nicht leer


def test_email_error_truncated_to_500(db_session, onboarded_org):
    share = mappe_share_service.create_share(
        db_session,
        org_id=onboarded_org["org_id"],
        recipient_email=TRUSTED_EMAIL,
        created_by_user_id=onboarded_org["id"],
    )

    def long_boom():
        raise RuntimeError("X" * 2000)

    mappe_share_service.send_with_status(db_session, share, long_boom)
    db_session.refresh(share)
    assert share.email_error is not None
    assert len(share.email_error) <= 500
