"""Auto-Pilot-Job ``weiterbildungs-tracker`` (Issue #275).

Sammelt für eine Org alle Pflicht-Weiterbildungen, die in den nächsten 30
Tagen ablaufen (oder bereits abgelaufen sind), und schickt eine Sammelmail an
die QMB + Inhaber:innen. Wird vom täglichen Scheduler aufgerufen, sobald der
zugehörige ``AutoPilotJob`` fällig ist.

Idempotenz
----------
Der Audit-Log ``weiterbildung.alert_sent`` mit ``payload.entry_ids`` dient
als Erinnerung, welche Einträge bereits gemeldet wurden — falls der
Scheduler im selben Lauf zweimal triggert (z.B. Retry), wird die Mail nicht
doppelt versendet.

Tenant-Isolation
----------------
``org_id`` wird vom Caller (Scheduler) übergeben — der Service trusted hier,
da der Scheduler die Jobs aus ``auto_pilot_jobs`` lädt, wo ``org_id`` selbst
schon Tenant-gebunden ist.
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.audit_log import AuditLog
from app.models.mitarbeiter_weiterbildung import MitarbeiterWeiterbildung
from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.models.user import User
from app.services import audit_service, email_service

logger = logging.getLogger("app.auto_pilot.weiterbildungs_tracker")

# Vorlauf für die Sammel-Mail: alle Einträge, deren ``gueltig_bis`` innerhalb
# der nächsten 30 Tage oder bereits in der Vergangenheit liegt.
ALERT_WINDOW_DAYS = 30


def _recipients(db: Session, org_id: int) -> list[str]:
    """Empfänger der Auto-Pilot-Mail — QMB + Inhaber:in der Org."""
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


def _collect_due_entries(
    db: Session, org_id: int, today: date,
) -> list[tuple[MitarbeiterWeiterbildung, StaffMember]]:
    """Liefert alle ablauf-fälligen Einträge der Org inkl. MA-Stamm."""
    horizon = today + timedelta(days=ALERT_WINDOW_DAYS)
    rows = (
        db.query(MitarbeiterWeiterbildung, StaffMember)
        .join(StaffMember, StaffMember.id == MitarbeiterWeiterbildung.mitarbeiter_id)
        .filter(
            MitarbeiterWeiterbildung.org_id == org_id,
            MitarbeiterWeiterbildung.gueltig_bis <= horizon,
            StaffMember.deleted_at.is_(None),
        )
        .order_by(MitarbeiterWeiterbildung.gueltig_bis.asc())
        .all()
    )
    return rows


def _already_alerted(db: Session, org_id: int, entry_ids: set[int], today: date) -> bool:
    """Idempotenz-Check: gleiche Menge an Einträgen heute schon gemeldet?"""
    rows = (
        db.query(AuditLog)
        .filter(
            AuditLog.org_id == org_id,
            AuditLog.action == "weiterbildung.alert_sent",
            AuditLog.created_at >= datetime.combine(today, datetime.min.time()),
        )
        .all()
    )
    for a in rows:
        prev = set((a.payload_json or {}).get("entry_ids") or [])
        if prev == entry_ids:
            return True
    return False


def run_for_org(db: Session, org_id: int, *, now: datetime | None = None) -> dict[str, Any]:
    """Führt den Weiterbildungs-Tracker für eine Org aus.

    Returns:
        ``{"org_id", "count", "delivered", "skipped"}`` — ``skipped`` ist True,
        wenn keine fälligen Einträge existieren oder dieselbe Auswahl heute
        bereits gemeldet wurde.
    """
    today = (now or datetime.utcnow()).date()
    due = _collect_due_entries(db, org_id, today)

    if not due:
        logger.info("weiterbildung_no_due", extra={"org_id": org_id})
        return {"org_id": org_id, "count": 0, "delivered": False, "skipped": True}

    entry_ids = {wb.id for wb, _ in due}
    if _already_alerted(db, org_id, entry_ids, today):
        logger.info(
            "weiterbildung_already_alerted",
            extra={"org_id": org_id, "count": len(entry_ids)},
        )
        return {"org_id": org_id, "count": len(entry_ids), "delivered": False, "skipped": True}

    org = db.get(Organization, org_id)
    recipients = _recipients(db, org_id)

    delivered = False
    if settings.email_enabled and recipients:
        # E-Mail-Body als HTML-Tabelle — Re-Use ``_WRAP``/``_button`` aus
        # email_service, kein eigenes Template-Layout.
        items = [
            {
                "title": (
                    f"{wb.weiterbildungs_typ.replace('-', ' ').title()} — "
                    f"{sm.full_name}"
                ),
                "doc_type": wb.weiterbildungs_typ,
                "review_date": wb.gueltig_bis.isoformat(),
                "window": max((wb.gueltig_bis - today).days, 0),
            }
            for wb, sm in due
        ]
        base = (
            settings.frontend_base_url.rstrip("/")
            if settings.frontend_base_url
            else ""
        )
        delivered = email_service.send_expiry_digest(
            to=recipients,
            org_name=(org.name if org else "Ihrer Organisation"),
            docs_url=f"{base}/mitarbeiter" if base else "",
            items=items,
        )

    # Audit nur dann schreiben, wenn die Mail rausging — oder wenn Mail
    # deaktiviert ist (Idempotenz für Tests / lokale Läufe).
    if delivered or not settings.email_enabled:
        audit_service.log(
            db, user_id=None, org_id=org_id,
            action="weiterbildung.alert_sent",
            entity_type="mitarbeiter_weiterbildung",
            entity_id=None,
            payload={
                "entry_ids": sorted(entry_ids),
                "recipients": recipients,
                "count": len(entry_ids),
            },
        )
        db.commit()

    return {
        "org_id": org_id,
        "count": len(entry_ids),
        "delivered": bool(delivered),
        "skipped": False,
    }
