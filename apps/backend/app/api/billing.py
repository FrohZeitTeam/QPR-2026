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
from app.models.stripe_plan import StripePlan
from app.repositories.organization_repository import get_organization_by_id
from app.services import billing_service
from app.services import refund as refund_service

router = APIRouter(prefix="/api/billing", tags=["billing"])


# ─── Plan-Katalog (Issue #13) ────────────────────────────────────────────────

class BillingPlan(BaseModel):
    slug: str
    name: str
    tier: str
    price_eur: int
    commitment_months: int
    description: str | None = None
    available: bool  # Stripe-Price-ID konfiguriert? → checkout-faehig
    is_monthly_cancelable: bool


class BillingPlansResponse(BaseModel):
    plans: list[BillingPlan]


# Fallback-Katalog, wenn die Tabelle ``stripe_plans`` noch leer ist (z. B.
# Migration nicht gelaufen oder gerade frisch leergefegte Test-DB). Hält den
# Endpoint deterministisch und erlaubt das Marketing-Frontend, sich auf
# stabile Slugs zu verlassen — auch ohne DB-Seed.
_FALLBACK_PLANS: tuple[dict, ...] = (
    {
        "slug": "single",
        "name": "QPR-2026 Vollzugang (24 Monate)",
        "tier": "pro",
        "price_eur": 80,
        "commitment_months": 24,
        "description": "Voller Funktionsumfang fuer einen Dienst. 24 Monate Mindestlaufzeit.",
        "sort_order": 10,
    },
    {
        "slug": "flex",
        "name": "QPR-2026 Vollzugang (monatlich kuendbar)",
        "tier": "pro",
        "price_eur": 199,
        "commitment_months": 0,
        "description": "Monatlich kuendbar, keine Mindestlaufzeit.",
        "sort_order": 20,
    },
    {
        "slug": "multi",
        "name": "Multi-Zugang (Traeger)",
        "tier": "multi",
        "price_eur": 199,
        "commitment_months": 24,
        "description": "Unbegrenzt Standorte unter einem Konto.",
        "sort_order": 30,
    },
)


def _plan_available(slug: str, db_price_id: str | None) -> bool:
    """Ein Plan ist nur dann checkout-faehig, wenn (a) Stripe konfiguriert ist
    UND (b) der spezifische Plan eine Stripe-Price-ID hat. Wir prüfen beides
    explizit, damit ein DB-Eintrag ohne Stripe-Setup im Katalog erscheint
    (z. B. fuer eine ‚coming soon'-Karte), aber Checkout korrekt 503 liefert.
    """
    if not settings.stripe_secret_key:
        return False
    # DB-Spalte ist autoritativ; falls leer, fallback auf Settings-Variablen.
    if db_price_id:
        return True
    if slug == "single":
        return bool(settings.stripe_price_id)
    if slug == "multi":
        return bool(settings.stripe_price_id_multi)
    if slug == "flex":
        return bool(settings.stripe_price_id_flex)
    return False


@router.get("/plans", response_model=BillingPlansResponse)
def list_plans(db: Session = Depends(get_db)):
    """Verfuegbare Abo-Plaene (Issue #13).

    Quelle: Tabelle ``stripe_plans`` (Migration 0053). Wenn die Tabelle leer
    ist (frische Test-DB ohne Seed), liefern wir den Fallback-Katalog —
    so wird das Marketing-Frontend nie mit einer leeren Liste alleingelassen.
    """
    rows = (
        db.query(StripePlan)
        .filter(StripePlan.active.is_(True))
        .order_by(StripePlan.sort_order.asc(), StripePlan.id.asc())
        .all()
    )
    if rows:
        plans = [
            BillingPlan(
                slug=row.slug,
                name=row.name,
                tier=row.tier,
                price_eur=row.price_eur,
                commitment_months=row.commitment_months,
                description=row.description,
                available=_plan_available(row.slug, row.stripe_price_id),
                is_monthly_cancelable=row.commitment_months == 0,
            )
            for row in rows
        ]
    else:
        plans = [
            BillingPlan(
                slug=p["slug"],
                name=p["name"],
                tier=p["tier"],
                price_eur=p["price_eur"],
                commitment_months=p["commitment_months"],
                description=p["description"],
                available=_plan_available(p["slug"], None),
                is_monthly_cancelable=p["commitment_months"] == 0,
            )
            for p in _FALLBACK_PLANS
        ]
    return BillingPlansResponse(plans=plans)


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
    """Startet das Abo (nur Inhaber).

    plan='single' (80 €, 24 Monate), 'multi' (199 €, Träger, 24 Monate) oder
    'flex' (199 €, monatlich kündbar, Issue #13).
    """
    if plan not in ("single", "multi", "flex"):
        raise HTTPException(status_code=422, detail="Ungültiger plan (single|multi|flex).")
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


class RefundRequestIn(BaseModel):
    reason: str = ""


class RefundRequestOut(BaseModel):
    id: int
    status: str
    created_at: str
    reason: str


class RefundWindowOut(BaseModel):
    eligible: bool
    deadline: str | None
    days_left: int
    window_days: int
    last_request: RefundRequestOut | None


@router.post("/refund-request", response_model=RefundRequestOut, status_code=201)
def post_refund_request(
    body: RefundRequestIn,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """30-Tage-Geld-zurueck-Garantie (Issue #91) — Self-Service-Antrag.

    Nur Inhaber. ``org_id`` kommt IMMER aus ``ctx`` (Tenant-Isolation).
    Ausserhalb der 30-Tage-Frist → 403.
    """
    try:
        req = refund_service.request_refund(
            db, org_id=ctx.org_id, user_id=ctx.user.id, reason=body.reason,
        )
    except refund_service.RefundOutOfWindow as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    return RefundRequestOut(
        id=req.id,
        status=req.status,
        created_at=req.created_at.isoformat(),
        reason=req.reason,
    )


@router.get("/refund-request", response_model=RefundWindowOut)
def get_refund_request(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Status: 30-Tage-Frist, verbleibende Tage, letzter Antrag."""
    win = refund_service.get_window(db, ctx.org_id)
    last_out: RefundRequestOut | None = None
    if win.last_request is not None:
        last_out = RefundRequestOut(
            id=win.last_request.id,
            status=win.last_request.status,
            created_at=win.last_request.created_at.isoformat(),
            reason=win.last_request.reason,
        )
    return RefundWindowOut(
        eligible=win.eligible,
        deadline=win.deadline.isoformat() if win.deadline else None,
        days_left=win.days_left,
        window_days=refund_service.REFUND_WINDOW_DAYS,
        last_request=last_out,
    )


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
