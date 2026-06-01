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

import hashlib
import logging
from datetime import datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.organization import Organization
from app.models.stripe_webhook_event import StripeWebhookEvent
from app.services import audit_service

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


def _price_for_plan(plan: str) -> tuple[str, int, int]:
    """(price_id, anzeige_eur, commitment_months) für den gewählten Plan.

    Issue #13: ``flex`` (199 €/Monat, monatlich kündbar) als dritte Option neben
    ``single`` (80 €, 24 Monate) und ``multi`` (199 €, 24 Monate). 503, wenn der
    jeweilige Plan in den Settings nicht konfiguriert ist.
    """
    if plan == "multi":
        if not settings.stripe_price_id_multi:
            raise HTTPException(status_code=503, detail="Multi-Zugang ist nicht konfiguriert.")
        return (
            settings.stripe_price_id_multi,
            settings.billing_price_eur_multi,
            settings.billing_commitment_months,
        )
    if plan == "flex":
        if not settings.stripe_price_id_flex:
            raise HTTPException(status_code=503, detail="Flex-Plan ist nicht konfiguriert.")
        return (
            settings.stripe_price_id_flex,
            settings.billing_price_eur_flex,
            settings.billing_commitment_months_flex,
        )
    return (
        settings.stripe_price_id,
        settings.billing_price_eur,
        settings.billing_commitment_months,
    )


def create_checkout_session(
    db: Session, org: Organization, *, success_url: str, cancel_url: str, plan: str = "single",
) -> str:
    """Erzeugt eine Stripe-Checkout-Session (Abo) und gibt die URL zurück.

    plan: 'single' (80 €, 24 Monate), 'multi' (199 €, Träger-Bündel #100,
    24 Monate) oder 'flex' (199 €, monatlich kündbar, Issue #13).
    """
    stripe = _stripe()
    price_id, price_eur, commitment_months = _price_for_plan(plan)
    customer_id = _ensure_customer(db, org)
    # Issue #13: Flex-Plan hat KEINE Mindestlaufzeit — der Checkout-Hinweis
    # darf das nicht behaupten, sonst widerspricht er der Marketingaussage.
    commitment_text = (
        f"{commitment_months} Monate Mindestlaufzeit"
        if commitment_months > 0
        else "monatlich kündbar"
    )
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
                    f"{commitment_text} · "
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


