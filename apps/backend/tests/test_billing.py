"""Tests für Billing (Stripe) — ohne echte Stripe-Calls."""

from datetime import datetime

from app.core.settings import settings
from app.models.audit_log import AuditLog
from app.models.organization import Organization
from app.models.stripe_webhook_event import StripeWebhookEvent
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


# ─── Idempotenz & Audit (Issue #224) ─────────────────────────────────────────

def _make_subscription_event(*, event_id: str, sub_id: str, customer: str, org_id: int,
                             status: str = "active",
                             period_end: datetime = datetime(2027, 1, 1)) -> dict:
    return {
        "id": event_id,
        "type": "customer.subscription.updated",
        "data": {"object": {
            "id": sub_id, "customer": customer, "status": status,
            "current_period_end": int(period_end.timestamp()),
            "metadata": {"org_id": str(org_id)},
        }},
    }


def test_handle_event_idempotent_replay_is_noop(db_session, monkeypatch):
    """Replay derselben event_id darf weder commitment_until verschieben
    noch einen zweiten Audit-Eintrag erzeugen (Issue #224)."""
    org = Organization(name="Idem", pruefteil="1a", subscription_tier="trial",
                       stripe_customer_id="cus_idem")
    db_session.add(org)
    db_session.commit()
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    event = _make_subscription_event(
        event_id="evt_replay_1", sub_id="sub_idem", customer="cus_idem", org_id=org.id,
    )

    # Erstverarbeitung: Org wird aktiviert, Commitment & Audit gesetzt.
    billing_service.handle_event(db_session, event, payload_hash="hash_v1")
    db_session.refresh(org)
    commitment_first = org.commitment_until
    assert commitment_first is not None
    assert org.subscription_tier == "pro"

    audits_first = (
        db_session.query(AuditLog)
        .filter(AuditLog.action.like("billing.%"))
        .all()
    )
    assert len(audits_first) == 1
    assert audits_first[0].payload_json["stripe_event_id"] == "evt_replay_1"

    # Replay: identische event_id → idempotenter no-op.
    billing_service.handle_event(db_session, event, payload_hash="hash_v1")
    db_session.refresh(org)
    assert org.commitment_until == commitment_first, "commitment_until darf bei Replay NICHT neu starten"

    audits_after = (
        db_session.query(AuditLog)
        .filter(AuditLog.action.like("billing.%"))
        .all()
    )
    assert len(audits_after) == 1, "Replay erzeugt keinen zweiten Audit-Eintrag"

    # Genau ein stripe_webhook_events-Eintrag, processed_at gesetzt.
    rows = db_session.query(StripeWebhookEvent).all()
    assert len(rows) == 1
    assert rows[0].event_id == "evt_replay_1"
    assert rows[0].processed_at is not None
    assert rows[0].payload_hash == "hash_v1"


def test_handle_event_cancel_after_activate_replay_does_not_reactivate(db_session, monkeypatch):
    """Selbst wenn ein altes „activate"-Event nach einer Kündigung erneut
    eintrifft, darf der gekündigte Tarif nicht reaktiviert werden."""
    org = Organization(name="ReplayCanceled", pruefteil="1a", subscription_tier="trial",
                       stripe_customer_id="cus_rc")
    db_session.add(org)
    db_session.commit()
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    activate = _make_subscription_event(
        event_id="evt_activate", sub_id="sub_rc", customer="cus_rc", org_id=org.id,
    )
    billing_service.handle_event(db_session, activate)

    cancel = {
        "id": "evt_cancel",
        "type": "customer.subscription.deleted",
        "data": {"object": {"id": "sub_rc", "customer": "cus_rc", "status": "canceled"}},
    }
    billing_service.handle_event(db_session, cancel)
    db_session.refresh(org)
    assert org.subscription_tier == "free"

    # Stripe liefert das alte activate-Event erneut → Idempotenz schützt.
    billing_service.handle_event(db_session, activate)
    db_session.refresh(org)
    assert org.subscription_tier == "free", "Replay darf gekündigten Tarif nicht reaktivieren"


