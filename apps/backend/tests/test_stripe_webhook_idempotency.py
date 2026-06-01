"""Tests für Stripe-Webhook-Idempotenz + Audit-Log (Issue #224).

Deckt zwei harte Garantien ab:

1. **Replay-Schutz**: Zweimaliges Anliefern derselben Stripe-event_id darf
   nur einen State-Change und einen Audit-Eintrag erzeugen — auch wenn der
   zweite POST denselben Inhalt hat. Garantiert durch das UNIQUE-Constraint
   auf ``stripe_webhook_events.event_id``.

2. **Audit-Vollständigkeit**: Jeder der fünf Billing-Lifecycle-Events
   (subscription.created/updated/deleted, invoice.paid, invoice.payment_failed)
   muss einen ``billing.*``-Audit-Eintrag mit ``stripe_event_id``,
   ``user_id=None`` (System-Action) und ``org_id`` schreiben.
"""

from __future__ import annotations

from datetime import datetime

from app.api import stripe_webhook
from app.core.settings import settings
from app.models.audit_log import AuditLog
from app.models.organization import Organization
from app.models.stripe_webhook_event import StripeWebhookEvent
from app.services import billing_service


# ─── Helpers ─────────────────────────────────────────────────────────────────


def _subscription_event(
    *,
    event_id: str,
    event_type: str,
    sub_id: str,
    customer: str,
    org_id: int,
    status: str = "active",
) -> dict:
    return {
        "id": event_id,
        "type": event_type,
        "data": {
            "object": {
                "id": sub_id,
                "customer": customer,
                "status": status,
                "current_period_end": int(datetime(2027, 1, 1).timestamp()),
                "metadata": {"org_id": str(org_id)},
            }
        },
    }


def _invoice_event(
    *,
    event_id: str,
    event_type: str,
    customer: str,
    org_id: int,
    amount_paid: int = 8000,
    amount_due: int = 8000,
    invoice_number: str = "INV-001",
) -> dict:
    return {
        "id": event_id,
        "type": event_type,
        "data": {
            "object": {
                "id": "in_" + event_id,
                "customer": customer,
                "status": "paid" if event_type == "invoice.paid" else "open",
                "amount_paid": amount_paid,
                "amount_due": amount_due,
                "currency": "eur",
                "number": invoice_number,
                "metadata": {"org_id": str(org_id)},
            }
        },
    }


# ─── 1) Idempotenz-Garantie: Replay erzeugt nur einen State-Change ───────────


def test_replay_same_event_id_yields_single_state_change(db_session, monkeypatch):
    """Zwei process()-Aufrufe mit identischer event_id → genau 1× Aktivierung."""
    org = Organization(
        name="Replay", pruefteil="1a", subscription_tier="trial",
        stripe_customer_id="cus_replay",
    )
    db_session.add(org)
    db_session.commit()
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    event = _subscription_event(
        event_id="evt_replay",
        event_type="customer.subscription.updated",
        sub_id="sub_replay",
        customer="cus_replay",
        org_id=org.id,
    )

    # Erstaufruf: verarbeiten + Commitment setzen.
    ran_first = stripe_webhook.process(db_session, event, payload_hash="hash_a")
    assert ran_first is True
    db_session.refresh(org)
    first_commitment = org.commitment_until
    assert first_commitment is not None
    assert org.subscription_tier == "pro"

    # Replay: Idempotenz greift → process() liefert False, kein zweiter Sync.
    ran_second = stripe_webhook.process(db_session, event, payload_hash="hash_a")
    assert ran_second is False, "Replay darf process() nicht erneut laufen lassen"

    db_session.refresh(org)
    assert org.commitment_until == first_commitment, (
        "commitment_until darf bei Replay NICHT neu starten"
    )

    # Genau ein stripe_webhook_events-Eintrag und genau ein billing.*-Audit
    # für DAS Subscription-Event (das Webhook-Audit). billing_service._activate
    # schreibt zusätzlich noch einen activation-Audit — beide aus dem ERSTEN Lauf.
    rows = db_session.query(StripeWebhookEvent).all()
    assert len(rows) == 1
    assert rows[0].event_id == "evt_replay"
    assert rows[0].processed_at is not None

    audits = (
        db_session.query(AuditLog)
        .filter(AuditLog.action.like("billing.%"))
        .all()
    )
    # Wir erlauben hier 2 Einträge (activation + webhook-lifecycle), aber jedes
    # action darf NUR einmal vorkommen — sonst hätte der Replay sich
    # durchgemogelt.
    actions = [a.action for a in audits]
    assert len(actions) == len(set(actions)), (
        f"Replay erzeugt doppelte Audit-Actions: {actions}"
    )
    assert "billing.subscription_updated" in actions


def test_replay_via_http_endpoint(client, db_session, monkeypatch):
    """Zwei POSTs auf /api/stripe/webhook mit derselben event_id → 2x 200,
    aber nur ein Eintrag in stripe_webhook_events."""
    org = Organization(
        name="HTTPReplay", pruefteil="1a", subscription_tier="trial",
        stripe_customer_id="cus_http_r",
    )
    db_session.add(org)
    db_session.commit()
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    event = _subscription_event(
        event_id="evt_http_replay",
        event_type="customer.subscription.updated",
        sub_id="sub_http_r",
        customer="cus_http_r",
        org_id=org.id,
    )
    # Stripe-Signaturprüfung umgehen — getestet wird die Idempotenz, nicht die Lib.
    monkeypatch.setattr(billing_service, "verify_event", lambda payload, sig: event)

    r1 = client.post(
        "/api/stripe/webhook", content=b"{}", headers={"Stripe-Signature": "x"}
    )
    assert r1.status_code == 200, r1.text
    r2 = client.post(
        "/api/stripe/webhook", content=b"{}", headers={"Stripe-Signature": "x"}
    )
    assert r2.status_code == 200, r2.text

    rows = db_session.query(StripeWebhookEvent).all()
    assert len(rows) == 1, "Replay darf keinen zweiten Eintrag schreiben"

    # Keine doppelten Audit-Actions.
    audits = (
        db_session.query(AuditLog)
        .filter(AuditLog.action.like("billing.%"))
        .all()
    )
    actions = [a.action for a in audits]
    assert len(actions) == len(set(actions))


