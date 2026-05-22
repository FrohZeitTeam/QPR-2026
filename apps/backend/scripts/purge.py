"""Aufbewahrungsbereinigung (Purge-Cron).

Ausführung:
    python -m scripts.purge

Empfohlene Cron-Einrichtung (täglich um 02:00 Uhr):
    0 2 * * * /path/to/venv/bin/python -m scripts.purge >> /var/log/qpr_purge.log 2>&1

KEIN Live-Scheduler nötig — dieses Skript wird einmalig aufgerufen und beendet sich.

Rechtsgrundlage: Art. 5 Abs. 1 lit. e DSGVO (Speicherbegrenzung).
Details zur Löschlogik: app/services/purge_service.py
"""

from __future__ import annotations

import sys
from datetime import datetime

from app.db.session import SessionLocal
from app.services.purge_service import purge


def main() -> None:
    db = SessionLocal()
    try:
        started = datetime.utcnow()
        result = purge(db)
        elapsed_ms = int((datetime.utcnow() - started).total_seconds() * 1000)
        print(
            f"[QPR purge] {started.strftime('%Y-%m-%dT%H:%M:%SZ')} "
            f"refresh_tokens={result['refresh_tokens']} "
            f"documents={result['documents']} "
            f"elapsed_ms={elapsed_ms}"
        )
    except Exception as exc:  # noqa: BLE001
        print(f"[QPR purge] FEHLER: {exc}", file=sys.stderr)
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
