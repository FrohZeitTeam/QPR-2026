"""Tests fuer die 30-Tage-Geld-zurueck-Garantie (Issue #91).

Deckt ab:
* Innerhalb 30 Tage → POST /api/billing/refund-request 201
* Nach 30 Tagen → 403
* Status-Endpoint GET /api/billing/refund-request
* Tenant-Isolation: Org A sieht den Antrag von Org B NICHT
* Doppelantrag wird abgelehnt
* Ohne Abo: 403
"""
from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app.core.settings import settings
from app.models.organization import Organization
from app.models.refund_request import RefundRequest
from app.services import refund as refund_service


def _set_subscription(db, email: str, days_ago: int) -> Organization:
    """Markiert die Org des angegebenen Inhabers als 'Abo aktiviert vor n Tagen'.

    Wir setzen ``commitment_until`` auf ``now + commitment_months - days_ago``,
    damit ``refund_service._subscription_started_at`` den gewuenschten Start
    rekonstruiert.
    """
    from app.models.user import User
    from app.models.user_org_membership import UserOrgMembership

    user = db.query(User).filter(User.email == email).first()
    assert user is not None, f"User {email} nicht gefunden"
    membership = (
        db.query(UserOrgMembership)
        .filter(UserOrgMembership.user_id == user.id)
        .first()
    )
    assert membership is not None
    org = db.get(Organization, membership.org_id)
    assert org is not None
    months = settings.billing_commitment_months
    org.stripe_subscription_id = f"sub_test_{org.id}"
    org.subscription_status = "active"
    org.commitment_until = datetime.utcnow() + timedelta(days=30 * months - days_ago)
    db.commit()
    db.refresh(org)
    return org


# ─── Service-Layer-Tests ────────────────────────────────────────────────────

def test_request_refund_within_30_days_ok(client, onboarded_org, db_session):
    org = _set_subscription(db_session, "inhaber@muster.de", days_ago=5)

    req = refund_service.request_refund(
        db_session, org_id=org.id, user_id=onboarded_org["id"], reason="passt nicht",
    )
    assert req.id is not None
    assert req.status == "offen"
    assert req.org_id == org.id
    assert req.subscription_id == f"sub_test_{org.id}"
    assert req.reason == "passt nicht"


def test_request_refund_after_30_days_blocks(client, onboarded_org, db_session):
    org = _set_subscription(db_session, "inhaber@muster.de", days_ago=31)

    with pytest.raises(refund_service.RefundOutOfWindow):
        refund_service.request_refund(
            db_session, org_id=org.id, user_id=onboarded_org["id"], reason="zu spaet",
        )


def test_request_refund_without_subscription_blocks(client, onboarded_org, db_session):
    # onboarded_org hat per Default keine commitment_until → kein Abo
    from app.models.user import User
    from app.models.user_org_membership import UserOrgMembership

    user = db_session.query(User).filter(User.email == "inhaber@muster.de").first()
    membership = (
        db_session.query(UserOrgMembership)
        .filter(UserOrgMembership.user_id == user.id)
        .first()
    )
    with pytest.raises(refund_service.RefundOutOfWindow):
        refund_service.request_refund(
            db_session,
            org_id=membership.org_id,
            user_id=user.id,
            reason="kein Abo",
        )


def test_double_refund_request_blocked(client, onboarded_org, db_session):
    org = _set_subscription(db_session, "inhaber@muster.de", days_ago=2)

    refund_service.request_refund(
        db_session, org_id=org.id, user_id=onboarded_org["id"], reason="erster",
    )
    with pytest.raises(refund_service.RefundOutOfWindow):
        refund_service.request_refund(
            db_session, org_id=org.id, user_id=onboarded_org["id"], reason="zweiter",
        )


# ─── API-Tests ───────────────────────────────────────────────────────────────

def test_api_post_refund_request_within_window(client, onboarded_org, db_session):
    _set_subscription(db_session, "inhaber@muster.de", days_ago=10)

    r = client.post("/api/billing/refund-request", json={"reason": "Hat nicht geholfen"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "offen"
    assert body["reason"] == "Hat nicht geholfen"


def test_api_post_refund_request_after_window_403(client, onboarded_org, db_session):
    _set_subscription(db_session, "inhaber@muster.de", days_ago=35)

    r = client.post("/api/billing/refund-request", json={"reason": "Zu spaet"})
    assert r.status_code == 403, r.text


def test_api_get_refund_window_eligible(client, onboarded_org, db_session):
    _set_subscription(db_session, "inhaber@muster.de", days_ago=1)

    r = client.get("/api/billing/refund-request")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["eligible"] is True
    assert body["days_left"] > 0
    assert body["window_days"] == 30
    assert body["last_request"] is None


def test_api_get_refund_window_after_post(client, onboarded_org, db_session):
    _set_subscription(db_session, "inhaber@muster.de", days_ago=3)
    client.post("/api/billing/refund-request", json={"reason": "test"})

    r = client.get("/api/billing/refund-request")
    assert r.status_code == 200
    body = r.json()
    assert body["last_request"] is not None
    assert body["last_request"]["status"] == "offen"
    # nach erfolgreichem Antrag ist eligible = False (Doppel-Antrag verboten)
    assert body["eligible"] is False


def test_api_tenant_isolation(client, onboarded_org, second_org_client, db_session):
    """Org A erstellt Antrag — Org B sieht ihn NICHT (eigener Window-Status)."""
    _set_subscription(db_session, "inhaber@muster.de", days_ago=2)
    _set_subscription(db_session, "inhaber@zweiter.de", days_ago=2)

    r1 = client.post("/api/billing/refund-request", json={"reason": "org A"})
    assert r1.status_code == 201

    # Org B sollte KEINEN Antrag sehen
    r2 = second_org_client.get("/api/billing/refund-request")
    assert r2.status_code == 200
    assert r2.json()["last_request"] is None

    # Datenbank-Sicht: zwei verschiedene org_ids existieren, aber nur ein Antrag
    rows = db_session.query(RefundRequest).all()
    assert len(rows) == 1
    # Pruefe, dass Antrag NICHT bei Org B liegt
    from app.models.user import User
    from app.models.user_org_membership import UserOrgMembership
    user_b = db_session.query(User).filter(User.email == "inhaber@zweiter.de").first()
    mem_b = (
        db_session.query(UserOrgMembership)
        .filter(UserOrgMembership.user_id == user_b.id)
        .first()
    )
    assert rows[0].org_id != mem_b.org_id

    # Org B kann nun selbst beantragen — geht durch
    r3 = second_org_client.post("/api/billing/refund-request", json={"reason": "org B"})
    assert r3.status_code == 201
