"""Billing über Stripe — ein Tarif (80 €/Monat, 24 Monate Mindestlaufzeit).

Design:
- Checkout (subscription mode) für den einen Preis (settings.stripe_price_id).
- Webhook hält die Org synchron (subscription_status, current_period_end,
  subscription_tier, commitment_until).
- Kündigung läuft NICHT self-service (telefonisches Onboarding/Offboarding) →
  das Customer-Portal wird nur für Zahlungsdaten/Rechnungen genutzt.

Ohne settings.billing_enabled wirft jede aktive Operation 503 (UI zeigt
stattdessen „Kontakt aufnehmen"). Stripe wird lazy importiert, damit das Paket
optional bleibt.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.organization import Organization

logger = logging.getLogger("app.billing")


def _stripe():
    if not settings.billing_enabled:
        raise HTTPException(status_code=503, detail="Billing ist nicht konfiguriert.")
    import stripe

    stripe.api_key = settings.stripe_secret_key
    return stripe


def _ensure_customer(db: Session, org: Organization) -> str:
    """Liefert die Stripe-Customer-ID der Org (legt bei Bedarf an)."""
    if org.stripe_customer_id:
        return org.stripe_customer_id
    stripe = _stripe()
    customer = stripe.Customer.create(
        name=org.name,
        email=org.billing_email or None,
        metadata={"org_id": str(org.id), "ik_number": org.ik_number or ""},
    )
    org.stripe_customer_id = customer["id"]
    db.commit()
    return customer["id"]


def _price_for_plan(plan: str) -> tuple[str, int]:
    """(price_id, anzeige_eur) für den gewählten Plan. 503, wenn nicht konfiguriert."""
    if plan == "multi":
        if not settings.stripe_price_id_multi:
            raise HTTPException(status_code=503, detail="Multi-Zugang ist nicht konfiguriert.")
        return settings.stripe_price_id_multi, settings.billing_price_eur_multi
    return settings.stripe_price_id, settings.billing_price_eur


def create_checkout_session(
    db: Session, org: Organization, *, success_url: str, cancel_url: str, plan: str = "single",
) -> str:
    """Erzeugt eine Stripe-Checkout-Session (Abo) und gibt die URL zurück.

    plan: 'single' (80 €) oder 'multi' (199 €, Träger-Bündel #100).
    """
    stripe = _stripe()
    price_id, price_eur = _price_for_plan(plan)
    customer_id = _ensure_customer(db, org)
    session = stripe.checkout.Session.create(
        mode="subscription",
        customer=customer_id,
        line_items=[{"price": price_id, "quantity": 1}],
        success_url=success_url,
        cancel_url=cancel_url,
        allow_promotion_codes=True,
        # Deutschsprachige, B2B-gerechte Checkout-Seite (#verschönern):
        locale="de",
        billing_address_collection="required",      # korrekte Rechnungsadresse
        tax_id_collection={"enabled": True},          # USt-IdNr für Geschäftskunden
        customer_update={"address": "auto", "name": "auto"},  # in Customer übernehmen
        custom_text={
            "submit": {
                "message": (
                    f"{price_eur} € netto pro Monat · "
                    f"{settings.billing_commitment_months} Monate Mindestlaufzeit · "
                    "Rechnung mit ausgewiesener MwSt. Jederzeit über das Kundenportal verwaltbar."
                )
            },
        },
        # Kein Stripe-Trial: Die 14 Tage „kostenlos testen, ohne Kreditkarte" laufen
        # bereits auf App-Ebene (org.trial_ends_at bei Registrierung). Der Checkout ist
        # der Abo-Abschluss NACH der Testphase und wird daher sofort berechnet.
        subscription_data={"metadata": {"org_id": str(org.id)}},
        metadata={"org_id": str(org.id)},
    )
    logger.info("billing_checkout_created", extra={"org_id": org.id, "session": session["id"]})
    return session["url"]


def create_portal_session(db: Session, org: Organization, *, return_url: str) -> str:
    """Stripe-Billing-Portal (Zahlungsdaten/Rechnungen). Kündigung läuft über uns."""
    if not org.stripe_customer_id:
        raise HTTPException(status_code=400, detail="Kein aktives Abo vorhanden.")
    stripe = _stripe()
    session = stripe.billing_portal.Session.create(
        customer=org.stripe_customer_id, return_url=return_url
    )
    return session["url"]


# ─── Webhook-Verarbeitung ────────────────────────────────────────────────────

def verify_event(payload: bytes, sig_header: str) -> dict:
    """Verifiziert die Stripe-Signatur und gibt das Event zurück."""
    stripe = _stripe()
    if not settings.stripe_webhook_secret:
        raise HTTPException(status_code=503, detail="Webhook-Secret fehlt.")
    try:
        return stripe.Webhook.construct_event(
            payload, sig_header, settings.stripe_webhook_secret
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("billing_webhook_bad_signature", extra={"error": str(exc)})
        raise HTTPException(status_code=400, detail="Ungültige Webhook-Signatur.")


def _org_by_customer(db: Session, customer_id: str | None, org_id: str | None) -> Organization | None:
    if org_id:
        org = db.get(Organization, int(org_id))
        if org:
            return org
    if customer_id:
        return (
            db.query(Organization)
            .filter(Organization.stripe_customer_id == customer_id)
            .first()
        )
    return None


def _tier_for_subscription(sub: dict) -> str:
    """Leitet den subscription_tier aus der Preis-ID des Abos ab (Multi vs. Einzel).
    Fällt auf settings.stripe_plan_tier zurück, wenn die Preis-ID unbekannt ist."""
    price_id = None
    try:
        items = (sub.get("items") or {}).get("data") or []
        if items:
            price_id = (items[0].get("price") or {}).get("id")
    except Exception:  # pragma: no cover — defensiv
        price_id = None
    if price_id and settings.stripe_price_id_multi and price_id == settings.stripe_price_id_multi:
        return "multi"
    if price_id and settings.stripe_price_id and price_id == settings.stripe_price_id:
        return settings.stripe_plan_tier
    return settings.stripe_plan_tier


def _activate(db: Session, org: Organization, sub: dict) -> None:
    org.stripe_subscription_id = sub.get("id")
    org.subscription_status = sub.get("status")
    cpe = sub.get("current_period_end")
    if cpe:
        org.current_period_end = datetime.utcfromtimestamp(int(cpe))
    active = sub.get("status") in ("active", "trialing")
    if active:
        org.subscription_tier = _tier_for_subscription(sub)
        if org.commitment_until is None:
            org.commitment_until = datetime.utcnow() + timedelta(
                days=30 * settings.billing_commitment_months
            )
    db.commit()
    logger.info(
        "billing_subscription_synced",
        extra={"org_id": org.id, "status": sub.get("status"), "tier": org.subscription_tier},
    )


def _deactivate(db: Session, org: Organization, sub: dict) -> None:
    org.subscription_status = sub.get("status") or "canceled"
    # Zugang bis Periodenende behalten; Tarif erst danach zurückstufen erledigt
    # der nächste Lauf/__ einfacher: sofort auf 'free' setzen wäre kundenunfreundlich.
    org.subscription_tier = "free"
    db.commit()
    logger.info("billing_subscription_canceled", extra={"org_id": org.id})


def handle_event(db: Session, event: dict) -> None:
    """Verarbeitet die relevanten Stripe-Events idempotent."""
    etype = event.get("type", "")
    obj = event.get("data", {}).get("object", {})

    if etype == "checkout.session.completed":
        org = _org_by_customer(db, obj.get("customer"), (obj.get("metadata") or {}).get("org_id"))
        sub_id = obj.get("subscription")
        if org and sub_id:
            sub = _stripe().Subscription.retrieve(sub_id)
            _activate(db, org, sub)
    elif etype in ("customer.subscription.created", "customer.subscription.updated"):
        org = _org_by_customer(db, obj.get("customer"), (obj.get("metadata") or {}).get("org_id"))
        if org:
            _activate(db, org, obj)
    elif etype == "customer.subscription.deleted":
        org = _org_by_customer(db, obj.get("customer"), (obj.get("metadata") or {}).get("org_id"))
        if org:
            _deactivate(db, org, obj)
    else:
        logger.debug("billing_event_ignored", extra={"type": etype})
