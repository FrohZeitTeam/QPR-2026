"""A6-Aktivierung: Weiterbildungs-Tracker läuft über den Auto-Pilot-Scheduler.

Deckt ab: Scheduler-Dispatch (job_typ=None verarbeitet Tracker-Jobs und rückt
die Job-Felder vor), Rückwärtskompatibilität des dguv-Defaults, Job-Seeding
für Orgs mit Weiterbildungs-Einträgen (idempotent, respektiert Deaktivierung)
und der run-now-API-Pfad.
"""

from datetime import date, timedelta

from app.core.security import hash_password
from app.models.auto_pilot_job import AutoPilotJob
from app.models.mitarbeiter_weiterbildung import MitarbeiterWeiterbildung
from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.models.user import User
from app.services.auto_pilot import scheduler


def _org_mit_due_eintrag(db_session, name="Tracker Org"):
    org = Organization(name=name, pruefteil="1a")
    db_session.add(org)
    db_session.flush()
    db_session.add(User(
        email=f"inh-{org.id}@x.de", password_hash=hash_password("x"),
        first_name="A", last_name="B",
        org_id=org.id, role="inhaber", is_active=True,
    ))
    sm = StaffMember(org_id=org.id, first_name="Eva", last_name="Beispiel", functions=[])
    db_session.add(sm)
    db_session.flush()
    today = date.today()
    db_session.add(MitarbeiterWeiterbildung(
        org_id=org.id, mitarbeiter_id=sm.id,
        weiterbildungs_typ="hygiene",
        absolviert_am=today - timedelta(days=300),
        gueltig_bis=today + timedelta(days=10),
    ))
    db_session.commit()
    return org


def test_run_daily_verarbeitet_tracker_jobs_und_rueckt_vor(db_session):
    org = _org_mit_due_eintrag(db_session)
    today = date.today()
    job = AutoPilotJob(
        org_id=org.id, job_typ="weiterbildungs-tracker",
        naechste_ausfuehrung=today, aktiv=True,
    )
    db_session.add(job)
    db_session.commit()

    result = scheduler.run_daily(db_session, job_typ=None)

    assert job.id in result.processed
    assert result.errors == []
    db_session.refresh(job)
    assert job.letzte_ausfuehrung == today
    assert job.naechste_ausfuehrung == today + timedelta(days=1)


def test_run_daily_default_bleibt_dguv_only(db_session):
    """Rückwärtskompatibilität: ohne job_typ=None bleibt der Tracker unberührt."""
    org = _org_mit_due_eintrag(db_session, name="Default Org")
    job = AutoPilotJob(
        org_id=org.id, job_typ="weiterbildungs-tracker",
        naechste_ausfuehrung=date.today(), aktiv=True,
    )
    db_session.add(job)
    db_session.commit()

    result = scheduler.run_daily(db_session)  # Default: dguv-aushaenge

    assert job.id not in result.processed
    db_session.refresh(job)
    assert job.letzte_ausfuehrung is None


def test_seed_legt_jobs_nur_fuer_orgs_mit_eintraegen_an(db_session):
    org_mit = _org_mit_due_eintrag(db_session, name="Mit Eintraegen")
    org_ohne = Organization(name="Ohne Eintraege", pruefteil="1a")
    db_session.add(org_ohne)
    db_session.commit()

    created = scheduler.seed_weiterbildungs_tracker_jobs(db_session)
    assert created == 1

    jobs = db_session.query(AutoPilotJob).filter(
        AutoPilotJob.job_typ == "weiterbildungs-tracker"
    ).all()
    assert [j.org_id for j in jobs] == [org_mit.id]
    assert jobs[0].aktiv is True

    # Idempotent: zweiter Lauf legt nichts Neues an
    assert scheduler.seed_weiterbildungs_tracker_jobs(db_session) == 0


def test_seed_respektiert_deaktivierte_jobs(db_session):
    """Wer den Tracker abgeschaltet hat, bekommt ihn nicht wieder eingeschaltet."""
    org = _org_mit_due_eintrag(db_session, name="Deaktiviert Org")
    db_session.add(AutoPilotJob(
        org_id=org.id, job_typ="weiterbildungs-tracker",
        naechste_ausfuehrung=date.today(), aktiv=False,
    ))
    db_session.commit()

    assert scheduler.seed_weiterbildungs_tracker_jobs(db_session) == 0
    job = db_session.query(AutoPilotJob).filter(
        AutoPilotJob.org_id == org.id,
        AutoPilotJob.job_typ == "weiterbildungs-tracker",
    ).one()
    assert job.aktiv is False


def test_run_now_api_unterstuetzt_tracker(client, onboarded_org, db_session):
    # Fälligen Eintrag über die API anlegen (org des eingeloggten Clients)
    r = client.post("/api/staff", json={"first_name": "Run", "last_name": "Now"})
    sid = r.json()["id"]
    today = date.today()
    r = client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "hygiene",
        "absolviert_am": (today - timedelta(days=300)).isoformat(),
        "gueltig_bis": (today + timedelta(days=5)).isoformat(),
    })
    assert r.status_code == 201, r.text

    resp = client.post("/api/auto-pilot/jobs/weiterbildungs-tracker/run-now")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["job_typ"] == "weiterbildungs-tracker"
    assert body["generated_documents"] == []


def test_list_jobs_zeigt_tracker_default(client, onboarded_org):
    resp = client.get("/api/auto-pilot/jobs")
    assert resp.status_code == 200
    typen = {j["job_typ"] for j in resp.json()}
    assert "weiterbildungs-tracker" in typen
    assert "dguv-aushaenge" in typen
