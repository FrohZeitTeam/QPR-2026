"""Cron: Lifecycle-/Onboarding-E-Mail-Funnel auswerten und fällige Stufen senden.

Täglich ausführen, z. B.:
    0 8 * * *  docker exec qpr_backend_prod python -m scripts.email_funnel

Details: app/services/funnel_service.py

Robustheit: Die Pro-Org-Schleife in `run_funnel` ist try/except-abgeschirmt;
das Skript schreibt am Ende einen Summary mit ok/errors/durations.
"""

from __future__ import annotations

import sys
from datetime import datetime

from app.db.session import SessionLocal
from app.services.funnel_service import run_funnel


def _summary_line(prefix: str, result: dict) -> str:
    """Kompakter Cron-Summary, robust gegen alte Result-Shapes."""
    ok = result.get("ok", 0)
    errors = result.get("errors", 0)
    sent = result.get("sent", 0)
    orgs = result.get("orgs", 0)
    durations = result.get("durations", []) or []
    total = sum(durations)
    max_d = max(durations) if durations else 0.0
    return (
        f"{prefix} orgs={orgs} ok={ok} errors={errors} sent={sent} "
        f"durations(total={total:.3f}s, max={max_d:.3f}s, n={len(durations)})"
    )


def main() -> None:
    db = SessionLocal()
    try:
        result = run_funnel(db)
        ts = datetime.utcnow().isoformat()
        print(f"[{ts}] email_funnel: {result}")
        print(_summary_line("[email_funnel summary]", result))
    finally:
        db.close()


if __name__ == "__main__":
    main()
    sys.exit(0)
