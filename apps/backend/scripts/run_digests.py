"""Cron: Routine-/Digest-Jobs auswerten und fällige Digests versenden.

Täglich ausführen (nach expiry_reminder/email_funnel empfohlen), z. B.:
    30 6 * * *  docker exec qpr_backend_prod python -m scripts.run_digests >> /var/log/qpr_digest.log 2>&1

Der Service entscheidet intern je Job, ob heute der Versandtag ist (Wochentag /
Monatserster) — der Cron läuft schlicht täglich (Projektvkonvention: kein
In-Process-Scheduler).

Details: app/services/digest_service.py
"""

from __future__ import annotations

import sys
from datetime import datetime

from app.db.session import SessionLocal
from app.services.digest_service import run_digests


def main() -> None:
    db = SessionLocal()
    try:
        result = run_digests(db)
        print(f"[{datetime.utcnow().isoformat()}] run_digests: {result}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
    sys.exit(0)