def test_handle_event_writes_audit_with_stripe_event_id(db_session, monkeypatch):
    """Audit-Eintrag muss stripe_event_id, tier_before/after und commitment_until tragen."""
    org = Organization(name="Audited", pruefteil="1a", subscription_tier="trial",
                       stripe_customer_id="cus_aud")
    db_session.add(org)
    db_session.commit()
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    event = _make_subscription_event(
        event_id="evt_audit_1", sub_id="sub_aud", customer="cus_aud", org_id=org.id,
    )
    billing_service.handle_event(db_session, event)

    audits = (
        db_session.query(AuditLog)
        .filter(AuditLog.action.like("billing.%"))
        .all()
    )
    assert len(audits) == 1
    payload = audits[0].payload_json
    assert payload["stripe_event_id"] == "evt_audit_1"
    assert payload["tier_before"] == "trial"
    assert payload["tier_after"] == "pro"
    assert payload["commitment_until"] is not None
    # Aktivierung aus Trial heraus → 'activated', nicht nur 'synced'.
    assert audits[0].action == "billing.subscription_activated"
    assert audits[0].org_id == org.id


def test_handle_event_cancel_writes_audit(db_session):
    org = Organization(name="CancelAudit", pruefteil="1a", subscription_tier="pro",
                       stripe_customer_id="cus_cx", stripe_subscription_id="sub_cx")
    db_session.add(org)
    db_session.commit()

    event = {
        "id": "evt_cancel_1",
        "type": "customer.subscription.deleted",
        "data": {"object": {"id": "sub_cx", "customer": "cus_cx", "status": "canceled"}},
    }
    billing_service.handle_event(db_session, event)

    audits = (
        db_session.query(AuditLog)
        .filter(AuditLog.action == "billing.subscription_cancelled")
        .all()
    )
    assert len(audits) == 1
    payload = audits[0].payload_json
    assert payload["stripe_event_id"] == "evt_cancel_1"
    assert payload["tier_before"] == "pro"
    assert payload["tier_after"] == "free"


def test_webhook_endpoint_idempotent_via_http(client, db_session, monkeypatch):
    """Zwei POSTs mit derselben Stripe-event_id → zweiter ist no-op."""
    org = Organization(name="HTTP-Idem", pruefteil="1a", subscription_tier="trial",
                       stripe_customer_id="cus_http")
    db_session.add(org)
    db_session.commit()
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    captured_event = _make_subscription_event(
        event_id="evt_http_1", sub_id="sub_http", customer="cus_http", org_id=org.id,
    )

    # verify_event bypassen — wir testen die Idempotenz, nicht die Stripe-Lib.
    monkeypatch.setattr(billing_service, "verify_event", lambda payload, sig: captured_event)

    r1 = client.post("/api/billing/webhook", content=b"{}", headers={"Stripe-Signature": "x"})
    assert r1.status_code == 200, r1.text
    r2 = client.post("/api/billing/webhook", content=b"{}", headers={"Stripe-Signature": "x"})
    assert r2.status_code == 200, r2.text

    rows = db_session.query(StripeWebhookEvent).all()
    assert len(rows) == 1, "Replay darf keinen zweiten Eintrag schreiben"
    audits = db_session.query(AuditLog).filter(AuditLog.action.like("billing.%")).all()
    assert len(audits) == 1, "Replay darf keinen zweiten Audit-Eintrag schreiben"


# ─── Self-Serve-Upgrade Single → Multi (Issue #227) ─────────────────────────


def _enable_billing(monkeypatch):
    """Stripe-Konfiguration in den Settings simulieren (kein echter API-Call)."""
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_x", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id", "price_single", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id_multi", "price_multi", raising=False)


class _FakeSubscriptions:
    """Minimaler Stripe-Stub: retrieve liefert Items-Liste, modify gibt Status zurück."""

    def __init__(self):
        self.last_modify_kwargs: dict | None = None

    def retrieve(self, sub_id):  # noqa: D401
        return {
            "id": sub_id,
            "status": "active",
            "items": {"data": [{"id": "si_existing", "price": {"id": "price_single"}}]},
        }

    def Modify(self, sub_id, **kwargs):  # pragma: no cover — alternative API
        return self.modify(sub_id, **kwargs)

    def modify(self, sub_id, **kwargs):
        self.last_modify_kwargs = {"sub_id": sub_id, **kwargs}
        return {"id": sub_id, "status": "active"}


class _FakeStripe:
    def __init__(self):
        self.Subscription = _FakeSubscriptions()
        self.api_key = None


def _patch_stripe(monkeypatch) -> _FakeStripe:
    fake = _FakeStripe()
    monkeypatch.setattr(billing_service, "_stripe", lambda: fake)
    return fake