def change_plan(db: Session, org: Organization, *, target_tier: str = "multi") -> dict:
    """Wechselt den Tarif einer Org direkt über die Stripe-Subscription-API.

    Self-Serve-Upgrade Single → Multi (Issue #227): Inhaber mit aktivem Einzel-Abo
    soll ohne neuen Checkout und ohne mailto-Umweg auf den Multi-Zugang wechseln
    können. Stripe übernimmt Proration automatisch (Standard-Verhalten).

    Idempotent: Wenn die Org bereits auf dem Ziel-Tier ist, no-op (kein Stripe-Call,
    kein Audit-Eintrag, kein Tier-Wechsel). Gibt das aktualisierte Bild zurück.

    Aktuell nur target_tier='multi' unterstützt (Downgrade läuft weiterhin manuell
    über Telefon-Offboarding — siehe Kommentar im Modul-Docstring).
    """
    if target_tier != "multi":
        raise HTTPException(
            status_code=422,
            detail="Nur Wechsel auf 'multi' wird unterstützt.",
        )

    # Idempotenz: schon Multi → no-op.
    if org.subscription_tier == "multi":
        return {
            "tier": org.subscription_tier,
            "changed": False,
            "stripe_subscription_id": org.stripe_subscription_id,
        }

    if not org.stripe_subscription_id:
        raise HTTPException(
            status_code=409,
            detail="Kein aktives Abo vorhanden — bitte zuerst abschließen.",
        )
    if org.subscription_status not in ("active", "trialing"):
        raise HTTPException(
            status_code=409,
            detail="Abo ist nicht aktiv — Plan-Wechsel nicht möglich.",
        )

    new_price_id, _, _ = _price_for_plan("multi")
    stripe = _stripe()

    # Aktuelles Item ermitteln, damit wir es ersetzen (nicht hinzufügen).
    sub = stripe.Subscription.retrieve(org.stripe_subscription_id)
    items = (sub.get("items") or {}).get("data") or []
    if not items:
        raise HTTPException(
            status_code=409,
            detail="Stripe-Abo hat keine Items — bitte Support kontaktieren.",
        )
    current_item_id = items[0].get("id")

    tier_before = org.subscription_tier
    updated = stripe.Subscription.modify(
        org.stripe_subscription_id,
        items=[{"id": current_item_id, "price": new_price_id}],
        proration_behavior="create_prorations",
        metadata={"org_id": str(org.id)},
    )

    # Lokalen Org-Stand sofort spiegeln (Webhook synct später zusätzlich).
    org.subscription_tier = "multi"
    new_status = updated.get("status") if isinstance(updated, dict) else getattr(updated, "status", None)
    if new_status:
        org.subscription_status = new_status
    db.commit()

    audit_service.log(
        db,
        user_id=None,
        org_id=org.id,
        action="billing.plan_changed",
        entity_type="organization",
        entity_id=org.id,
        payload={
            "stripe_subscription_id": org.stripe_subscription_id,
            "tier_before": tier_before,
            "tier_after": org.subscription_tier,
            "stripe_price_id": new_price_id,
        },
    )
    logger.info(
        "billing_plan_changed",
        extra={"org_id": org.id, "tier_before": tier_before, "tier_after": "multi"},
    )

    return {
        "tier": org.subscription_tier,
        "changed": True,
        "stripe_subscription_id": org.stripe_subscription_id,
    }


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


def _is_flex_subscription(sub: dict) -> bool:
    """True, wenn das Abo auf dem Flex-Plan läuft (199 €, monatlich kündbar).

    Issue #13: Wir erkennen Flex-Abos rein über die ``stripe_price_id_flex``-
    Settings-Variable. Ist sie nicht gesetzt, kann kein Abo Flex sein → False.
    """
    if not settings.stripe_price_id_flex:
        return False
    try:
        items = (sub.get("items") or {}).get("data") or []
        if not items:
            return False
        price_id = (items[0].get("price") or {}).get("id")
        return price_id == settings.stripe_price_id_flex
    except Exception:  # pragma: no cover — defensiv
        return False


def _tier_for_subscription(sub: dict) -> str:
    """Leitet den subscription_tier aus der Preis-ID des Abos ab (Multi vs. Einzel).
    Fällt auf settings.stripe_plan_tier zurück, wenn die Preis-ID unbekannt ist.

    Multi-Zugang-Restposten (#108): Wenn die price_id NICHT in unserer
    PRICE_TO_TIER-Abbildung steht (z. B. unkonfiguriertes Setting oder neuer
    Tarif im Stripe-Dashboard angelegt), ist der stille Fallback auf den
    Einzel-Tarif gefährlich — ein Multi-Kunde würde fälschlich als Einzel
    geführt und bekäme das Standort-Bündel nicht. Wir loggen das deshalb als
    `log.error` + Sentry-Capture, damit wir den Drift früh sehen, und fallen
    *erst danach* auf den konfigurierten Default zurück."""
    price_id = None
    try:
        items = (sub.get("items") or {}).get("data") or []
        if items:
            price_id = (items[0].get("price") or {}).get("id")
    except Exception:  # pragma: no cover — defensiv
        price_id = None

    # Bekannte Preis-IDs → Tier-Zuordnung (zentral, damit ein einziger Ort
    # die Wahrheit hält). Flex-Plan teilt sich den Single-Tier (= voller
    # Funktionsumfang, nur Vertrags-/Preis-Unterschied) — siehe Issue #13.
    price_to_tier: dict[str, str] = {}
    if settings.stripe_price_id_multi:
        price_to_tier[settings.stripe_price_id_multi] = "multi"
    if settings.stripe_price_id:
        price_to_tier[settings.stripe_price_id] = settings.stripe_plan_tier
    if settings.stripe_price_id_flex:
        price_to_tier[settings.stripe_price_id_flex] = settings.stripe_plan_tier

    if price_id and price_id in price_to_tier:
        return price_to_tier[price_id]

    # Mismatch: Stripe lieferte eine Preis-ID, die wir nicht kennen.
    # `not price_id` ist ein eigener (harmloser) Fall — Stripe-Sub ohne Items
    # passiert bei Trials/Drafts. Nur echte Mismatches alarmieren.
    if price_id:
        logger.error(
            "billing_price_tier_mismatch",
            extra={
                "price_id": price_id,
                "sub_id": sub.get("id"),
                "known_price_ids": list(price_to_tier.keys()),
                "fallback_tier": settings.stripe_plan_tier,
            },
        )
        try:  # pragma: no cover — Sentry ist optional/nur in Prod konfiguriert
            import sentry_sdk

            sentry_sdk.capture_message(
                "billing_price_tier_mismatch",
                level="error",
            )
        except Exception:  # noqa: BLE001
            pass
    return settings.stripe_plan_tier


