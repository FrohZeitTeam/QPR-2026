"""Backfill der Atlas-Inferenz für bestehende Orgs.

Hintergrund: Vor der Einführung der automatischen Inferenz-Hooks (PUT /profil
+ Onboarding) liefen die N2-Regeln nur auf explizites ``POST /inferenz-run`` —
in der Praxis hat das niemand getriggert, und ``org_pflicht_status`` war für
alle 127 Bestands-Orgs leer. Ergebnis: Der Chat-USP „Was gilt für mich?"
lieferte konsequent Null.

Dieses Script holt das nach. Es ist idempotent:

* bereits beschriebene Status werden vom ``bulk_upsert`` nur überschrieben,
  wenn sie aus ``status_quelle='inferenz'`` stammen — User-Overrides
  (``ueberschrieben_durch IS NOT NULL``) bleiben unangetastet.
* mehrfache Läufe sind sicher (Schreibt nur in Status-History wenn der
  Inferenz-Vorschlag sich tatsächlich geändert hat — siehe ``upsert`` in
  ``org_pflicht_status_repository``).

Default-Modus: Nur Orgs OHNE jegliche ``org_pflicht_status``-Einträge werden
bearbeitet (--only-empty). Mit --all wird die Inferenz für alle Orgs neu
gerechnet (z. B. nach Atlas-Update).

Aufruf auf Prod:
    docker exec famora-backend python -m scripts.backfill_inferenz
    docker exec famora-backend python -m scripts.backfill_inferenz --org-id 42
    docker exec famora-backend python -m scripts.backfill_inferenz --dry-run
    docker exec famora-backend python -m scripts.backfill_inferenz --all
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.org_pflicht_status import OrgPflichtStatus
from app.models.organization import Organization
from app.services.inferenz_service import (
    load_atlas_for_cli, run_inference_for_org,
)


def _iter_org_ids(
    db, only_org_id: int | None, only_empty: bool,
) -> list[int]:
    """Liefert die Org-IDs, die der Backfill bearbeiten soll.

    only_empty=True (Default): nur Orgs OHNE org_pflicht_status-Einträge —
    diese sind das eigentliche Problem (Chat liefert Null). Orgs mit
    bestehender Inferenz werden NICHT erneut angefasst.

    only_empty=False (mit --all): alle nicht-gelöschten Orgs.
    """
    q = db.query(Organization.id).filter(Organization.deleted_at.is_(None))
    if only_org_id is not None:
        q = q.filter(Organization.id == only_org_id)
    all_ids = [row[0] for row in q.order_by(Organization.id.asc()).all()]

    if not only_empty:
        return all_ids

    # Orgs mit mindestens einem Status-Eintrag herausfiltern
    with_status = {
        row[0]
        for row in db.execute(
            select(OrgPflichtStatus.org_id).distinct()
        ).all()
    }
    return [oid for oid in all_ids if oid not in with_status]


def run(
    only_org_id: int | None = None,
    only_empty: bool = True,
    dry_run: bool = False,
) -> dict[str, int]:
    atlas_repo = load_atlas_for_cli()
    if atlas_repo is None:
        print(
            "[backfill] FEHLER: Atlas konnte nicht geladen werden — "
            "siehe ATLAS_PATH / apps/backend/atlas/-Snapshot",
            file=sys.stderr,
        )
        sys.exit(2)

    db = SessionLocal()
    started = datetime.utcnow()
    ok = 0
    failed = 0
    total_upserted = 0
    try:
        org_ids = _iter_org_ids(db, only_org_id, only_empty)
        if dry_run:
            print(
                f"[backfill] dry-run: {len(org_ids)} Orgs würden verarbeitet "
                f"(only_empty={only_empty})"
            )
            return {"orgs_total": len(org_ids), "ok": 0, "failed": 0}

        for org_id in org_ids:
            try:
                result = run_inference_for_org(
                    db,
                    org_id,
                    atlas_repo,
                    user_id=None,
                    grund="Atlas-Inferenz (Backfill)",
                )
                ok += 1
                total_upserted += result["count_upserted"]
                print(
                    f"[backfill] ok org_id={org_id} "
                    f"evaluated={result['count_evaluated']} "
                    f"upserted={result['count_upserted']} "
                    f"protected={result['count_overrides_geschuetzt']} "
                    f"klaerung={result['count_klaerung_noetig']}"
                )
            except Exception as exc:  # noqa: BLE001 — Per-Org isolieren
                failed += 1
                print(
                    f"[backfill] FEHLER org_id={org_id}: {exc}",
                    file=sys.stderr,
                )
                db.rollback()

        elapsed_ms = int((datetime.utcnow() - started).total_seconds() * 1000)
        print(
            f"[backfill] {started.strftime('%Y-%m-%dT%H:%M:%SZ')} "
            f"orgs_total={len(org_ids)} ok={ok} failed={failed} "
            f"upserted_total={total_upserted} elapsed_ms={elapsed_ms}"
        )
        return {
            "orgs_total": len(org_ids),
            "ok": ok,
            "failed": failed,
            "upserted_total": total_upserted,
        }
    finally:
        db.close()


def main() -> None:
    p = argparse.ArgumentParser(
        description="Backfill Atlas-Inferenz (org_pflicht_status) für bestehende Orgs",
    )
    p.add_argument(
        "--org-id", type=int, default=None,
        help="Nur diese eine Org bearbeiten.",
    )
    p.add_argument(
        "--all", action="store_true",
        help=(
            "Auch Orgs mit bestehender Inferenz neu rechnen "
            "(Default: nur Orgs ohne org_pflicht_status-Einträge)."
        ),
    )
    p.add_argument(
        "--dry-run", action="store_true",
        help="Keine Schreibzugriffe, nur Anzahl betroffener Orgs ausgeben.",
    )
    args = p.parse_args()
    result = run(
        only_org_id=args.org_id,
        only_empty=not args.all,
        dry_run=args.dry_run,
    )
    if result.get("failed", 0) > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
