"""Tests fuer den Self-Service-Checkout (Issue #72).

Deckt den Pfad ab, ueber den ein Trial-Inhaber direkt aus der App
einen Stripe-Checkout startet — ohne mailto-Umweg. Stripe ist komplett
gemockt; wir verifizieren das Verhalten des Endpoints inkl.

- happy path (Trial-Inhaber → Stripe-Session-URL),
- Multi-Variante (?plan=multi → richtige Preis-ID),
- Schutz vor Doppel-Abschluss (aktives Abo → 409),
- Standort darf kein eigenes Abo abschliessen (Träger-Multi → 409),
- billing nicht konfiguriert → 503 (kein Crash),
- Rolle: nur Inhaber kann checken (qmb → 403).

Diese Tests laufen ohne installiertes ``stripe``-Modul: ``billing_service._stripe``
wird global durch einen Fake ersetzt, der die in der Implementierung benutzten
API-Pfade abdeckt.
"""

from __future__ import annotations

import pytest

from app.core.settings import settings
from app.models.organization import Organization
from app.services import billing_service


# ─── Stripe-Fake ─────────────────────────────────────────────────────────────


class _FakeCustomers:
    def __init__(self) -> None:
        self.created: list[dict] = []

    def create(self, **kwargs):
        self.created.append(kwargs)
        return {"id": "cus_fake_self_service"}


class _FakeCheckoutSessions:
    def __init__(self) -> None:
        self.last_kwargs: dict | None = None

    def create(self, **kwargs):
        self.last_kwargs = kwargs
        return {
            "id": "cs_test_session",
            "url": "https://checkout.stripe.com/c/cs_test_session",
        }


class _FakeCheckout:
    def __init__(self) -> None:
        self.Session = _FakeCheckoutSessions()


class _FakeStripe:
    def __init__(self) -> None:
        self.Customer = _FakeCustomers()
        self.checkout = _FakeCheckout()
        self.api_key: str | None = None


@pytest.fixture()
def fake_stripe(monkeypatch) -> _FakeStripe:
    """Aktiviert Billing in den Settings + ersetzt billing_service._stripe."""
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_self_service", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id", "price_single_test", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id_multi", "price_multi_test", raising=False)
    monkeypatch.setattr(settings, "frontend_base_url", "https://app.example.test", raising=False)

    fake = _FakeStripe()
    monkeypatch.setattr(billing_service, "_stripe", lambda: fake)
    return fake


# ─── Tests ───────────────────────────────────────────────────────────────────


def test_trial_inhaber_checkout_returns_stripe_url(client, onboarded_org, db_session, fake_stripe):
    """Frisch onboardete Trial-Org → POST /checkout liefert Stripe-URL.

    Issue #72: Vorher musste der Inhaber eine E-Mail schreiben — jetzt klickt er
    und landet direkt in der Stripe-Session.
    """
    org = db_session.query(Organization).first()
    assert org is not None
    # Trial-Status: kein bestehendes Abo, kein Customer.
    assert org.stripe_subscription_id is None
    assert org.stripe_customer_id is None

    r = client.post("/api/billing/checkout")
    assert r.status_code == 200, r.text

    body = r.json()
    assert body["url"].startswith("https://checkout.stripe.com/")

    # Stripe-Customer wurde lazy angelegt + an Org gehaengt.
    db_session.refresh(org)
    assert org.stripe_customer_id == "cus_fake_self_service"
    assert len(fake_stripe.Customer.created) == 1

    # Session wurde mit dem Single-Preis und subscription-Mode angelegt.
    kw = fake_stripe.checkout.Session.last_kwargs
    assert kw is not None
    assert kw["mode"] == "subscription"
    assert kw["line_items"] == [{"price": "price_single_test", "quantity": 1}]
    # Success-/Cancel-URL gehen auf die App (nicht mailto, nicht Marketing).
    assert kw["success_url"].startswith("https://app.example.test/konto?billing=success")
    assert kw["cancel_url"].startswith("https://app.example.test/konto?billing=cancel")


def test_trial_inhaber_checkout_multi_uses_multi_price(client, onboarded_org, fake_stripe):
    """?plan=multi → Stripe-Session laeuft mit Multi-Preis (199 €)."""
    r = client.post("/api/billing/checkout?plan=multi")
    assert r.status_code == 200, r.text

    kw = fake_stripe.checkout.Session.last_kwargs
    assert kw is not None
    assert kw["line_items"] == [{"price": "price_multi_test", "quantity": 1}]


def test_checkout_blocked_when_active_subscription_exists(
    client, onboarded_org, db_session, fake_stripe
):
    """Mit aktivem Abo → 409, keine zweite Stripe-Session."""
    org = db_session.query(Organization).first()
    org.stripe_customer_id = "cus_existing"
    org.stripe_subscription_id = "sub_existing"
    org.subscription_status = "active"
    db_session.commit()

    r = client.post("/api/billing/checkout")
    assert r.status_code == 409, r.text
    # Es darf KEINE neue Stripe-Session erzeugt worden sein.
    assert fake_stripe.checkout.Session.last_kwargs is None


def test_checkout_blocked_for_standort_under_traeger_abo(
    client, onboarded_org, db_session, fake_stripe
):
    """Träger-Standort hat KEIN eigenes Abo → Checkout-Endpoint gibt 409."""
    # Fremd-Traeger anlegen + Standort daran haengen.
    traeger = Organization(name="Traeger", pruefteil="1a", subscription_tier="multi")
    db_session.add(traeger)
    db_session.commit()

    org = db_session.query(Organization).filter(Organization.name != "Traeger").first()
    assert org is not None
    org.parent_org_id = traeger.id
    db_session.commit()

    r = client.post("/api/billing/checkout")
    assert r.status_code == 409, r.text
    assert "Träger-Abo" in r.json()["detail"] or "Traeger-Abo" in r.json()["detail"]
    assert fake_stripe.checkout.Session.last_kwargs is None


def test_checkout_rejects_unknown_plan(client, onboarded_org, fake_stripe):
    """Nur 'single' und 'multi' werden akzeptiert."""
    r = client.post("/api/billing/checkout?plan=enterprise")
    assert r.status_code == 422, r.text
    assert fake_stripe.checkout.Session.last_kwargs is None


def test_checkout_503_when_billing_not_configured(client, onboarded_org, monkeypatch):
    """Ohne Stripe-Konfiguration → 503 statt Crash (UI zeigt Fallback)."""
    # WICHTIG: kein fake_stripe fixture — billing_service._stripe() laeuft mit
    # echtem Settings-Pfad, settings.billing_enabled ist false → 503.
    monkeypatch.setattr(settings, "stripe_secret_key", "", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id", "", raising=False)

    r = client.post("/api/billing/checkout")
    assert r.status_code == 503, r.text


def test_checkout_forbidden_for_non_inhaber(client, onboarded_org, fake_stripe):
    """qmb darf den Vollzugang NICHT buchen → 403, keine Stripe-Session."""
    inv = client.post(
        "/api/org/members/invite",
        json={
            "email": "qmb_checkout@muster.de",
            "password": "verysecret123",
            "first_name": "Qm",
            "last_name": "Beauftragte",
            "role": "qmb",
        },
    )
    assert inv.status_code in (200, 201), inv.text

    client.post("/auth/logout")
    login = client.post(
        "/auth/login",
        json={"email": "qmb_checkout@muster.de", "password": "verysecret123"},
    )
    assert login.status_code == 200, login.text

    r = client.post("/api/billing/checkout")
    assert r.status_code == 403, r.text
    assert fake_stripe.checkout.Session.last_kwargs is None
