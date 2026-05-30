"""Billing-Endpunkte — prefix /api/billing.

Ein Tarif (80 €/Monat, 24 Monate Mindestlaufzeit) via Stripe Checkout.
Ohne Stripe-Konfiguration meldet /status billing_enabled=false; checkout/portal
geben dann 503 (Frontend zeigt „Kontakt aufnehmen").
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.core.settings import settings
from app.db.session import get_db
from app.repositories.organization_repository import get_organization_by_id
from app.services import billing_service

router = APIRouter(prefix="/api/billing", tags=["billing"])


class BillingStatus(BaseModel):
    billing_enabled: bool
    subscription_status: str | None
    subscription_tier: str
    current_period_end: str | None
    commitment_until: str | None
    has_subscription: bool
    price_eur: int
    commitment_months: int
    # Multi-Zugang (#100)
    multi_billing_enabled: bool
    price_eur_multi: int
    is_multi: bool
    # Träger-Standort: über das Träger-Abo freigeschaltet, kein Eigen-Abo/Checkout.
    is_standort: bool


class CheckoutResponse(BaseModel):
    url: str


class ChangePlanRequest(BaseModel):
    target_tier: str = "multi"


class ChangePlanResponse(BaseModel):
    tier: str
    changed: bool


@router.get("/status", response_model=BillingStatus)
def billing_status(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    org = get_organization_by_id(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")
    return BillingStatus(
        billing_enabled=settings.billing_enabled,
        subscription_status=org.subscription_status,
        subscription_tier=org.subscription_tier,
        current_period_end=org.current_period_end.isoformat() if org.current_period_end else None,
        commitment_until=org.commitment_until.isoformat() if org.commitment_until else None,
        has_subscription=bool(org.stripe_subscription_id),
        price_eur=settings.billing_price_eur,
        commitment_months=settings.billing_commitment_months,
        multi_billing_enabled=settings.multi_billing_enabled,
        price_eur_multi=settings.billing_price_eur_multi,
        is_multi=org.subscription_tier == "multi",
        is_standort=org.parent_org_id is not None,
    )


@router.post("/checkout", response_model=CheckoutResponse)
def checkout(
    plan: str = "single",
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Startet das Abo (nur Inhaber). plan='single' (80 €) oder 'multi' (199 €)."""
    if plan not in ("single", "multi"):
        raise HTTPException(status_code=422, detail="Ungültiger plan (single|multi).")
    org = get_organization_by_id(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")

    # Träger-Standort (#100): über das Multi-Abo des Trägers freigeschaltet — darf
    # KEIN eigenes Abo abschließen (sonst Doppelberechnung). Freischaltung läuft beim Träger.
    if org.parent_org_id is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Dieser Standort ist über das Träger-Abo freigeschaltet. "
            "Ein eigenes Abo ist nicht nötig.",
        )

    # Schutz vor Doppel-Abschluss: bereits aktives/laufendes Abo → kein zweiter Checkout.
    if org.stripe_subscription_id and org.subscription_status in ("active", "trialing"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Es besteht bereits ein aktives Abo. Verwalten Sie es über das Kundenportal.",
        )

    base = settings.frontend_base_url.rstrip("/") or ""
    url = billing_service.create_checkout_session(
        db, org,
        success_url=f"{base}/konto?billing=success",
        cancel_url=f"{base}/konto?billing=cancel",
        plan=plan,
    )
    return CheckoutResponse(url=url)


@router.post("/change-plan", response_model=ChangePlanResponse)
def change_plan(
    body: ChangePlanRequest,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Self-Serve-Upgrade Single → Multi (#227).

    Wechselt die bestehende Stripe-Subscription auf den Multi-Preis (Proration via
    Stripe-Default). Nur für Inhaber, idempotent bei bereits aktivem Multi-Zugang.
    """
    if body.target_tier != "multi":
        raise HTTPException(status_code=422, detail="Nur target_tier='multi' wird unterstützt.")
    org = get_organization_by_id(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")

    # Träger-Standort hat kein eigenes Abo → kein Plan-Wechsel.
    if org.parent_org_id is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Dieser Standort ist über das Träger-Abo freigeschaltet.",
        )

    result = billing_service.change_plan(db, org, target_tier=body.target_tier)
    return ChangePlanResponse(tier=result["tier"], changed=result["changed"])


@router.post("/portal", response_model=CheckoutResponse)
def portal(
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Stripe-Billing-Portal (Zahlungsdaten/Rechnungen). Nur Inhaber."""
    org = get_organization_by_id(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")
    base = settings.frontend_base_url.rstrip("/") or ""
    url = billing_service.create_portal_session(db, org, return_url=f"{base}/konto")
    return CheckoutResponse(url=url)


@router.post("/webhook", include_in_schema=False)
async def webhook(request: Request, db: Session = Depends(get_db)):
    """Stripe-Webhook (keine Auth, Signatur-verifiziert).

    Idempotenz (Issue #224): handle_event prüft die event_id gegen die Tabelle
    stripe_webhook_events. Replays werden früh ausgesondert, bevor Org-Felder
    angefasst werden.
    """
    payload = await request.body()
    sig = request.headers.get("Stripe-Signature", "")
    event = billing_service.verify_event(payload, sig)
    billing_service.handle_event(
        db, event, payload_hash=billing_service._payload_sha256(payload)
    )
    return {"received": True}
