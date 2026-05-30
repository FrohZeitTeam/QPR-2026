"""Lifecycle-/Onboarding-E-Mail-Funnel für Trial-/Bestandskunden.

Zeit-/zustandsgesteuerte Sequenz, täglich per Cron (`python -m scripts.email_funnel`)
ausgewertet. Empfänger ist der Inhaber der Org. Idempotenz über die Tabelle
email_funnel_sent (org_id, step_key). Abmeldung über signierten Unsubscribe-Link
(setzt organizations.lifecycle_opt_out) — transaktionale Mails sind unberührt.

Schritte:
  welcome        sofort beim Onboarding (Begrüßung + erster Schritt)
  activate_check Tag 2, falls noch kein Readiness-Check angelegt
  tip_mappe      Tag 5, Prüfungsmappe/Generator erklären
  trial_ending   <= 3 Tage vor Trial-Ende (falls nicht zahlend)
  trial_ended    nach Trial-Ende (falls nicht zahlend)
  winback        7 Tage nach Trial-Ende (falls weiterhin nicht zahlend)
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.email_funnel import EmailFunnelSent
from app.models.organization import Organization
from app.models.readiness import ReadinessAssessment
from app.models.user import User
from app.services import email_service

logger = logging.getLogger("app.funnel")

# Optionaler Sentry-Hook: nur melden, wenn das SDK initialisiert ist.
try:  # pragma: no cover - reine Import-Resilienz
    import sentry_sdk  # type: ignore
except Exception:  # noqa: BLE001
    sentry_sdk = None  # type: ignore


def _report_org_error(org_id: int, scope: str, exc: BaseException) -> None:
    """Loggt Fehler pro Org und meldet — falls verfügbar — an Sentry.

    Wir wollen unter keinen Umständen, dass eine kaputte Org den ganzen
    Cron-Lauf killt; deshalb wird hier defensiv geschluckt und protokolliert.
    """
    logger.exception(
        "%s_failed", scope, extra={"org_id": org_id, "error": str(exc)}
    )
    if sentry_sdk is not None:
        try:  # pragma: no cover - reine Telemetrie
            sentry_sdk.capture_exception(exc)
        except Exception:  # noqa: BLE001
            pass

_PAID_TIERS = {"basis", "pro", "integration"}


# ─── Unsubscribe-Token (HMAC, kein State nötig) ───────────────────────────────

def make_unsubscribe_token(org_id: int) -> str:
    mac = hmac.new(settings.secret_key.encode(), str(org_id).encode(), hashlib.sha256).hexdigest()[:32]
    return f"{org_id}.{mac}"


def verify_unsubscribe_token(token: str) -> int | None:
    try:
        oid_str, mac = token.split(".", 1)
        expected = hmac.new(settings.secret_key.encode(), oid_str.encode(), hashlib.sha256).hexdigest()[:32]
        if hmac.compare_digest(mac, expected):
            return int(oid_str)
    except Exception:  # noqa: BLE001
        return None
    return None


# ─── Kontext + Schritt-Definition ─────────────────────────────────────────────

@dataclass
class _Ctx:
    days_since: int
    has_assessment: bool
    is_paid: bool
    trial_days_left: int | None  # None = kein Trial-Datum


@dataclass
class _Step:
    key: str
    due: Callable[[_Ctx], bool]
    build: Callable[[Organization, dict], tuple[str, str]]  # (subject, body_html)


def _is_paid(org: Organization) -> bool:
    return org.subscription_tier in _PAID_TIERS or org.subscription_status == "active"


def _links() -> dict:
    base = settings.frontend_base_url.rstrip("/")
    return {
        "base": base,
        "dashboard": f"{base}/dashboard",
        "readiness": f"{base}/readiness",
        "dokumente": f"{base}/dokumente",
        "abo": f"{base}/konto?billing=start#abo",
    }


def _btn(href: str, label: str) -> str:
    return (
        f'<a href="{href}" style="display:inline-block;background:#2e86c1;color:#fff;'
        f'text-decoration:none;padding:10px 18px;border-radius:6px;font-weight:600">{label}</a>'
    )


# ── Schritt-Vorlagen ──────────────────────────────────────────────────────────

def _b_welcome(org, l):
    return (
        "Willkommen bei QPR-2026",
        f"<p>Herzlich willkommen!</p>"
        f"<p>Sie bereiten <strong>{org.name}</strong> jetzt strukturiert auf die "
        f"MD-Qualitätsprüfung vor. Der beste erste Schritt: Ihr <strong>Readiness-Check</strong> — "
        f"er zeigt in wenigen Minuten, wo Sie stehen.</p>"
        f"<p style='margin:18px 0'>{_btn(l['readiness'], 'Readiness-Check starten')}</p>"
        f"<p style='font-size:13px;color:#666'>Fragen? Antworten Sie einfach auf diese E-Mail.</p>",
    )


def _b_activate(org, l):
    return (
        "Ihr erster Readiness-Check — in 10 Minuten erledigt",
        f"<p>Sie haben Ihren Readiness-Check noch nicht begonnen.</p>"
        f"<p>Er ist die Grundlage für alles Weitere: Sie sehen Ihre Ampel je Qualitätsbereich "
        f"und eine konkrete Lückenliste — also genau das, woran Sie vor der Prüfung arbeiten sollten.</p>"
        f"<p style='margin:18px 0'>{_btn(l['readiness'], 'Jetzt starten')}</p>",
    )


def _b_tip_mappe(org, l):
    return (
        "Tipp: Ihre Prüfungsmappe & Dokumente",
        f"<p>Wussten Sie schon? QPR-2026 bündelt Ihre Nachweise zu einer prüffertigen "
        f"<strong>Prüfungsmappe</strong> und erstellt fehlende Dokumente (Hygieneplan, "
        f"Konzepte u.v.m.) als saubere Vorlage.</p>"
        f"<p style='margin:18px 0'>{_btn(l['dokumente'], 'Dokumente & Mappe ansehen')}</p>",
    )


def _b_trial_ending(org, l):
    return (
        "Ihr Testzeitraum endet bald",
        f"<p>Ihr kostenloser Testzeitraum für <strong>{org.name}</strong> läuft in Kürze aus.</p>"
        f"<p>Möchten Sie ohne Unterbrechung weiterarbeiten? Wir richten Sie gern persönlich ein "
        f"— oder Sie schließen direkt ab.</p>"
        f"<p style='margin:18px 0'>{_btn(l['abo'], 'Weiter mit QPR-2026')}</p>"
        f"<p style='font-size:13px;color:#666'>Lieber telefonisch? Schreiben Sie uns an "
        f"info@froehlichdienste.de.</p>",
    )


def _b_trial_ended(org, l):
    return (
        "So geht es nach Ihrem Test weiter",
        f"<p>Ihr Testzeitraum ist abgelaufen. Ihre Daten bleiben erhalten — Sie können jederzeit "
        f"weitermachen.</p>"
        f"<p>Gerade jetzt, vor dem Stichtag 1.7.2026, lohnt sich eine lückenlose Vorbereitung.</p>"
        f"<p style='margin:18px 0'>{_btn(l['abo'], 'Konto reaktivieren')}</p>",
    )


def _b_winback(org, l):
    return (
        "Sollen wir Ihnen den Einstieg abnehmen?",
        f"<p>Wir würden <strong>{org.name}</strong> gern bei der Prüfungsvorbereitung unterstützen.</p>"
        f"<p>Auf Wunsch übernehmen wir das Onboarding telefonisch und zeigen Ihnen in 20 Minuten, "
        f"wie Sie mit QPR-2026 prüfungssicher werden.</p>"
        f"<p style='margin:18px 0'>{_btn('mailto:info@froehlichdienste.de?subject=QPR-2026%20Beratung', 'Beratungstermin anfragen')}</p>",
    )


STEPS: list[_Step] = [
    _Step("welcome", lambda c: True, _b_welcome),
    _Step("activate_check", lambda c: c.days_since >= 2 and not c.has_assessment and not c.is_paid, _b_activate),
    _Step("tip_mappe", lambda c: c.days_since >= 5 and not c.is_paid, _b_tip_mappe),
    _Step("trial_ending", lambda c: c.trial_days_left is not None and 0 <= c.trial_days_left <= 3 and not c.is_paid, _b_trial_ending),
    _Step("trial_ended", lambda c: c.trial_days_left is not None and c.trial_days_left < 0 and not c.is_paid, _b_trial_ended),
    _Step("winback", lambda c: c.trial_days_left is not None and c.trial_days_left <= -7 and not c.is_paid, _b_winback),
]


# ─── Ausführung ───────────────────────────────────────────────────────────────

def _inhaber(db: Session, org_id: int) -> User | None:
    return (
        db.query(User)
        .filter(User.org_id == org_id, User.role == "inhaber",
                User.is_active.is_(True), User.deleted_at.is_(None))
        .order_by(User.id)
        .first()
    )


def _ctx(db: Session, org: Organization, today) -> _Ctx:
    days_since = (today - org.created_at.date()).days if org.created_at else 0
    has_assessment = (
        db.query(ReadinessAssessment).filter(ReadinessAssessment.org_id == org.id).first() is not None
    )
    trial_days_left = None
    if org.trial_ends_at:
        trial_days_left = (org.trial_ends_at.date() - today).days
    return _Ctx(days_since=days_since, has_assessment=has_assessment,
                is_paid=_is_paid(org), trial_days_left=trial_days_left)


def _send_step(db: Session, org: Organization, recipient: User, step: _Step, links: dict) -> bool:
    subject, body = step.build(org, links)
    unsub = f"{links['base']}/api/email/unsubscribe?token={make_unsubscribe_token(org.id)}"
    delivered = email_service.send_lifecycle(
        to=recipient.email, subject=subject, body_html=body, unsubscribe_url=unsub
    )
    if delivered or not settings.email_enabled:
        db.add(EmailFunnelSent(org_id=org.id, step_key=step.key))
        db.commit()
        return True
    return False


def _already(db: Session, org_id: int) -> set[str]:
    rows = db.query(EmailFunnelSent.step_key).filter(EmailFunnelSent.org_id == org_id).all()
    return {r[0] for r in rows}


def send_welcome(db: Session, org: Organization, inhaber: User) -> None:
    """Begrüßung sofort beim Onboarding (best effort)."""
    if org.lifecycle_opt_out or not settings.frontend_base_url:
        return
    if "welcome" in _already(db, org.id):
        return
    step = next(s for s in STEPS if s.key == "welcome")
    try:
        _send_step(db, org, inhaber, step, _links())
    except Exception as exc:  # noqa: BLE001
        logger.error("funnel_welcome_failed", extra={"org_id": org.id, "error": str(exc)})


def run_funnel(db: Session, *, now: datetime | None = None) -> dict:
    """Wertet die Sequenz für alle Orgs aus und versendet fällige Schritte.

    Die Pro-Org-Schleife ist durch try/except abgeschirmt: eine einzelne
    fehlerhafte Org kann den Cron-Lauf nicht mehr abbrechen, alle Folge-Orgs
    werden weiter bedient. Fehlerstatistik (errors, durations) wandert in das
    Result-Dict für den Cron-Summary.
    """
    today = (now or datetime.utcnow()).date()
    links = _links()
    if not links["base"]:
        logger.warning("funnel_skipped_no_frontend_url")
        return {"sent": 0, "orgs": 0, "ok": 0, "errors": 0, "durations": []}

    orgs = (
        db.query(Organization)
        .filter(Organization.is_active.is_(True),
                Organization.deleted_at.is_(None),
                Organization.lifecycle_opt_out.is_(False))
        .all()
    )
    sent = 0
    ok = 0
    errors = 0
    durations: list[float] = []
    for org in orgs:
        t0 = time.monotonic()
        try:
            recipient = _inhaber(db, org.id)
            if recipient is None:
                ok += 1
                continue
            done = _already(db, org.id)
            ctx = _ctx(db, org, today)
            for step in STEPS:
                if step.key in done:
                    continue
                if step.due(ctx) and _send_step(db, org, recipient, step, links):
                    sent += 1
            ok += 1
        except Exception as exc:  # noqa: BLE001 - bewusst breit, Cron darf nicht sterben
            errors += 1
            _report_org_error(org.id, "funnel", exc)
            # Transaktion sauber zurückrollen, damit der nächste Org-Loop frisch arbeitet.
            try:
                db.rollback()
            except Exception:  # noqa: BLE001
                pass
        finally:
            durations.append(round(time.monotonic() - t0, 4))
    return {
        "sent": sent,
        "orgs": len(orgs),
        "ok": ok,
        "errors": errors,
        "durations": durations,
    }
