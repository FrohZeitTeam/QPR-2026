"""Tests fuer den Plan-Katalog GET /api/billing/plans (Issue #13).

Deckt drei Szenarien ab:

1) Leere DB (Migration nicht gelaufen / Test-DB ohne Seed) → Endpoint liefert
   den Fallback-Katalog mit drei Slugs: single, flex, multi.
2) Geseedete DB (manuell hier, weil ``Base.metadata.create_all`` keine
   Migrations-Seeds zieht) → Endpoint liefert genau diese Plaene.
3) Available-Flag haengt korrekt an der Stripe-Konfiguration: ohne
   Stripe-Key sind alle Plaene `available=False`, mit Key + passender
   Price-ID nur die konfigurierten.

Zusaetzlich: Checkout akzeptiert plan='flex' (422 ohne Stripe, weil Config
fehlt — aber NICHT 'Ungueltiger plan').
"""

from __future__ import annotations

import pytest

from app.core.settings import settings
from app.models.stripe_plan import StripePlan
from app.services import billing_service


# ─── Fallback-Katalog (DB leer) ──────────────────────────────────────────────


def test_plans_fallback_when_db_empty(client, onboarded_org):
    r = client.get("/api/billing/plans")
    assert r.status_code == 200, r.text
    body = r.json()
    slugs = [p["slug"] for p in body["plans"]]
    assert slugs == ["single", "flex", "multi"], slugs

    flex = next(p for p in body["plans"] if p["slug"] == "flex")
    assert flex["price_eur"] == 199
    assert flex["commitment_months"] == 0
    assert flex["is_monthly_cancelable"] is True
    assert flex["tier"] == "pro"

    single = next(p for p in body["plans"] if p["slug"] == "single")
    assert single["price_eur"] == 80
    assert single["commitment_months"] == 24
    assert single["is_monthly_cancelable"] is False


def test_plans_available_false_without_stripe(client, onboarded_org):
    """Ohne Stripe-Secret-Key ist KEIN Plan checkout-faehig."""
    r = client.get("/api/billing/plans")
    body = r.json()
    assert all(p["available"] is False for p in body["plans"])


# ─── Geseedeter Katalog (DB nicht leer) ──────────────────────────────────────


def _seed_plans(db) -> None:
    db.add_all([
        StripePlan(
            slug="single",
            name="QPR-2026 Vollzugang (24 Monate)",
            tier="pro",
            price_eur=80,
            commitment_months=24,
            description="Voller Funktionsumfang fuer einen Dienst.",
            active=True,
            sort_order=10,
        ),
        StripePlan(
            slug="flex",
            name="QPR-2026 Vollzugang (monatlich kuendbar)",
            tier="pro",
            price_eur=199,
            commitment_months=0,
            description="Monatlich kuendbar, keine Mindestlaufzeit.",
            active=True,
            sort_order=20,
        ),
        StripePlan(
            slug="multi",
            name="Multi-Zugang (Traeger)",
            tier="multi",
            price_eur=199,
            commitment_months=24,
            description="Unbegrenzt Standorte.",
            active=True,
            sort_order=30,
        ),
        StripePlan(
            slug="legacy_deprecated",
            name="Alter Plan",
            tier="pro",
            price_eur=50,
            commitment_months=12,
            active=False,  # darf nicht im Katalog auftauchen
            sort_order=99,
        ),
    ])
    db.commit()


def test_plans_db_seeded_sorts_and_filters_inactive(client, db_session, onboarded_org):
    _seed_plans(db_session)
    r = client.get("/api/billing/plans")
    assert r.status_code == 200, r.text
    body = r.json()
    slugs = [p["slug"] for p in body["plans"]]
    # Reihenfolge respektiert sort_order; legacy_deprecated faellt raus.
    assert slugs == ["single", "flex", "multi"], slugs


def test_plans_available_true_when_stripe_configured(
    client, db_session, onboarded_org, monkeypatch
):
    _seed_plans(db_session)
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_x", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id", "price_single", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id_flex", "price_flex", raising=False)
    # multi bleibt unkonfiguriert → available=False trotz seed.

    r = client.get("/api/billing/plans")
    body = r.json()
    by_slug = {p["slug"]: p for p in body["plans"]}
    assert by_slug["single"]["available"] is True
    assert by_slug["flex"]["available"] is True
    assert by_slug["multi"]["available"] is False


# ─── Checkout akzeptiert plan='flex' ────────────────────────────────────────


def test_checkout_accepts_flex_plan_slug(client, onboarded_org):
    """Ohne Stripe-Config liefert checkout 503 — NICHT 422 'Ungueltiger plan'.
    Damit ist sichergestellt, dass der Slug 'flex' validiert."""
    r = client.post("/api/billing/checkout?plan=flex")
    assert r.status_code == 503, r.text


def test_checkout_rejects_unknown_plan(client, onboarded_org):
    r = client.post("/api/billing/checkout?plan=banana")
    assert r.status_code == 422


# ─── Flex hat KEIN commitment_until (Issue #13) ──────────────────────────────


def test_flex_subscription_does_not_set_commitment_until(db_session, monkeypatch):
    """Webhook-Aktivierung auf Flex-Preis darf KEIN commitment_until setzen."""
    from datetime import datetime
    from app.models.organization import Organization

    org = Organization(
        name="FlexCo",
        pruefteil="1a",
        subscription_tier="trial",
        stripe_customer_id="cus_flex",
    )
    db_session.add(org)
    db_session.commit()

    monkeypatch.setattr(settings, "stripe_price_id_flex", "price_flex", raising=False)
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    event = {
        "id": "evt_flex_1",
        "type": "customer.subscription.updated",
        "data": {
            "object": {
                "id": "sub_flex_1",
                "customer": "cus_flex",
                "status": "active",
                "current_period_end": int(datetime(2026, 8, 1).timestamp()),
                "metadata": {"org_id": str(org.id)},
                "items": {"data": [{"price": {"id": "price_flex"}}]},
            }
        },
    }
    billing_service.handle_event(db_session, event)
    db_session.refresh(org)
    assert org.subscription_status == "active"
    assert org.subscription_tier == "pro"
    # Kern-Assertion: KEIN commitment_until bei Flex-Abo.
    assert org.commitment_until is None


def test_single_subscription_still_sets_commitment_until(db_session, monkeypatch):
    """Gegenprobe: Ein Single-Abo setzt commitment_until weiterhin auf 24 Monate."""
    from datetime import datetime
    from app.models.organization import Organization

    org = Organization(
        name="SingleCo",
        pruefteil="1a",
        subscription_tier="trial",
        stripe_customer_id="cus_single",
    )
    db_session.add(org)
    db_session.commit()

    monkeypatch.setattr(settings, "stripe_price_id", "price_single", raising=False)
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    event = {
        "id": "evt_single_1",
        "type": "customer.subscription.updated",
        "data": {
            "object": {
                "id": "sub_single_1",
                "customer": "cus_single",
                "status": "active",
                "current_period_end": int(datetime(2026, 8, 1).timestamp()),
                "metadata": {"org_id": str(org.id)},
                "items": {"data": [{"price": {"id": "price_single"}}]},
            }
        },
    }
    billing_service.handle_event(db_session, event)
    db_session.refresh(org)
    assert org.commitment_until is not None
