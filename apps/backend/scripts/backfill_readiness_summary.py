"""Backfill der ``org_readiness_summary``-Tabelle (Issue #223 part 2).

Idempotenter Per-Org-Loop, nach Deploy von Migration 0029 EINMAL auszuführen,
damit bestehende Orgs sofort den schnellen Portfolio-Pfad nutzen (statt für
jede Listenzeile in den Fallback zu fallen).

    python -m scripts.backfill_readiness_summary
    python -m scripts.backfill_readiness_summary --org-id 42         # Einzel-Org
    python -m scripts.backfill_readiness_summary --dry-run           # nur zählen

Pro Org wird ``readiness_service.recompute_org_summary`` aufgerufen. Diese
Funktion ist UPSERT-basiert, weshalb der Backfill beliebig oft wiederholbar
ist (z. B. nach Crash mitten im Lauf). Fehler einzelner Orgs brechen den
Gesamtlauf NICHT ab — sie werden auf stderr geloggt, das Skript läuft weiter.

Hintergrund: Bewusst NICHT in die alembic-Migration eingebaut — Migrationen
bleiben schema-only (reproduzierbar, schnell, ohne lange Locks), Daten-
Backfills sind Service-Aufgabe (siehe ADR / CONVENTIONS).
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime

from app.db.session import SessionLocal
from app.models.organization import Organization
from app.services import readiness_service


def _iter_org_ids(db, only_org_id: int | None) -> list[int]:
    q = db.query(Organization.id).filter(Organization.deleted_at.is_(None))
    if only_org_id is not None:
        q = q.filter(Organization.id == only_org_id)
    return [row[0] for row in q.order_by(Organization.id.asc()).all()]


def run(only_org_id: int | None = None, dry_run: bool = False) -> dict[str, int]:
    db = SessionLocal()
    started = datetime.utcnow()
    ok = 0
    failed = 0
    try:
        org_ids = _iter_org_ids(db, only_org_id)
        if dry_run:
            print(f"[backfill] dry-run: {len(org_ids)} Orgs würden verarbeitet")
            return {"orgs_total": len(org_ids), "ok": 0, "failed": 0}

        for org_id in org_ids:
            try:
                readiness_service.recompute_org_summary(db, org_id)
                ok += 1
            except Exception as exc:  # noqa: BLE001 — Per-Org isolieren
                failed += 1
                print(f"[backfill] FEHLER org_id={org_id}: {exc}", file=sys.stderr)
                # recompute hält bereits rollback; Session ist wieder nutzbar
                db.rollback()
        elapsed_ms = int((datetime.utcnow() - started).total_seconds() * 1000)
        print(
            f"[backfill] {started.strftime('%Y-%m-%dT%H:%M:%SZ')} "
            f"orgs_total={len(org_ids)} ok={ok} failed={failed} "
            f"elapsed_ms={elapsed_ms}"
        )
        return {"orgs_total": len(org_ids), "ok": ok, "failed": failed}
    finally:
        db.close()


def main() -> None:
    p = argparse.ArgumentParser(description="Backfill org_readiness_summary (#223 part 2)")
    p.add_argument(
        "--org-id", type=int, default=None,
        help="Nur diese eine Org bearbeiten (sonst alle nicht-gelöschten Orgs).",
    )
    p.add_argument(
        "--dry-run", action="store_true",
        help="Keine Schreibzugriffe, nur Anzahl betroffener Orgs ausgeben.",
    )
    args = p.parse_args()
    result = run(only_org_id=args.org_id, dry_run=args.dry_run)
    if result["failed"] > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