def _activate(db: Session, org: Organization, sub: dict, *, stripe_event_id: str | None = None) -> None:
    tier_before = org.subscription_tier
    commitment_before = org.commitment_until
    org.stripe_subscription_id = sub.get("id")
    org.subscription_status = sub.get("status")
    cpe = sub.get("current_period_end")
    if cpe:
        org.current_period_end = datetime.utcfromtimestamp(int(cpe))
    active = sub.get("status") in ("active", "trialing")
    if active:
        org.subscription_tier = _tier_for_subscription(sub)
        # Flex-Plan (Issue #13): KEIN commitment_until setzen — der Kunde
        # ist explizit monatlich kündbar und darf nicht im Nachhinein an
        # eine 24-Monats-Frist gebunden werden.
        if org.commitment_until is None and not _is_flex_subscription(sub):
            org.commitment_until = datetime.utcnow() + timedelta(
                days=30 * settings.billing_commitment_months
            )
    db.commit()
    logger.info(
        "billing_subscription_synced",
        extra={"org_id": org.id, "status": sub.get("status"), "tier": org.subscription_tier},
    )
    # Audit-Eintrag erst NACH commit — die Org-Felder spiegeln den neuen Stand.
    # Auf 'activated' mappen, sobald der Tarif erstmalig aus dem Free/Trial-Status
    # heraus aktiviert wurde; sonst 'synced' (Periodenwechsel, Adresse, …).
    action = (
        "billing.subscription_activated"
        if active and tier_before in (None, "free", "trial")
        else "billing.subscription_synced"
    )
    audit_service.log(
        db,
        user_id=None,
        org_id=org.id,
        action=action,
        entity_type="organization",
        entity_id=org.id,
        payload={
            "stripe_event_id": stripe_event_id,
            "stripe_subscription_id": org.stripe_subscription_id,
            "status": org.subscription_status,
            "tier_before": tier_before,
            "tier_after": org.subscription_tier,
            "commitment_until_before": commitment_before.isoformat() if commitment_before else None,
            "commitment_until": org.commitment_until.isoformat() if org.commitment_until else None,
        },
    )


def _deactivate(db: Session, org: Organization, sub: dict, *, stripe_event_id: str | None = None) -> None:
    tier_before = org.subscription_tier
    org.subscription_status = sub.get("status") or "canceled"
    # Zugang bis Periodenende behalten; Tarif erst danach zurückstufen erledigt
    # der nächste Lauf/__ einfacher: sofort auf 'free' setzen wäre kundenunfreundlich.
    org.subscription_tier = "free"
    db.commit()
    logger.info("billing_subscription_canceled", extra={"org_id": org.id})
    audit_service.log(
        db,
        user_id=None,
        org_id=org.id,
        action="billing.subscription_cancelled",
        entity_type="organization",
        entity_id=org.id,
        payload={
            "stripe_event_id": stripe_event_id,
            "stripe_subscription_id": org.stripe_subscription_id,
            "status": org.subscription_status,
            "tier_before": tier_before,
            "tier_after": org.subscription_tier,
            "commitment_until": org.commitment_until.isoformat() if org.commitment_until else None,
        },
    )


