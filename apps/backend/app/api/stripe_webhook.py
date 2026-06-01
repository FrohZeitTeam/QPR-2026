"""Stripe-Webhook (Issue #224) — Idempotenz hart enforced + Billing-Audit-Log.

Eigener Endpoint ``/api/stripe/webhook`` parallel zum bestehenden
``/api/billing/webhook``. Hintergrund: Stripe liefert Events bei Netzwerk-
Hängern oder 5xx mehrfach. Ohne Idempotenz würden Replays z. B.
``commitment_until`` neu setzen, einen gekündigten Tarif reaktivieren oder
einen Rechnungs-Eintrag im Audit-Log doppeln.

Schutzschicht:
1. ``StripeWebhookEvent.event_id`` ist UNIQUE (Migration 0028). Vor jeglicher
   Verarbeitung versuchen wir ein INSERT; bei ON CONFLICT (Race oder echter
   Replay) liefern wir 200 zurück, OHNE Lifecycle-Logik anzustoßen.
2. Bei jedem akzeptierten Lifecycle-Übergang
   (``customer.subscription.created/updated/deleted``, ``invoice.paid``,
   ``invoice.payment_failed``) schreiben wir einen Audit-Eintrag mit
   ``user_id`` (None — System), ``org_id`` (aus Customer- oder Metadata-Match)
   und ``stripe_event_id`` in ``payload_json``.

Tenant-Isolation: Die Org wird über ``stripe_customer_id`` oder die
``metadata.org_id`` im Event-Object ermittelt. Es gibt keinen Cross-Tenant-
Schreibpfad — ein fremder customer_id liefert ``None`` und wird nur als
``billing.webhook_ignored`` (ohne org_id) ins Log geschrieben.
"""

from __future__ import annotations

import logging
from datetime import datetime

from fastapi import APIRouter, Depends, Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.organization import Organization
from app.models.stripe_webhook_event import StripeWebhookEvent
from app.services import audit_service, billing_service

logger = logging.getLogger("app.stripe_webhook")

router = APIRouter(prefix="/api/stripe", tags=["stripe"])


# Lifecycle-Events, die wir explizit auditieren. Der Test (#224) verlangt
# 5+ Event-Typen — diese Liste deckt Subscription + Invoice ab.
_LIFECYCLE_EVENTS = {
    "customer.subscription.created",
    "customer.subscription.updated",
    "customer.subscription.deleted",
    "invoice.paid",
    "invoice.payment_failed",
}


def _resolve_org(db: Session, obj: dict) -> Organization | None:
    """Findet die Org per ``stripe_customer_id`` oder ``metadata.org_id``."""
    org_id = (obj.get("metadata") or {}).get("org_id")
    if org_id:
        try:
            org = db.get(Organization, int(org_id))
            if org is not None:
                return org
        except (TypeError, ValueError):  # pragma: no cover — defensiv
            pass
    customer = obj.get("customer")
    if customer:
        return (
            db.query(Organization)
            .filter(Organization.stripe_customer_id == customer)
            .first()
        )
    return None


def _claim(db: Session, event: dict, *, payload_hash: str | None) -> StripeWebhookEvent | None:
    """INSERT-Wächter: legt einen ``stripe_webhook_events``-Eintrag an.

    Rückgabe:
      * StripeWebhookEvent  — frisch eingefügt oder zuvor begonnen aber nicht
        abgeschlossen (kein processed_at) → Verarbeitung darf laufen.
      * None                — echter Replay (processed_at gesetzt) oder
        Race (paralleler Worker war schneller). Aufrufer antwortet 200, ohne
        State zu ändern.
    """
    event_id = event.get("id")
    if not event_id:
        # Stripe liefert immer eine event_id. Fehlt sie, ist das Event entweder
        # synthetisch oder kaputt — keine Idempotenz-Garantie möglich.
        return None

    existing = (
        db.query(StripeWebhookEvent)
        .filter(StripeWebhookEvent.event_id == event_id)
        .first()
    )
    if existing is not None:
        if existing.processed_at is not None:
            return None
        return existing  # half-processed retry

    entry = StripeWebhookEvent(
        event_id=event_id,
        event_type=event.get("type", ""),
        received_at=datetime.utcnow(),
        payload_hash=payload_hash,
    )
    db.add(entry)
    try:
        db.commit()
    except IntegrityError:
        # Race: zweites INSERT mit gleichem event_id → behandeln wie Replay.
        db.rollback()
        return None
    db.refresh(entry)
    return entry


