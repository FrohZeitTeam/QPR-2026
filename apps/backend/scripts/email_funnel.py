"""Cron: Lifecycle-/Onboarding-E-Mail-Funnel auswerten und fällige Stufen senden.

Täglich ausführen, z. B.:
    0 8 * * *  docker exec qpr_backend_prod python -m scripts.email_funnel

Details: app/services/funnel_service.py
"""

from __future__ import annotations

import sys
from datetime import datetime

from app.db.session import SessionLocal
from app.services.funnel_service import run_funnel


def main() -> None:
    db = SessionLocal()
    try:
        result = run_funnel(db)
        print(f"[{datetime.utcnow().isoformat()}] email_funnel: {result}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
    sys.exit(0)
