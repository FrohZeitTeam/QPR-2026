"""Auto-Pilot-API (Issue #273) — Jobs listen/aktivieren/deaktivieren/manuell triggern.

Tenant-Isolation strict via ``ctx.org_id`` (Cookie-Session) — niemals aus
Body/Path/Query. Wir filtern ``AutoPilotJob.org_id`` in *jeder* Query.

Rollen-Gate: nur ``inhaber`` und ``qmb`` duerfen Auto-Pilot-Jobs konfigurieren
oder manuell triggern. Reines Listen ist auch fuer Inhaber/QMB sichtbar — wer
keine dieser Rollen hat, soll diese Seite gar nicht erst aufrufen koennen.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, require_role
from app.db.session import get_db
from app.models.auto_pilot_job import JOB_TYPEN, AutoPilotJob
from app.services import audit_service
from app.services.auto_pilot import dguv_aushaenge, weiterbildungs_tracker

router = APIRouter(prefix="/api/auto-pilot", tags=["auto-pilot"])

_RW_ROLES = ("inhaber", "qmb")


# ── Schemas ─────────────────────────────────────────────────────────────────


JobTypLiteral = Literal[
    "dguv-aushaenge", "weiterbildungs-tracker", "update-push", "voice-memo",
]


class JobResponse(BaseModel):
    """Repraesentation eines Auto-Pilot-Jobs fuer die UI."""

    id: int
    org_id: int
    job_typ: str
    naechste_ausfuehrung: date
    letzte_ausfuehrung: date | None
    aktiv: bool
    created_at: datetime
    updated_at: datetime


class RunNowResponse(BaseModel):
    """Antwort von ``POST /jobs/{job_typ}/run-now``."""

    job_typ: str
    generated_documents: list[int]
    skipped: list[str]
    qmb_recipients: int
    email_sent: bool


def _to_response(job: AutoPilotJob) -> JobResponse:
    return JobResponse(
        id=job.id,
        org_id=job.org_id,
        job_typ=job.job_typ,
        naechste_ausfuehrung=job.naechste_ausfuehrung,
        letzte_ausfuehrung=job.letzte_ausfuehrung,
        aktiv=job.aktiv,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return ip, ua


def _ensure_job(db: Session, org_id: int, job_typ: str) -> AutoPilotJob:
    """Liefert (oder erzeugt) den Job-Eintrag fuer ``(org_id, job_typ)``.

    Beim ersten Aufruf legen wir einen Default-Eintrag an: aktiv=True,
    naechste_ausfuehrung=heute (sofort faellig). Das spart dem Inhaber den
    expliziten "Job anlegen"-Klick — er kann direkt deaktivieren oder
    "Jetzt ausfuehren" druecken.
    """
    if job_typ not in JOB_TYPEN:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unbekannter Job-Typ '{job_typ}'",
        )
    job = (
        db.query(AutoPilotJob)
        .filter(
            AutoPilotJob.org_id == org_id,
            AutoPilotJob.job_typ == job_typ,
        )
        .one_or_none()
    )
    if job is not None:
        return job
    job = AutoPilotJob(
        org_id=org_id,
        job_typ=job_typ,
        naechste_ausfuehrung=date.today(),
        aktiv=True,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


# ── Endpoints ───────────────────────────────────────────────────────────────


@router.get("/jobs", response_model=list[JobResponse])
def list_jobs(
    ctx: CurrentContext = Depends(require_role(*_RW_ROLES)),
    db: Session = Depends(get_db),
):
    """Listet die Auto-Pilot-Jobs der aktiven Org.

    Damit der Inhaber alle moeglichen Job-Typen sieht (auch noch nie
    konfigurierte), legen wir die DGUV-Aushaenge-Default automatisch an.
    Weitere Typen erscheinen erst, wenn sie aktiv konfiguriert wurden — sonst
    leuchtet die UI mit Platzhaltern, die nichts tun.
    """
    # Default-Sichtbarkeit: dguv-aushaenge + weiterbildungs-tracker werden
    # immer angelegt (A6: der Tracker ist produktiv und soll auftauchen).
    _ensure_job(db, ctx.org_id, "dguv-aushaenge")
    _ensure_job(db, ctx.org_id, "weiterbildungs-tracker")
    jobs = (
        db.query(AutoPilotJob)
        .filter(AutoPilotJob.org_id == ctx.org_id)
        .order_by(AutoPilotJob.job_typ.asc())
        .all()
    )
    return [_to_response(j) for j in jobs]


@router.put("/jobs/{job_typ}/aktivieren", response_model=JobResponse)
def aktivieren(
    job_typ: JobTypLiteral,
    request: Request,
    ctx: CurrentContext = Depends(require_role(*_RW_ROLES)),
    db: Session = Depends(get_db),
):
    """Setzt ``aktiv=True``. Job-Eintrag wird ggf. neu angelegt."""
    job = _ensure_job(db, ctx.org_id, job_typ)
    if not job.aktiv:
        job.aktiv = True
        db.commit()
        db.refresh(job)
    ip, ua = _client_meta(request)
    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="auto_pilot.job_aktiviert",
        entity_type="auto_pilot_job",
        entity_id=job.id,
        ip_address=ip,
        user_agent=ua,
        payload={"job_typ": job.job_typ},
    )
    return _to_response(job)


@router.put("/jobs/{job_typ}/deaktivieren", response_model=JobResponse)
def deaktivieren(
    job_typ: JobTypLiteral,
    request: Request,
    ctx: CurrentContext = Depends(require_role(*_RW_ROLES)),
    db: Session = Depends(get_db),
):
    """Setzt ``aktiv=False``. Job bleibt sichtbar, wird aber nicht ausgefuehrt."""
    job = _ensure_job(db, ctx.org_id, job_typ)
    if job.aktiv:
        job.aktiv = False
        db.commit()
        db.refresh(job)
    ip, ua = _client_meta(request)
    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="auto_pilot.job_deaktiviert",
        entity_type="auto_pilot_job",
        entity_id=job.id,
        ip_address=ip,
        user_agent=ua,
        payload={"job_typ": job.job_typ},
    )
    return _to_response(job)


@router.post("/jobs/{job_typ}/run-now", response_model=RunNowResponse)
def run_now(
    job_typ: JobTypLiteral,
    request: Request,
    ctx: CurrentContext = Depends(require_role(*_RW_ROLES)),
    db: Session = Depends(get_db),
):
    """Triggert den Job sofort fuer die aktive Org (Debug + Test).

    Aktuell unterstuetzt: ``dguv-aushaenge``. Andere Typen wirft 501 (Not
    Implemented), damit das Frontend keine falschen Erwartungen weckt.
    """
    job = _ensure_job(db, ctx.org_id, job_typ)

    if job.job_typ == "dguv-aushaenge":
        atlas_repo = getattr(request.app.state, "atlas_repo", None)
        result = dguv_aushaenge.run_for_org(
            db,
            org_id=ctx.org_id,
            atlas_repo=atlas_repo,
            actor_user_id=ctx.user.id,
        )
        generated_documents = result.generated_documents
        skipped = result.skipped
        qmb_recipients = len(result.qmb_recipients)
        email_sent = result.email_sent
        audit_payload = {
            "job_typ": job.job_typ,
            "generated_count": result.count,
            "skipped": result.skipped,
        }
    elif job.job_typ == "weiterbildungs-tracker":
        tracker_result = weiterbildungs_tracker.run_for_org(db, ctx.org_id)
        generated_documents = []
        skipped = []
        qmb_recipients = 0
        email_sent = bool(tracker_result.get("delivered"))
        audit_payload = {
            "job_typ": job.job_typ,
            "due_count": tracker_result.get("count", 0),
            "delivered": email_sent,
            "skipped": bool(tracker_result.get("skipped")),
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=(
                f"Auto-Pilot-Typ '{job.job_typ}' ist noch nicht implementiert "
                "und kann nicht manuell ausgefuehrt werden."
            ),
        )

    ip, ua = _client_meta(request)
    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="auto_pilot.run_now",
        entity_type="auto_pilot_job",
        entity_id=job.id,
        ip_address=ip,
        user_agent=ua,
        payload=audit_payload,
    )

    return RunNowResponse(
        job_typ=job.job_typ,
        generated_documents=generated_documents,
        skipped=skipped,
        qmb_recipients=qmb_recipients,
        email_sent=email_sent,
    )