def _claim_event(db: Session, event: dict, *, payload_hash: str | None = None) -> StripeWebhookEvent | None:
    """Idempotenz-Wächter. Legt einen ``stripe_webhook_events``-Eintrag an und
    gibt ihn zurück — oder ``None``, wenn das Event bereits verarbeitet wurde.

    Wir nutzen das UNIQUE-Constraint auf ``event_id`` als Race-Schutz: ein
    paralleler zweiter Worker scheitert beim INSERT mit IntegrityError und
    sieht denselben „already processed"-Zweig.
    """
    event_id = event.get("id")
    if not event_id:
        # Stripe liefert immer eine event_id. Fehlt sie, ist das Event entweder
        # synthetisch (Test) oder kaputt — in beiden Fällen NICHT idempotent
        # speichern, sonst würde der Test-Pfad gegen das UNIQUE prallen.
        return None

    existing = (
        db.query(StripeWebhookEvent)
        .filter(StripeWebhookEvent.event_id == event_id)
        .first()
    )
    if existing is not None:
        if existing.processed_at is not None:
            return None  # bereits erfolgreich verarbeitet → echter Replay
        # Vorheriger Versuch ist zwischendurch gestorben (kein processed_at).
        # Diesen Eintrag wiederverwenden statt zweiten INSERT zu provozieren.
        return existing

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
        # Race: ein paralleler Worker war schneller. Sicherheitshalber zurückrollen
        # und so behandeln wie einen normalen Replay.
        db.rollback()
        return None
    db.refresh(entry)
    return entry


def handle_event(db: Session, event: dict, *, payload_hash: str | None = None) -> None:
    """Verarbeitet die relevanten Stripe-Events idempotent.

    Erkennt Replays über ``stripe_webhook_events.event_id`` und bricht dann
    früh ab, BEVOR ``_activate``/``_deactivate`` Org-Felder anfasst. So kann ein
    re-delivertes Event weder ``commitment_until`` zurücksetzen noch einen
    gekündigten Tarif reaktivieren.
    """
    claim = _claim_event(db, event, payload_hash=payload_hash)
    if claim is None and event.get("id"):
        logger.info(
            "billing_webhook_replay_ignored",
            extra={"event_id": event.get("id"), "type": event.get("type")},
        )
        return

    stripe_event_id = event.get("id")
    etype = event.get("type", "")
    obj = event.get("data", {}).get("object", {})

    if etype == "checkout.session.completed":
        org = _org_by_customer(db, obj.get("customer"), (obj.get("metadata") or {}).get("org_id"))
        sub_id = obj.get("subscription")
        if org and sub_id:
            sub = _stripe().Subscription.retrieve(sub_id)
            _activate(db, org, sub, stripe_event_id=stripe_event_id)
    elif etype in ("customer.subscription.created", "customer.subscription.updated"):
        org = _org_by_customer(db, obj.get("customer"), (obj.get("metadata") or {}).get("org_id"))
        if org:
            _activate(db, org, obj, stripe_event_id=stripe_event_id)
    elif etype == "customer.subscription.deleted":
        org = _org_by_customer(db, obj.get("customer"), (obj.get("metadata") or {}).get("org_id"))
        if org:
            _deactivate(db, org, obj, stripe_event_id=stripe_event_id)
    else:
        logger.debug("billing_event_ignored", extra={"type": etype})

    # processed_at erst am Schluss — ein Crash mittendrin lässt das Event
    # offen, damit Stripe es erneut zustellen darf.
    if claim is not None:
        claim.processed_at = datetime.utcnow()
        db.commit()


def _payload_sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()
