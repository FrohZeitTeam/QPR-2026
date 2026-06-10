"""Auto-Pilot-Scheduler (Issues #273/#275, A6-Aktivierung).

Wird vom Cron einmal taeglich aufgerufen (``python -m
app.services.auto_pilot.scheduler``) und arbeitet faellige
``auto_pilot_jobs`` ab. Unterstuetzte Typen: ``dguv-aushaenge`` und
``weiterbildungs-tracker``. Andere Job-Typen sind als Platzhalter im Schema
erlaubt — wir loggen sie als ``skipped_unsupported``, damit nichts still
verschwindet.

Robust gegen Einzel-Org-Fehler: ein Crash bei Org A killt nicht den Lauf
fuer Org B (Try/Except pro Job).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models.auto_pilot_job import AutoPilotJob
from app.services.auto_pilot import dguv_aushaenge, weiterbildungs_tracker

logger = logging.getLogger("app.auto_pilot.scheduler")


@dataclass
class SchedulerResult:
    """Sammlung der pro Lauf abgearbeiteten Jobs."""

    processed: list[int] = field(default_factory=list)
    skipped_inactive: list[int] = field(default_factory=list)
    skipped_unsupported: list[int] = field(default_factory=list)
    errors: list[tuple[int, str]] = field(default_factory=list)

    @property
    def total(self) -> int:
        return (
            len(self.processed)
            + len(self.skipped_inactive)
            + len(self.skipped_unsupported)
            + len(self.errors)
        )


def list_due_jobs(
    db: Session,
    *,
    today: date | None = None,
    job_typ: str | None = None,
) -> list[AutoPilotJob]:
    """Faellige + aktive Jobs (optional auf einen Job-Typ gefiltert)."""
    today = today or date.today()
    q = db.query(AutoPilotJob).filter(
        AutoPilotJob.aktiv.is_(True),
        AutoPilotJob.naechste_ausfuehrung <= today,
    )
    if job_typ is not None:
        q = q.filter(AutoPilotJob.job_typ == job_typ)
    return q.all()


def run_daily(
    db: Session,
    *,
    today: date | None = None,
    atlas_repo=None,
    job_typ: str | None = "dguv-aushaenge",
) -> SchedulerResult:
    """Einstiegspunkt des Cron-Stubs.

    Args:
        db: aktive DB-Session.
        today: optional injizierbares Datum (Tests).
        atlas_repo: optional vorinstanzierter Atlas (sonst lazy load im
            jeweiligen Job-Service).
        job_typ: standardmaessig ``dguv-aushaenge`` (rueckwaertskompatibel
            fuer bestehende Aufrufer). ``None`` laesst alle unterstuetzten
            Typen durchlaufen — der Cron-Entrypoint nutzt das.
    """
    today = today or date.today()
    result = SchedulerResult()

    jobs = list_due_jobs(db, today=today, job_typ=job_typ)
    logger.info(
        "auto_pilot_scheduler_start",
        extra={"due_jobs": len(jobs), "today": today.isoformat()},
    )

    for job in jobs:
        if not job.aktiv:
            # Eigentlich filtert das DB-Query schon — defensiv prueft erneut.
            result.skipped_inactive.append(job.id)
            continue

        try:
            if job.job_typ == "dguv-aushaenge":
                dguv_aushaenge.run_for_org(
                    db, org_id=job.org_id, atlas_repo=atlas_repo,
                )
                result.processed.append(job.id)
            elif job.job_typ == "weiterbildungs-tracker":
                # Taeglicher Ablauf-Check (30-Tage-Fenster, Idempotenz via
                # Audit-Log im Service). Der Service pflegt die Job-Felder
                # nicht selbst — wir ruecken hier um einen Tag vor.
                weiterbildungs_tracker.run_for_org(db, job.org_id)
                job.letzte_ausfuehrung = today
                job.naechste_ausfuehrung = today + timedelta(days=1)
                db.commit()
                result.processed.append(job.id)
            else:
                logger.info(
                    "auto_pilot_scheduler_unsupported",
                    extra={"job_id": job.id, "job_typ": job.job_typ},
                )
                result.skipped_unsupported.append(job.id)
        except Exception as exc:
            logger.exception(
                "auto_pilot_scheduler_job_failed",
                extra={
                    "job_id": job.id,
                    "org_id": job.org_id,
                    "job_typ": job.job_typ,
                    "error": str(exc),
                },
            )
            result.errors.append((job.id, str(exc)))
            try:
                db.rollback()
            except Exception:
                pass

    logger.info(
        "auto_pilot_scheduler_done",
        extra={
            "processed": len(result.processed),
            "errors": len(result.errors),
            "skipped_unsupported": len(result.skipped_unsupported),
        },
    )
    return result


def seed_weiterbildungs_tracker_jobs(db: Session, *, today: date | None = None) -> int:
    """Job-Seeding (A6): jede Org mit mindestens einem Weiterbildungs-Eintrag
    bekommt einen aktiven ``weiterbildungs-tracker``-Job (sofort faellig),
    falls noch keiner existiert.

    Idempotent — bestehende Jobs (auch deaktivierte) werden nie angefasst;
    wer den Tracker abgeschaltet hat, bekommt ihn nicht wieder eingeschaltet.
    Returns: Anzahl neu angelegter Jobs.
    """
    from app.models.mitarbeiter_weiterbildung import MitarbeiterWeiterbildung

    today = today or date.today()
    org_ids_mit_eintraegen = {
        row[0]
        for row in db.query(MitarbeiterWeiterbildung.org_id).distinct().all()
    }
    if not org_ids_mit_eintraegen:
        return 0
    org_ids_mit_job = {
        row[0]
        for row in (
            db.query(AutoPilotJob.org_id)
            .filter(AutoPilotJob.job_typ == "weiterbildungs-tracker")
            .distinct()
            .all()
        )
    }
    created = 0
    for org_id in sorted(org_ids_mit_eintraegen - org_ids_mit_job):
        db.add(
            AutoPilotJob(
                org_id=org_id,
                job_typ="weiterbildungs-tracker",
                naechste_ausfuehrung=today,
                aktiv=True,
            )
        )
        created += 1
    if created:
        db.commit()
        logger.info(
            "auto_pilot_tracker_jobs_seeded", extra={"created": created}
        )
    return created


def main() -> None:  # pragma: no cover - reiner Cron-Einstieg
    """Cron-Entrypoint: ``python -m app.services.auto_pilot.scheduler``.

    Laeuft taeglich (infra/prod, cron_wrap.sh): seedet fehlende
    Weiterbildungs-Tracker-Jobs und arbeitet ALLE faelligen Job-Typen ab.
    """
    from datetime import datetime

    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        seeded = seed_weiterbildungs_tracker_jobs(db)
        result = run_daily(db, job_typ=None)
        ts = datetime.utcnow().isoformat()
        print(
            f"[{ts}] auto_pilot_scheduler: seeded={seeded} "
            f"processed={len(result.processed)} errors={len(result.errors)} "
            f"unsupported={len(result.skipped_unsupported)}"
        )
    finally:
        db.close()


if __name__ == "__main__":  # pragma: no cover
    main()
