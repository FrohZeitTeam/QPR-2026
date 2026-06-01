"""Backup-Heartbeat-Service (Issue #222).

Off-Site-Backup-Monitoring auf Code-Seite. Wir tracken den Zeitpunkt des
letzten erfolgreichen Backups als Audit-Log-Eintrag (action="backup_completed")
und exponieren einen Health-Endpoint, der ueber ``check_last_backup_age``
prueft, ob das letzte Backup noch frisch genug ist.

Hintergrund: bisher gibt es nur den hc-ping aus ``infra/scripts/backup.sh``
gegen externe Healthcheck-URLs. Faellt der externe Service oder die
Healthcheck-Konfiguration aus, merken wir es nicht. Mit diesem Service
schreiben wir die Heartbeat-Information zusaetzlich in die App-DB und
koennen die Frische als Teil unserer eigenen Health-Pruefungen
ueberwachen — inklusive eines internen Cron-Stubs, der bei
``healthy=False`` einen Sentry-Capture ausloest.

System-weit (nicht tenant-spezifisch): der Backup-Job sichert die gesamte
Datenbank, ein "Last-Backup-Age" pro Org ergaebe keinen Sinn. Schreib-
Eintrag laeuft daher mit ``org_id=None``.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.repositories import audit_repository

logger = logging.getLogger("app.backup_health")

# Action-Konstante: wird vom Backup-Skript (oder einem dedizierten internen
# Endpoint) beim erfolgreichen Abschluss eines Backups als Audit-Eintrag
# protokolliert.
BACKUP_COMPLETED_ACTION = "backup_completed"

# Schwellwert: ein Backup darf maximal so alt sein, bevor wir alarmieren.
# 26h gibt der taeglichen 03:00-Crontab genug Puffer fuer Zeitzonen-Drift,
# DST-Wechsel und einen verspaeteten Lauf, ohne dass ein echtes 30-Tage-
# Silent-Fail unbemerkt bleibt.
HEALTHY_MAX_AGE_HOURS = 26

# Optionaler Sentry-Hook: nur, wenn das SDK importierbar und initialisiert
# ist. Test-Umgebungen ohne Sentry sollen weder importieren noch crashen.
try:  # pragma: no cover - reine Import-Resilienz
    import sentry_sdk  # type: ignore
except Exception:  # noqa: BLE001
    sentry_sdk = None  # type: ignore


def record_backup_completed(
    db: Session,
    *,
    snapshot_id: str | None = None,
    tier: str | None = None,
    completed_at: datetime | None = None,
    extra: dict[str, Any] | None = None,
) -> AuditLog:
    """Schreibt einen Heartbeat-Eintrag in den Audit-Log.

    ``tier`` ist die Backup-Stufe: ``"local"`` (Hetzner-Storagebox via restic)
    oder ``"offsite-b2"`` (Backblaze B2 mit Object-Lock). So sehen wir auf
    einen Blick, welche Stufen jeweils zuletzt durchgelaufen sind.

    ``completed_at`` ist optional — fuer Tests bzw. fuer den Fall, dass das
    Backup-Skript einen anderen Zeitstempel weiterreichen will (z. B. Beginn
    statt Ende). Default ist ``datetime.utcnow()``.
    """
    payload: dict[str, Any] = {
        "tier": tier or "local",
        "snapshot_id": snapshot_id,
        "completed_at": (completed_at or datetime.utcnow()).isoformat(),
    }
    if extra:
        # Defensive Kopie, damit der Aufrufer sein dict nicht ungewollt
        # geteilt sieht.
        payload.update({k: v for k, v in extra.items() if k not in payload})
    return audit_repository.append(
        db,
        user_id=None,
        org_id=None,
        action=BACKUP_COMPLETED_ACTION,
        entity_type="backup",
        entity_id=None,
        payload=payload,
    )


def _last_backup_entry(db: Session) -> AuditLog | None:
    """Liefert den juengsten ``backup_completed``-Eintrag (oder ``None``)."""
    return (
        db.query(AuditLog)
        .filter(AuditLog.action == BACKUP_COMPLETED_ACTION)
        .order_by(desc(AuditLog.created_at))
        .first()
    )


def check_last_backup_age(
    db: Session,
    *,
    now: datetime | None = None,
    max_age_hours: int = HEALTHY_MAX_AGE_HOURS,
) -> dict[str, Any]:
    """Liefert Frische-Info zum letzten Backup.

    Rueckgabe:
        ``{"last_at": <isoformat|None>, "age_hours": <float|None>,
            "healthy": <bool>, "max_age_hours": <int>, "tier": <str|None>}``

    ``healthy`` ist genau dann ``True``, wenn ein Heartbeat existiert UND
    juenger als ``max_age_hours`` ist. Fehlt der Heartbeat komplett, gilt das
    als unhealthy — ein leeres System ist nicht "ok", sondern verdaechtig.
    """
    now = now or datetime.utcnow()
    entry = _last_backup_entry(db)
    if entry is None:
        return {
            "last_at": None,
            "age_hours": None,
            "healthy": False,
            "max_age_hours": max_age_hours,
            "tier": None,
        }
    age: timedelta = now - entry.created_at
    age_hours = age.total_seconds() / 3600.0
    tier: str | None = None
    if isinstance(entry.payload_json, dict):
        raw_tier = entry.payload_json.get("tier")
        if isinstance(raw_tier, str):
            tier = raw_tier
    return {
        "last_at": entry.created_at.isoformat(),
        "age_hours": round(age_hours, 2),
        "healthy": age_hours < max_age_hours,
        "max_age_hours": max_age_hours,
        "tier": tier,
    }


def run_heartbeat_check(
    db: Session,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Cron-Einstieg: taeglich um 03:00 aufrufen.

    Liest den letzten Backup-Heartbeat und meldet Sentry, wenn das letzte
    Backup zu alt ist (oder gar nicht existiert). Loggt das Ergebnis in
    jedem Fall — auch im Erfolgsfall, damit man im Log sieht, dass der
    Heartbeat-Check ueberhaupt durchgelaufen ist.
    """
    status = check_last_backup_age(db, now=now)

    if status["healthy"]:
        logger.info(
            "backup_heartbeat_ok",
            extra={
                "last_at": status["last_at"],
                "age_hours": status["age_hours"],
                "tier": status["tier"],
            },
        )
        return status

    # Unhealthy: lautstark loggen + Sentry-Capture-Message. Wir verwenden
    # capture_message statt capture_exception, weil hier keine Exception
    # geworfen wurde — der Heartbeat fehlt schlicht.
    msg = (
        "backup_heartbeat_unhealthy "
        f"last_at={status['last_at']} "
        f"age_hours={status['age_hours']} "
        f"max_age_hours={status['max_age_hours']}"
    )
    logger.error(msg, extra=status)

    if sentry_sdk is not None:
        try:  # pragma: no cover - reine Telemetrie
            sentry_sdk.capture_message(msg, level="error")
        except Exception:  # noqa: BLE001
            pass

    return status
