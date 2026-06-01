"""Digest-/Routine-API (P5).

Endpunkte:
  GET  /api/digest/settings        Abos der Org lesen
  PUT  /api/digest/settings        Abos setzen (enabled, weekday, recipients_role)
  GET  /api/digest/preview         Vorschau-Render (kein Versand)
  POST /api/digest/send-test       Test-Versand an den Aufrufer (kein Log)
  GET  /api/digest/unsubscribe     One-Click-Opt-out (öffentlich, HMAC-Token)
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, require_role
from app.db.session import get_db
from app.models.digest import DIGEST_KINDS, DigestSubscription
from app.models.organization import Organization
from app.schemas.digest import (
    DigestPreviewResponse,
    DigestRowOut,
    DigestSettingsResponse,
    DigestSettingsUpdate,
    DigestSubscriptionOut,
)
from app.services import digest_service, email_service
from app.services.funnel_service import verify_unsubscribe_token

logger = logging.getLogger("app.digest_api")

router = APIRouter(prefix="/api/digest", tags=["digest"])

_ALLOWED_ROLES = ("inhaber", "qmb")


# ─── Settings GET ─────────────────────────────────────────────────────────────

@router.get("/settings", response_model=DigestSettingsResponse)
def get_digest_settings(
    ctx: CurrentContext = Depends(require_role(*_ALLOWED_ROLES)),
    db: Session = Depends(get_db),
):
    """Abonnement-Einstellungen der eigenen Org lesen."""
    subs = digest_service.get_or_create_subscriptions(db, ctx.org_id)
    return DigestSettingsResponse(
        subscriptions=[DigestSubscriptionOut.model_validate(s) for s in subs]
    )


# ─── Settings PUT ─────────────────────────────────────────────────────────────

@router.put("/settings", response_model=DigestSettingsResponse)
def update_digest_settings(
    payload: DigestSettingsUpdate,
    ctx: CurrentContext = Depends(require_role(*_ALLOWED_ROLES)),
    db: Session = Depends(get_db),
):
    """Abonnement-Einstellungen setzen (enabled, weekday, recipients_role je kind)."""
    for item in payload.subscriptions:
        sub = (
            db.query(DigestSubscription)
            .filter(
                DigestSubscription.org_id == ctx.org_id,
                DigestSubscription.digest_kind == item.digest_kind,
            )
            .first()
        )
        if sub is None:
            sub = DigestSubscription(org_id=ctx.org_id, digest_kind=item.digest_kind)
            db.add(sub)
        sub.enabled = item.enabled
        sub.weekday = item.weekday
        sub.recipients_role = item.recipients_role

    db.commit()
    subs = digest_service.get_or_create_subscriptions(db, ctx.org_id)
    return DigestSettingsResponse(
        subscriptions=[DigestSubscriptionOut.model_validate(s) for s in subs]
    )


# ─── Preview GET ──────────────────────────────────────────────────────────────

@router.get("/preview", response_model=DigestPreviewResponse)
def preview_digest(
    kind: str = Query(..., description="digest_kind, z.B. 'weekly_overview'"),
    ctx: CurrentContext = Depends(require_role(*_ALLOWED_ROLES)),
    db: Session = Depends(get_db),
):
    """Vorschau-Render des nächsten Digests (kein Versand, ignoriert Idempotenz)."""
    if kind not in DIGEST_KINDS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unbekannter digest_kind: {kind!r}. Erlaubt: {sorted(DIGEST_KINDS)}",
        )
    try:
        payload = digest_service.build_preview(db, ctx.org_id, kind)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return DigestPreviewResponse(
        kind=payload.kind,
        period_key=payload.period_key,
        item_count=payload.item_count,
        rows=[DigestRowOut(category=r.category, text=r.text, extra=r.extra) for r in payload.rows],
    )


# ─── Test-Versand POST ────────────────────────────────────────────────────────

@router.post("/send-test", status_code=status.HTTP_200_OK)
def send_test_digest(
    kind: str = Query(..., description="digest_kind"),
    ctx: CurrentContext = Depends(require_role(*_ALLOWED_ROLES)),
    db: Session = Depends(get_db),
):
    """Test-Versand des Digests an den aufrufenden Nutzer.

    Umgeht die Idempotenz und schreibt KEIN digest_log — rein für QA/Vorschau.
    """
    if kind not in DIGEST_KINDS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unbekannter digest_kind: {kind!r}",
        )
    try:
        payload = digest_service.build_preview(db, ctx.org_id, kind)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    recipient = ctx.user.email
    if not recipient:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ihr Konto hat keine E-Mail-Adresse hinterlegt.",
        )

    from app.core.settings import settings as _settings
    from app.services.funnel_service import make_unsubscribe_token

    base = _settings.frontend_base_url.rstrip("/") if _settings.frontend_base_url else ""
    token = make_unsubscribe_token(ctx.org_id)
    unsub_url = f"{base}/api/digest/unsubscribe?token={token}&kind={kind}"

    org = db.get(Organization, ctx.org_id)
    org_name = org.name if org else "Ihre Organisation"

    rows_dicts = [{"category": r.category, "text": r.text} for r in payload.rows]

    delivered = False
    if kind == "weekly_overview":
        delivered = email_service.send_weekly_digest(
            to=[recipient], org_name=org_name,
            period_key=payload.period_key, rows=rows_dicts,
            unsubscribe_url=unsub_url,
        )
    elif kind == "training_guard":
        delivered = email_service.send_training_guard(
            to=[recipient], org_name=org_name,
            period_key=payload.period_key, rows=rows_dicts,
            unsubscribe_url=unsub_url,
        )
    elif kind == "event_routine_weekly":
        delivered = email_service.send_event_routine_weekly(
            to=[recipient], org_name=org_name,
            period_key=payload.period_key, rows=rows_dicts,
            unsubscribe_url=unsub_url,
        )
    elif kind == "event_routine_monthly":
        delivered = email_service.send_event_routine_monthly(
            to=[recipient], org_name=org_name,
            period_key=payload.period_key, rows=rows_dicts,
            unsubscribe_url=unsub_url,
        )

    return {
        "sent": delivered,
        "to": recipient,
        "kind": kind,
        "item_count": payload.item_count,
        "note": "Test-Versand — kein digest_log geschrieben.",
    }


# ─── Unsubscribe GET (öffentlich, HMAC-Token) ─────────────────────────────────

@router.get("/unsubscribe")
def unsubscribe_digest(
    token: str = Query(..., description="HMAC-Unsubscribe-Token"),
    kind: str = Query(..., description="digest_kind"),
    db: Session = Depends(get_db),
):
    """One-Click-Opt-out für genau den angegebenen Digest-Typ.

    Kein Login erforderlich. Setzt digest_subscriptions.enabled=False für kind.
    lifecycle_opt_out (Funnel) bleibt unberührt.
    """
    org_id = verify_unsubscribe_token(token)
    if org_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ungültiger oder abgelaufener Abmelde-Link.",
        )

    if kind not in DIGEST_KINDS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unbekannter digest_kind: {kind!r}",
        )

    sub = (
        db.query(DigestSubscription)
        .filter(
            DigestSubscription.org_id == org_id,
            DigestSubscription.digest_kind == kind,
        )
        .first()
    )
    if sub is None:
        sub = DigestSubscription(
            org_id=org_id, digest_kind=kind, enabled=False, recipients_role="inhaber,qmb"
        )
        db.add(sub)
    else:
        sub.enabled = False

    db.commit()
    logger.info("digest_unsubscribed", extra={"org_id": org_id, "kind": kind})

    return {
        "status": "abgemeldet",
        "kind": kind,
        "message": (
            f"Sie erhalten den Digest '{kind}' nicht mehr. "
            "Sie können das jederzeit in Ihren Konto-Einstellungen rückgängig machen."
        ),
    }
