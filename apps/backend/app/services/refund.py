"""Refund-Service — 30-Tage-Geld-zurueck-Garantie (Issue #91).

Wir versprechen Neukunden eine 30-Tage-Geld-zurueck-Garantie als
Risiko-Umkehr. Damit dieser Versprechen operativ haltbar ist, gibt es
ein Self-Service-Antragsformular im Konto-Bereich. Dieser Service
kapselt die Fachregel "Antrag nur innerhalb von 30 Tagen seit Abo-Start
zulaessig" und legt den Antrags-Datensatz an.

Tenant-Isolation
----------------
``org_id`` ist die einzige Mandantengrenze — der API-Layer liefert sie
aus ``ctx.org_id``, NIE aus dem Body. Der Service ist hier defensiv
und legt ``RefundRequest.org_id = org_id`` aus dem Argument an, ohne
Body-Felder durchzureichen.

Frist-Bestimmung
----------------
``Organization`` traegt heute kein dezidiertes
``subscription_created_at`` — wir leiten den Abo-Start aus
``commitment_until - billing_commitment_months`` ab (so wird
``commitment_until`` im Webhook gesetzt). Faellt
``commitment_until`` weg (z.B. trial-only), ist die Garantie de facto
nicht aktiv → Antrag wird per ``RefundOutOfWindow`` blockiert.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.organization import Organization
from app.models.refund_request import RefundRequest


# 30-Tage-Geld-zurueck-Garantie — bewusst als Modul-Konstante, damit Tests
# (und Marketing-Komponenten via OpenAPI) eine einzige Quelle der Wahrheit haben.
REFUND_WINDOW_DAYS = 30


class RefundOutOfWindow(Exception):
    """Antrag liegt ausserhalb der 30-Tage-Frist (oder es gibt kein Abo)."""


@dataclass
class RefundWindow:
    """Antwort fuer GET /api/billing/refund-request: Frist-Status + letzter Antrag."""

    eligible: bool
    deadline: datetime | None
    days_left: int
    last_request: RefundRequest | None


def _subscription_started_at(org: Organization) -> datetime | None:
    """Schaetzt den Abo-Start aus ``commitment_until``.

    Im Stripe-Webhook (``billing_service._activate``) wird ``commitment_until``
    als ``utcnow + commitment_months`` gesetzt. Daraus rekonstruieren wir
    den Abo-Start. Ohne ``commitment_until`` ist kein Abo aktiv.
    """
    if org.commitment_until is None:
        return None
    return org.commitment_until - timedelta(days=30 * settings.billing_commitment_months)


def get_window(db: Session, org_id: int) -> RefundWindow:
    """Status-Endpoint fuer das Self-Service-Frontend.

    Liefert auch den letzten Antrag dieser Org (max. 1), damit das Frontend
    den aktuellen Bearbeitungsstand anzeigen kann.
    """
    org = db.get(Organization, org_id)
    last = (
        db.query(RefundRequest)
        .filter(RefundRequest.org_id == org_id)
        .order_by(RefundRequest.created_at.desc())
        .first()
    )

    started = _subscription_started_at(org) if org is not None else None
    if started is None:
        return RefundWindow(eligible=False, deadline=None, days_left=0, last_request=last)

    deadline = started + timedelta(days=REFUND_WINDOW_DAYS)
    delta = deadline - datetime.utcnow()
    days_left = max(0, delta.days + (1 if delta.total_seconds() > 0 else 0))
    return RefundWindow(
        eligible=delta.total_seconds() > 0 and last is None,
        deadline=deadline,
        days_left=days_left,
        last_request=last,
    )


def request_refund(
    db: Session, *, org_id: int, user_id: int | None, reason: str,
) -> RefundRequest:
    """Legt einen Erstattungsantrag an — wenn innerhalb der 30-Tage-Frist.

    Wirft ``RefundOutOfWindow``, wenn:
      * kein aktives Abo (keine ``commitment_until``),
      * der Antrag ausserhalb der 30 Tage seit Abo-Start liegt,
      * bereits ein Antrag fuer diese Org existiert (Doppel-Antrag).

    ``org_id`` MUSS vom API-Layer aus ``ctx.org_id`` kommen — niemals
    aus dem Body.
    """
    org = db.get(Organization, org_id)
    if org is None:
        raise RefundOutOfWindow("Organisation nicht gefunden.")

    started = _subscription_started_at(org)
    if started is None:
        raise RefundOutOfWindow(
            "Kein aktives Abo — die 30-Tage-Garantie ist nicht aktiv.",
        )

    now = datetime.utcnow()
    if now > started + timedelta(days=REFUND_WINDOW_DAYS):
        raise RefundOutOfWindow(
            "Die 30-Tage-Geld-zurueck-Garantie ist abgelaufen.",
        )

    existing = (
        db.query(RefundRequest)
        .filter(RefundRequest.org_id == org_id)
        .first()
    )
    if existing is not None:
        raise RefundOutOfWindow(
            "Es existiert bereits ein Erstattungsantrag fuer diese Org.",
        )

    req = RefundRequest(
        org_id=org_id,
        subscription_id=org.stripe_subscription_id,
        requested_by=user_id,
        reason=(reason or "").strip()[:5000],
        status="offen",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return req