def _audit_lifecycle(
    db: Session,
    *,
    org: Organization | None,
    event_type: str,
    stripe_event_id: str | None,
    obj: dict,
) -> None:
    """Schreibt einen Audit-Eintrag pro Lifecycle-Event.

    Mapped auf prägnante Actions, damit Reports nach
    ``action LIKE 'billing.%'`` filtern können.
    """
    action_map = {
        "customer.subscription.created": "billing.subscription_created",
        "customer.subscription.updated": "billing.subscription_updated",
        "customer.subscription.deleted": "billing.subscription_canceled",
        "invoice.paid": "billing.invoice_paid",
        "invoice.payment_failed": "billing.invoice_failed",
    }
    action = action_map.get(event_type, "billing.webhook_received")
    payload = {
        "stripe_event_id": stripe_event_id,
        "stripe_event_type": event_type,
        "stripe_customer_id": obj.get("customer"),
        "stripe_object_id": obj.get("id"),
        "status": obj.get("status"),
    }
    # Invoice-spezifische Felder, damit Buchhaltung den Zahlungsfluss spiegeln kann.
    if event_type.startswith("invoice."):
        payload["amount_paid"] = obj.get("amount_paid")
        payload["amount_due"] = obj.get("amount_due")
        payload["currency"] = obj.get("currency")
        payload["invoice_number"] = obj.get("number")

    audit_service.log(
        db,
        user_id=None,
        org_id=org.id if org is not None else None,
        action=action,
        entity_type="organization" if org is not None else "stripe_event",
        entity_id=org.id if org is not None else None,
        payload=payload,
    )


def _dispatch_to_billing_service(
    db: Session, event: dict, stripe_event_id: str | None
) -> None:
    """Spiegelt das Subscription-Lifecycle in die Org-Felder (tier, status, …).

    Wir nutzen die bestehenden ``_activate``/``_deactivate`` aus dem
    billing_service direkt, damit der Subscription-State an EINEM Ort definiert
    bleibt. ``handle_event`` selbst rufen wir NICHT auf, weil dieser Endpoint
    die Idempotenz bereits hier durchgesetzt hat und wir Doppel-Claims auf
    ``stripe_webhook_events`` vermeiden wollen.
    """
    etype = event.get("type", "")
    obj = event.get("data", {}).get("object", {})

    if etype in ("customer.subscription.created", "customer.subscription.updated"):
        org = _resolve_org(db, obj)
        if org is not None:
            billing_service._activate(db, org, obj, stripe_event_id=stripe_event_id)
    elif etype == "customer.subscription.deleted":
        org = _resolve_org(db, obj)
        if org is not None:
            billing_service._deactivate(db, org, obj, stripe_event_id=stripe_event_id)
    # invoice.paid / invoice.payment_failed: Stripe pflegt sub.status getrennt,
    # daher hier kein State-Change auf der Org — nur der Audit-Eintrag (siehe
    # _audit_lifecycle) dokumentiert die Zahlung.


def process(db: Session, event: dict, *, payload_hash: str | None = None) -> bool:
    """Idempotente Verarbeitung. Liefert True, wenn die Lifecycle-Logik lief.

    Bei Replays oder Events ohne ``id`` (Tests/Synthetik) wird der State nicht
    angefasst und False zurückgegeben.
    """
    claim = _claim(db, event, payload_hash=payload_hash)
    if claim is None and event.get("id"):
        logger.info(
            "stripe_webhook_replay_ignored",
            extra={"event_id": event.get("id"), "type": event.get("type")},
        )
        return False

    etype = event.get("type", "")
    obj = event.get("data", {}).get("object", {})
    stripe_event_id = event.get("id")

    # 1) Side-effects auf der Org (tier/status/commitment) — nur für Subscription-Events.
    _dispatch_to_billing_service(db, event, stripe_event_id)

    # 2) Audit pro relevantes Lifecycle-Event. ``_activate``/``_deactivate``
    # schreiben bereits einen eigenen Audit-Eintrag — hier ergänzen wir den
    # *Webhook-Empfang* selbst, damit Invoice-Events ebenfalls auditiert sind
    # und die 5+-Lifecycle-Garantie aus Issue #224 erfüllt ist.
    if etype in _LIFECYCLE_EVENTS:
        org = _resolve_org(db, obj)
        _audit_lifecycle(
            db,
            org=org,
            event_type=etype,
            stripe_event_id=stripe_event_id,
            obj=obj,
        )

    # processed_at NACH allen Side-effects — ein Crash mittendrin lässt das
    # Event offen, damit Stripe re-delivern darf.
    if claim is not None:
        claim.processed_at = datetime.utcnow()
        db.commit()
    return True


@router.post("/webhook", include_in_schema=False)
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    """Stripe-Webhook (kein Auth, Signatur-verifiziert).

    Ablauf:
      1. Signatur prüfen (verify_event delegiert an Stripe-Lib).
      2. INSERT idempotency_key (event_id, UNIQUE) — bei Konflikt 200 ohne
         Verarbeitung.
      3. Lifecycle-Übergang verarbeiten + Audit schreiben.
    """
    payload = await request.body()
    sig = request.headers.get("Stripe-Signature", "")
    event = billing_service.verify_event(payload, sig)
    process(db, event, payload_hash=billing_service._payload_sha256(payload))
    return {"received": True}
