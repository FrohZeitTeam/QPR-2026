"""Backup-Health-Endpoint (Issue #222).

System-weite Monitoring-Route — bewusst ohne Auth, analog zum bestehenden
``/health``-Endpoint. Damit kann ein externer Health-Probe (z. B. Uptime-
Robot, Nagios, oder unser eigener Cron) den Zustand abfragen, ohne dass
ein User-Session-Cookie noetig ist.

Antwort-Format ist mit ``app.services.backup_health.check_last_backup_age``
identisch:

    {"last_at": "...", "age_hours": 12.3, "healthy": true,
     "max_age_hours": 26, "tier": "local"}
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services import backup_health

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("/backup")
def backup_status(response: Response, db: Session = Depends(get_db)) -> dict:
    """Frische-Status des letzten Backups.

    Setzt bewusst ``503`` als HTTP-Status, wenn ``healthy=False`` — damit
    naive Uptime-Probes (die nur auf 2xx schauen) den Alarm sehen. Der
    Body bleibt strukturiert, sodass intelligentere Clients ``last_at`` und
    ``age_hours`` direkt auswerten koennen.
    """
    info = backup_health.check_last_backup_age(db)
    if not info["healthy"]:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return info
