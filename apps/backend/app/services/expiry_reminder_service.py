"""Ablauf-Reminder-Service (Phase 2).

Reine Funktion `run_expiry(db, *, now=None) -> dict` — als Cron via
`python -m scripts.expiry_reminder` (täglich empfohlen).

Umfang:
  - Auto-Ablauf: freigegebene Dokumente, deren `review_date` ODER `valid_until`
    in der Vergangenheit liegt, werden auf Status `abgelaufen` gesetzt.
  - Reminder-Sammlung: freigegebene Dokumente mit `review_date` in einem
    Erinnerungsfenster (30/14/7 Tage). Idempotenz über die Audit-Aktion
    `document.reminder_sent` (kein Doppelversand). Ein echter E-Mail-Versand
    ist noch nicht konfiguriert (kein SMTP) — die Reminder werden geloggt.

Rückgabe: {"expired": n, "reminders": m}
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.audit_log import AuditLog
from app.models.document import Document
from app.models.organization import Organization
from app.models.user import User
from app.services import audit_service, email_service

logger = logging.getLogger("app.expiry")

# Optionaler Sentry-Hook: nur melden, wenn das SDK initialisiert ist.
try:  # pragma: no cover - reine Import-Resilienz
    import sentry_sdk  # type: ignore
except Exception:  # noqa: BLE001
    sentry_sdk = None  # type: ignore


def _report_org_error(org_id: int, scope: str, exc: BaseException) -> None:
    """Pro-Org-Fehler protokollieren — einzelne kaputte Org darf den Lauf nicht killen."""
    logger.exception(
        "%s_failed", scope, extra={"org_id": org_id, "error": str(exc)}
    )
    if sentry_sdk is not None:
        try:  # pragma: no cover - reine Telemetrie
            sentry_sdk.capture_exception(exc)
        except Exception:  # noqa: BLE001
            pass


_REMINDER_WINDOWS = (30, 14, 7)


def _recipients(db: Session, org_id: int) -> list[str]:
    """Empfänger der Reminder: aktive Inhaber + QMB der Org."""
    users = (
        db.query(User)
        .filter(
            User.org_id == org_id,
            User.role.in_(("inhaber", "qmb")),
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
        .all()
    )
    return [u.email for u in users if u.email]


def _auto_expire(db: Session, today) -> int:
    docs = (
        db.query(Document)
        .filter(
            Document.status == "freigegeben",
            Document.deleted_at.is_(None),
            or_(
                Document.review_date < today,
                Document.valid_until < today,
            ),
        )
        .all()
    )
    for d in docs:
        d.status = "abgelaufen"
    if docs:
        db.commit()
    return len(docs)


def _already_reminded(db: Session, doc_id: int, window: int) -> bool:
    rows = (
        db.query(AuditLog)
        .filter(
            AuditLog.action == "document.reminder_sent",
            AuditLog.entity_id == doc_id,
        )
        .all()
    )
    return any((a.payload_json or {}).get("window") == window for a in rows)


def _collect_reminders(db: Session, today) -> tuple[int, int, int, list[float]]:
    """Sammelt + versendet Reminder pro Org.

    Returns (sent_count, ok_orgs, error_orgs, durations).
    Pro-Org try/except: eine kaputte Org darf den Lauf nicht killen.
    """
    # 1) Fällige (doc, window) sammeln, gruppiert nach Org.
    due_by_org: dict[int, list[tuple[Document, int]]] = {}
    for window in _REMINDER_WINDOWS:
        target = today + timedelta(days=window)
        docs = (
            db.query(Document)
            .filter(
                Document.status == "freigegeben",
                Document.deleted_at.is_(None),
                Document.review_date == target,
            )
            .all()
        )
        for d in docs:
            if _already_reminded(db, d.id, window):
                continue
            due_by_org.setdefault(d.org_id, []).append((d, window))

    # 2) Pro Org eine Sammel-Mail an Inhaber/QMB; bei Erfolg (oder ohne SMTP)
    #    die Reminder im Audit vermerken (Idempotenz). Versand-Fehler → nicht
    #    vermerken, damit der nächste Lauf erneut versucht.
    base = settings.frontend_base_url.rstrip("/") if settings.frontend_base_url else ""
    sent = 0
    ok = 0
    errors = 0
    durations: list[float] = []
    for org_id, items in due_by_org.items():
        t0 = time.monotonic()
        try:
            delivered = False
            if settings.email_enabled:
                org = db.get(Organization, org_id)
                recipients = _recipients(db, org_id)
                if recipients:
                    delivered = email_service.send_expiry_digest(
                        to=recipients,
                        org_name=(org.name if org else "Ihrer Organisation"),
                        docs_url=f"{base}/dokumente" if base else "",
                        items=[
                            {
                                "title": d.title,
                                "doc_type": d.doc_type,
                                "window": w,
                                "review_date": d.review_date.isoformat() if d.review_date else "",
                            }
                            for d, w in items
                        ],
                    )

            if delivered or not settings.email_enabled:
                for d, window in items:
                    audit_service.log(
                        db,
                        user_id=d.responsible_user_id,
                        org_id=d.org_id,
                        action="document.reminder_sent",
                        entity_type="document",
                        entity_id=d.id,
                        payload={"doc_id": d.id, "doc_type": d.doc_type, "qb_key": d.qb_key, "window": window},
                    )
                    sent += 1
                db.commit()
            ok += 1
        except Exception as exc:  # noqa: BLE001 - bewusst breit, Cron darf nicht sterben
            errors += 1
            _report_org_error(org_id, "expiry_reminder", exc)
            try:
                db.rollback()
            except Exception:  # noqa: BLE001
                pass
        finally:
            durations.append(round(time.monotonic() - t0, 4))
    return sent, ok, errors, durations


def run_expiry(db: Session, *, now: datetime | None = None) -> dict[str, Any]:
    today = (now or datetime.utcnow()).date()
    expired = _auto_expire(db, today)        # zuerst ablaufen lassen
    reminders, ok, errors, durations = _collect_reminders(db, today)
    return {
        "expired": expired,
        "reminders": reminders,
        "ok": ok,
        "errors": errors,
        "durations": durations,
    }