def test_change_plan_single_to_multi_updates_org_and_audit(client, onboarded_org, db_session, monkeypatch):
    """Self-Serve-Upgrade: Inhaber wechselt aktives Single-Abo auf Multi."""
    _enable_billing(monkeypatch)
    fake = _patch_stripe(monkeypatch)

    # Org auf 'aktives Single-Abo' bringen.
    org = db_session.query(Organization).first()
    org.subscription_tier = "pro"
    org.subscription_status = "active"
    org.stripe_customer_id = "cus_change"
    org.stripe_subscription_id = "sub_change"
    db_session.commit()

    r = client.post("/api/billing/change-plan", json={"target_tier": "multi"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["tier"] == "multi"
    assert body["changed"] is True

    db_session.refresh(org)
    assert org.subscription_tier == "multi"

    # Stripe-API: Modify mit korrektem Item + neuem Preis aufgerufen.
    assert fake.Subscription.last_modify_kwargs is not None
    kw = fake.Subscription.last_modify_kwargs
    assert kw["sub_id"] == "sub_change"
    assert kw["items"] == [{"id": "si_existing", "price": "price_multi"}]

    # Audit-Eintrag billing.plan_changed
    audits = (
        db_session.query(AuditLog)
        .filter(AuditLog.action == "billing.plan_changed")
        .all()
    )
    assert len(audits) == 1
    payload = audits[0].payload_json
    assert payload["tier_before"] == "pro"
    assert payload["tier_after"] == "multi"
    assert payload["stripe_subscription_id"] == "sub_change"
    assert payload["stripe_price_id"] == "price_multi"


def test_change_plan_idempotent_when_already_multi(client, onboarded_org, db_session, monkeypatch):
    """Zweiter Aufruf bei tier='multi' → no-op (kein Stripe-Call, kein Audit)."""
    _enable_billing(monkeypatch)
    fake = _patch_stripe(monkeypatch)

    org = db_session.query(Organization).first()
    org.subscription_tier = "multi"
    org.subscription_status = "active"
    org.stripe_customer_id = "cus_idem"
    org.stripe_subscription_id = "sub_idem"
    db_session.commit()

    r = client.post("/api/billing/change-plan", json={"target_tier": "multi"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["tier"] == "multi"
    assert body["changed"] is False

    # Kein Stripe-Modify-Call.
    assert fake.Subscription.last_modify_kwargs is None

    # Kein billing.plan_changed-Audit erzeugt.
    audits = (
        db_session.query(AuditLog)
        .filter(AuditLog.action == "billing.plan_changed")
        .all()
    )
    assert len(audits) == 0


def test_change_plan_forbidden_for_non_inhaber(client, onboarded_org, db_session, monkeypatch):
    """Nicht-Inhaber (qmb) → 403."""
    _enable_billing(monkeypatch)

    # qmb einladen + einloggen.
    inv = client.post(
        "/api/org/members/invite",
        json={
            "email": "qmb_upgrade@muster.de",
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
        json={"email": "qmb_upgrade@muster.de", "password": "verysecret123"},
    )
    assert login.status_code == 200, login.text

    r = client.post("/api/billing/change-plan", json={"target_tier": "multi"})
    assert r.status_code == 403, r.text


def test_change_plan_rejects_unknown_target_tier(client, onboarded_org, monkeypatch):
    """Unbekanntes target_tier → 422 (kein Stripe-Call)."""
    _enable_billing(monkeypatch)
    _patch_stripe(monkeypatch)
    r = client.post("/api/billing/change-plan", json={"target_tier": "enterprise"})
    assert r.status_code == 422, r.text


def test_change_plan_requires_active_subscription(client, onboarded_org, db_session, monkeypatch):
    """Ohne aktives Abo → 409, keine Org-Mutation."""
    _enable_billing(monkeypatch)
    _patch_stripe(monkeypatch)

    org = db_session.query(Organization).first()
    org.subscription_tier = "trial"
    org.subscription_status = None
    org.stripe_subscription_id = None
    db_session.commit()

    r = client.post("/api/billing/change-plan", json={"target_tier": "multi"})
    assert r.status_code == 409, r.text


def test_webhook_endpoint_bad_signature_returns_400(client, monkeypatch):
    """Signatur-Fehlerpfad bleibt 400 — Idempotenz greift erst NACH verify."""
    # Billing aktivieren, sonst kommt 503 statt 400.
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_x", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id", "price_x", raising=False)
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test", raising=False)

    r = client.post(
        "/api/billing/webhook",
        content=b"{\"id\": \"evt_x\"}",
        headers={"Stripe-Signature": "t=0,v1=invalid"},
    )
    assert r.status_code == 400, r.text