# ─── 2) Audit-Vollständigkeit: 5 Lifecycle-Events ────────────────────────────


def test_audit_log_contains_all_lifecycle_events(db_session, monkeypatch):
    """5 Stripe-Lifecycle-Events durchlaufen → 5 unterschiedliche billing.*-Actions
    im Audit-Log, alle mit stripe_event_id + org_id."""
    org = Organization(
        name="AuditFull", pruefteil="1a", subscription_tier="trial",
        stripe_customer_id="cus_audit_full",
    )
    db_session.add(org)
    db_session.commit()
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    events = [
        _subscription_event(
            event_id="evt_sub_created",
            event_type="customer.subscription.created",
            sub_id="sub_full",
            customer="cus_audit_full",
            org_id=org.id,
        ),
        _subscription_event(
            event_id="evt_sub_updated",
            event_type="customer.subscription.updated",
            sub_id="sub_full",
            customer="cus_audit_full",
            org_id=org.id,
        ),
        _invoice_event(
            event_id="evt_inv_paid",
            event_type="invoice.paid",
            customer="cus_audit_full",
            org_id=org.id,
            amount_paid=8000,
            invoice_number="INV-2026-001",
        ),
        _invoice_event(
            event_id="evt_inv_failed",
            event_type="invoice.payment_failed",
            customer="cus_audit_full",
            org_id=org.id,
            amount_paid=0,
            amount_due=8000,
            invoice_number="INV-2026-002",
        ),
        _subscription_event(
            event_id="evt_sub_deleted",
            event_type="customer.subscription.deleted",
            sub_id="sub_full",
            customer="cus_audit_full",
            org_id=org.id,
            status="canceled",
        ),
    ]

    for ev in events:
        stripe_webhook.process(db_session, ev)

    # Pro Event mindestens ein expliziter Webhook-Audit-Eintrag.
    expected_actions = {
        "billing.subscription_created",
        "billing.subscription_updated",
        "billing.invoice_paid",
        "billing.invoice_failed",
        "billing.subscription_canceled",
    }

    audits = (
        db_session.query(AuditLog)
        .filter(AuditLog.action.in_(expected_actions))
        .all()
    )
    actual_actions = {a.action for a in audits}
    assert expected_actions.issubset(actual_actions), (
        f"Fehlende Lifecycle-Actions: {expected_actions - actual_actions}"
    )

    # Jeder Audit-Eintrag trägt stripe_event_id + org_id + user_id=None (System).
    for a in audits:
        assert a.org_id == org.id, f"{a.action} ohne org_id"
        assert a.user_id is None, f"{a.action} darf kein user_id tragen (System-Action)"
        assert a.payload_json is not None
        assert a.payload_json.get("stripe_event_id"), (
            f"{a.action} ohne stripe_event_id im payload"
        )

    # 5 stripe_webhook_events-Einträge (einer pro event_id), alle processed.
    rows = db_session.query(StripeWebhookEvent).all()
    assert len(rows) == 5
    assert all(r.processed_at is not None for r in rows)

    # Invoice-Audits führen amount/currency mit — Buchhaltung kann darauf reporten.
    paid = next(a for a in audits if a.action == "billing.invoice_paid")
    assert paid.payload_json["amount_paid"] == 8000
    assert paid.payload_json["currency"] == "eur"
    assert paid.payload_json["invoice_number"] == "INV-2026-001"

    failed = next(a for a in audits if a.action == "billing.invoice_failed")
    assert failed.payload_json["amount_due"] == 8000


def test_unknown_event_type_is_not_audited(db_session):
    """Nicht-Lifecycle-Events (z. B. ping) → kein billing.*-Audit, aber Eintrag
    in stripe_webhook_events (Idempotenz-Speicher bleibt sauber)."""
    event = {
        "id": "evt_ping",
        "type": "ping",
        "data": {"object": {}},
    }
    stripe_webhook.process(db_session, event)

    audits = (
        db_session.query(AuditLog)
        .filter(AuditLog.action.like("billing.%"))
        .all()
    )
    assert len(audits) == 0

    rows = db_session.query(StripeWebhookEvent).all()
    assert len(rows) == 1
    assert rows[0].event_id == "evt_ping"


def test_event_without_id_is_not_persisted(db_session, monkeypatch):
    """Synthetische Events ohne id sollen NICHT in stripe_webhook_events landen
    (sonst würden Tests gegen das UNIQUE-Constraint laufen)."""
    org = Organization(
        name="NoId", pruefteil="1a", subscription_tier="trial",
        stripe_customer_id="cus_noid",
    )
    db_session.add(org)
    db_session.commit()
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    event = {
        "type": "customer.subscription.updated",
        "data": {"object": {
            "id": "sub_noid", "customer": "cus_noid", "status": "active",
            "current_period_end": int(datetime(2027, 1, 1).timestamp()),
            "metadata": {"org_id": str(org.id)},
        }},
    }
    stripe_webhook.process(db_session, event)

    rows = db_session.query(StripeWebhookEvent).all()
    assert len(rows) == 0, "Events ohne id dürfen nicht idempotent gespeichert werden"
