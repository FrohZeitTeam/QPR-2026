"""Cron: Routine-/Digest-Jobs auswerten und fällige Digests versenden.

Täglich ausführen (nach expiry_reminder/email_funnel empfohlen), z. B.:
    30 6 * * *  docker exec qpr_backend_prod python -m scripts.run_digests >> /var/log/qpr_digest.log 2>&1

Der Service entscheidet intern je Job, ob heute der Versandtag ist (Wochentag /
Monatserster) — der Cron läuft schlicht täglich (Projektvkonvention: kein
In-Process-Scheduler).

Details: app/services/digest_service.py

Robustheit: `run_digests` umschließt jede Org mit try/except; das Skript
schreibt am Ende einen Summary mit ok/errors/durations.
"""

from __future__ import annotations

import sys
from datetime import datetime

from app.db.session import SessionLocal
from app.services.digest_service import run_digests


def _summary_line(prefix: str, result: dict) -> str:
    """Kompakter Cron-Summary, robust gegen alte Result-Shapes."""
    ok = result.get("ok", 0)
    errors = result.get("errors", 0)
    sent = result.get("sent", 0)
    orgs = result.get("orgs", 0)
    logged_only = result.get("logged_only", 0)
    skipped = result.get("skipped_idempotent", 0)
    durations = result.get("durations", []) or []
    total = sum(durations)
    max_d = max(durations) if durations else 0.0
    return (
        f"{prefix} orgs={orgs} ok={ok} errors={errors} sent={sent} "
        f"logged_only={logged_only} skipped={skipped} "
        f"durations(total={total:.3f}s, max={max_d:.3f}s, n={len(durations)})"
    )


def main() -> None:
    db = SessionLocal()
    try:
        result = run_digests(db)
        ts = datetime.utcnow().isoformat()
        print(f"[{ts}] run_digests: {result}")
        print(_summary_line("[run_digests summary]", result))
    finally:
        db.close()


if __name__ == "__main__":
    main()
    sys.exit(0)
