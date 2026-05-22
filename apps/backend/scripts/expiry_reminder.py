"""Ablauf-Reminder + Auto-Ablauf (Cron).

Ausführung:
    python -m scripts.expiry_reminder

Empfohlene Cron-Einrichtung (täglich um 06:00 Uhr):
    0 6 * * * /path/to/venv/bin/python -m scripts.expiry_reminder >> /var/log/qpr_expiry.log 2>&1

Setzt abgelaufene freigegebene Dokumente auf Status 'abgelaufen' und sammelt
fällige Wiedervorlage-Reminder (idempotent über Audit-Log).
Details: app/services/expiry_reminder_service.py
"""

from __future__ import annotations

import sys
from datetime import datetime

from app.db.session import SessionLocal
from app.services.expiry_reminder_service import run_expiry


def main() -> None:
    db = SessionLocal()
    try:
        result = run_expiry(db)
        print(f"[{datetime.utcnow().isoformat()}] expiry_reminder: {result}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
    sys.exit(0)
