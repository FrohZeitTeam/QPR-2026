"""Ablauf-Reminder + Auto-Ablauf (Cron).

Ausführung:
    python -m scripts.expiry_reminder

Empfohlene Cron-Einrichtung (täglich um 06:00 Uhr):
    0 6 * * * /path/to/venv/bin/python -m scripts.expiry_reminder >> /var/log/qpr_expiry.log 2>&1

Setzt abgelaufene freigegebene Dokumente auf Status 'abgelaufen' und sammelt
fällige Wiedervorlage-Reminder (idempotent über Audit-Log).
Details: app/services/expiry_reminder_service.py

Robustheit: `_collect_reminders` umschließt jede Org mit try/except; das Skript
schreibt am Ende einen Summary mit ok/errors/durations.
"""

from __future__ import annotations

import sys
from datetime import datetime

from app.db.session import SessionLocal
from app.services.expiry_reminder_service import run_expiry


def _summary_line(prefix: str, result: dict) -> str:
    """Kompakter Cron-Summary, robust gegen alte Result-Shapes."""
    ok = result.get("ok", 0)
    errors = result.get("errors", 0)
    expired = result.get("expired", 0)
    reminders = result.get("reminders", 0)
    durations = result.get("durations", []) or []
    total = sum(durations)
    max_d = max(durations) if durations else 0.0
    return (
        f"{prefix} ok={ok} errors={errors} expired={expired} reminders={reminders} "
        f"durations(total={total:.3f}s, max={max_d:.3f}s, n={len(durations)})"
    )


def main() -> None:
    db = SessionLocal()
    try:
        result = run_expiry(db)
        ts = datetime.utcnow().isoformat()
        print(f"[{ts}] expiry_reminder: {result}")
        print(_summary_line("[expiry_reminder summary]", result))
    finally:
        db.close()


if __name__ == "__main__":
    main()
    sys.exit(0)
