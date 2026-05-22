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

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.document import Document
from app.services import audit_service

_REMINDER_WINDOWS = (30, 14, 7)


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


def _collect_reminders(db: Session, today) -> int:
    sent = 0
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
            # Kein Klartext-Titel ins Audit (DSGVO) — nur unkritische Metadaten.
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
        if docs:
            db.commit()
    return sent


def run_expiry(db: Session, *, now: datetime | None = None) -> dict[str, Any]:
    today = (now or datetime.utcnow()).date()
    expired = _auto_expire(db, today)        # zuerst ablaufen lassen
    reminders = _collect_reminders(db, today)
    return {"expired": expired, "reminders": reminders}
