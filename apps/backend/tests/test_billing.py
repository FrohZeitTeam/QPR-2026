"""Tests für Billing (Stripe) — ohne echte Stripe-Calls."""

from datetime import datetime

from app.core.settings import settings
from app.models.organization import Organization
from app.services import billing_service


def test_status_disabled_by_default(client, onboarded_org):
    r = client.get("/api/billing/status")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["billing_enabled"] is False
    assert body["has_subscription"] is False
    assert body["price_eur"] == 80
    assert body["commitment_months"] == 24


def test_checkout_503_when_not_configured(client, onboarded_org):
    r = client.post("/api/billing/checkout")
    assert r.status_code == 503


def test_portal_requires_inhaber_and_subscription(client, onboarded_org, monkeypatch):
    # billing aktiv simulieren, aber ohne Customer → 400
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_x", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id", "price_x", raising=False)
    r = client.post("/api/billing/portal")
    assert r.status_code == 400  # kein aktives Abo / kein Customer


def test_handle_event_activates_and_sets_commitment(db_session, monkeypatch):
    org = Organization(name="X", pruefteil="1a", subscription_tier="trial",
                       stripe_customer_id="cus_1")
    db_session.add(org)
    db_session.commit()

    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)
    event = {
        "type": "customer.subscription.updated",
        "data": {"object": {
            "id": "sub_1", "customer": "cus_1", "status": "active",
            "current_period_end": int(datetime(2026, 12, 1).timestamp()),
            "metadata": {"org_id": str(org.id)},
        }},
    }
    billing_service.handle_event(db_session, event)
    db_session.refresh(org)
    assert org.subscription_tier == "pro"
    assert org.subscription_status == "active"
    assert org.stripe_subscription_id == "sub_1"
    assert org.commitment_until is not None  # 24-Monats-Frist gesetzt


def test_handle_event_cancel_downgrades(db_session):
    org = Organization(name="Y", pruefteil="1a", subscription_tier="pro",
                       stripe_customer_id="cus_2", stripe_subscription_id="sub_2")
    db_session.add(org)
    db_session.commit()

    event = {
        "type": "customer.subscription.deleted",
        "data": {"object": {"id": "sub_2", "customer": "cus_2", "status": "canceled"}},
    }
    billing_service.handle_event(db_session, event)
    db_session.refresh(org)
    assert org.subscription_tier == "free"
    assert org.subscription_status == "canceled"
