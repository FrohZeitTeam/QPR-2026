"""Auto-Pilot-Scheduler-Stub (Issue #273).

Wird vom Cron/Worker einmal taeglich aufgerufen und arbeitet faellige
``auto_pilot_jobs`` ab. Aktuell unterstuetzte Typen: ``dguv-aushaenge``.
Andere Job-Typen sind als Platzhalter im Schema erlaubt, aber der Scheduler
behandelt sie noch nicht — wir loggen sie als ``skipped_unsupported``, damit
nichts still verschwindet.

Robust gegen Einzel-Org-Fehler: ein Crash bei Org A killt nicht den Lauf
fuer Org B (Try/Except pro Job).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy.orm import Session

from app.models.auto_pilot_job import AutoPilotJob
from app.services.auto_pilot import dguv_aushaenge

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
        job_typ: standardmaessig ``dguv-aushaenge`` — heutiger MVP-Scope.
            ``None`` lässt alle bekannten Typen durchlaufen.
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
            else:
                logger.info(
                    "auto_pilot_scheduler_unsupported",
                    extra={"job_id": job.id, "job_typ": job.job_typ},
                )
                result.skipped_unsupported.append(job.id)
        except Exception as exc:  # noqa: BLE001 — eine kaputte Org darf den Rest nicht killen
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
            except Exception:  # noqa: BLE001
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
