"""Tests fuer Auto-Pilot DGUV-Aushaenge (Issue #273).

Wir testen:
  - Tenant-Isolation der API (Org B sieht Org-A-Jobs nicht)
  - Role-Gate (Pflegekraft bekommt 403)
  - Default-Anlage des dguv-aushaenge-Jobs beim ersten GET
  - Toggle aktivieren/deaktivieren
  - run-now generiert Documents + plant naechste Ausfuehrung +1 Jahr
  - Scheduler-Stub picks up only due+active Jobs
  - DGUV-Filter waehlt nur Pflichten mit art=aushang AND quelle.gesetz LIKE 'DGUV%'

Atlas-abhaengige Tests: Wir bauen einen Mini-Atlas-Repo mock — so testen wir
deterministisch ohne den echten Atlas-Snapshot. End-to-End mit echtem Atlas
hat ein separater Marker (skip wenn Snapshot fehlt).
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.atlas.models import (
    Geltungsbereich,
    Pflicht,
    PflichtArt,
    PflichtInhalt,
    Quelle,
)
from app.models.auto_pilot_job import AutoPilotJob
from app.models.document import Document
from app.models.organization import Organization
from app.models.user import User


ATLAS_PATH = Path(__file__).resolve().parent.parent / "atlas"
requires_atlas = pytest.mark.skipif(
    not (ATLAS_PATH / "pflichten" / "_schema.json").exists(),
    reason="Atlas-Snapshot fehlt unter apps/backend/atlas/",
)


# ─── Mini-Atlas-Fixture ──────────────────────────────────────────────────────


def _make_pflicht(
    *, id: str, art: str, gesetz: str, titel: str | None = None,
) -> Pflicht:
    return Pflicht(
        id=id,
        titel=titel or id,
        kategorie="arbeitsschutz",
        quelle=Quelle(
            gesetz=gesetz,
            paragraph="§ 1",
            link="https://example.test/" + id,
            abgerufen=date(2026, 1, 1),
        ),
        geltungsbereich=Geltungsbereich(branche=["pflege-ambulant"]),
        pflicht=PflichtInhalt(
            art=PflichtArt(art),
            beschreibung=f"Beschreibung von {id}",
            verantwortlich=["inhaber"],
            frequenz="jaehrlich",
        ),
        inferenz=[],
    )


def _mini_atlas_repo() -> object:
    """Mini-Atlas mit gemischten Pflichten — manche DGUV-Aushaenge, manche nicht."""
    pflichten = {
        # Treffer:
        "dguv-aushang-1": _make_pflicht(
            id="dguv-aushang-1", art="aushang",
            gesetz="DGUV Vorschrift 1", titel="DGUV-Aushang 1",
        ),
        "dguv-aushang-2": _make_pflicht(
            id="dguv-aushang-2", art="aushang",
            gesetz="DGUV Information 207-006",
            titel="Hautschutzplan",
        ),
        # Nicht-Treffer:
        "dguv-nachweis": _make_pflicht(
            id="dguv-nachweis", art="nachweis", gesetz="DGUV Vorschrift 3",
        ),
        "ifsg-aushang": _make_pflicht(
            id="ifsg-aushang", art="aushang", gesetz="IfSG",
        ),
    }
    repo = SimpleNamespace(
        master_pflichten=list(pflichten.values()),
        pflichten_by_id=pflichten,
    )
    return repo


# ─── Hilfen ─────────────────────────────────────────────────────────────────


def _org_for(db, email: str) -> Organization:
    u = db.query(User).filter(User.email == email).one()
    return db.query(Organization).filter(Organization.id == u.org_id).one()


def _attach_atlas(client, repo) -> None:
    client.app.state.atlas_repo = repo


# ─── Unit: Atlas-Filter ──────────────────────────────────────────────────────


class TestSelectDguvAushaenge:
    def test_picks_only_aushang_and_dguv(self) -> None:
        from app.services.auto_pilot.dguv_aushaenge import select_dguv_aushaenge

        repo = _mini_atlas_repo()
        out = select_dguv_aushaenge(repo)
        ids = sorted(p.id for p in out)
        assert ids == ["dguv-aushang-1", "dguv-aushang-2"]

    def test_no_atlas_returns_empty(self) -> None:
        from app.services.auto_pilot.dguv_aushaenge import select_dguv_aushaenge

        assert select_dguv_aushaenge(None) == []


# ─── Service: run_for_org ────────────────────────────────────────────────────


class TestRunForOrg:
    def test_generates_documents_and_advances_job(
        self, client, onboarded_org, db_session,
    ) -> None:
        from app.services.auto_pilot import dguv_aushaenge

        org = _org_for(db_session, onboarded_org["email"])
        # Vorab einen Job anlegen — sonst keine Advance-Logik triggerbar.
        job = AutoPilotJob(
            org_id=org.id,
            job_typ="dguv-aushaenge",
            naechste_ausfuehrung=date.today(),
            aktiv=True,
        )
        db_session.add(job)
        db_session.commit()

        result = dguv_aushaenge.run_for_org(
            db_session,
            org_id=org.id,
            atlas_repo=_mini_atlas_repo(),
            actor_user_id=None,
        )

        assert result.count == 2
        # Dokumente liegen in der Org
        docs = (
            db_session.query(Document)
            .filter(Document.org_id == org.id)
            .filter(Document.generator_template_id.like("auto_pilot_dguv:%"))
            .all()
        )
        assert len(docs) == 2
        for d in docs:
            assert d.title.startswith("[AUTO-PILOT]")
            assert d.content_type == "application/pdf"
            assert d.size_bytes > 0
            assert (d.generator_context or {}).get("auto_pilot_job") == "dguv-aushaenge"

        db_session.refresh(job)
        assert job.letzte_ausfuehrung == date.today()
        # +1 Jahr (oder 28.02. bei Schaltjahr)
        assert job.naechste_ausfuehrung.year == date.today().year + 1

    def test_run_is_tenant_scoped(
        self, client, onboarded_org, second_org_client, db_session,
    ) -> None:
        from app.services.auto_pilot import dguv_aushaenge

        org_a = _org_for(db_session, onboarded_org["email"])
        org_b = _org_for(db_session, "inhaber@zweiter.de")

        dguv_aushaenge.run_for_org(
            db_session,
            org_id=org_a.id,
            atlas_repo=_mini_atlas_repo(),
        )

        # Org B hat KEINE generated_documents
        b_docs = (
            db_session.query(Document)
            .filter(Document.org_id == org_b.id)
            .filter(Document.generator_template_id.like("auto_pilot_dguv:%"))
            .all()
        )
        assert b_docs == []


# ─── Scheduler ───────────────────────────────────────────────────────────────


class TestScheduler:
    def test_picks_only_due_active(
        self, client, onboarded_org, db_session,
    ) -> None:
        from app.services.auto_pilot import scheduler

        org = _org_for(db_session, onboarded_org["email"])
        today = date.today()

        # Faellig + aktiv → wird verarbeitet
        due_active = AutoPilotJob(
            org_id=org.id, job_typ="dguv-aushaenge",
            naechste_ausfuehrung=today - timedelta(days=1), aktiv=True,
        )
        # nicht faellig
        not_due = AutoPilotJob(
            org_id=org.id, job_typ="weiterbildungs-tracker",
            naechste_ausfuehrung=today + timedelta(days=30), aktiv=True,
        )
        # inaktiv (anderer Org-Eintrag fuer denselben Typ ginge nicht — UNIQUE)
        db_session.add_all([due_active, not_due])
        db_session.commit()

        due = scheduler.list_due_jobs(db_session, today=today, job_typ="dguv-aushaenge")
        assert {j.id for j in due} == {due_active.id}

        result = scheduler.run_daily(
            db_session, today=today, atlas_repo=_mini_atlas_repo(),
        )
        assert due_active.id in result.processed


# ─── API ─────────────────────────────────────────────────────────────────────


class TestAutoPilotApi:
    def test_list_creates_default_job(
        self, client, onboarded_org, db_session,
    ) -> None:
        _attach_atlas(client, _mini_atlas_repo())
        r = client.get("/api/auto-pilot/jobs")
        assert r.status_code == 200, r.text
        jobs = r.json()
        typen = {j["job_typ"] for j in jobs}
        assert "dguv-aushaenge" in typen

    def test_tenant_isolation_via_api(
        self, client, onboarded_org, second_org_client, db_session,
    ) -> None:
        _attach_atlas(client, _mini_atlas_repo())
        _attach_atlas(second_org_client, _mini_atlas_repo())

        r_a = client.get("/api/auto-pilot/jobs")
        r_b = second_org_client.get("/api/auto-pilot/jobs")
        assert r_a.status_code == 200
        assert r_b.status_code == 200
        # Jeder sieht nur seine eigenen.
        org_a = _org_for(db_session, onboarded_org["email"])
        org_b = _org_for(db_session, "inhaber@zweiter.de")
        assert all(j["org_id"] == org_a.id for j in r_a.json())
        assert all(j["org_id"] == org_b.id for j in r_b.json())

    def test_deaktivieren_then_aktivieren(
        self, client, onboarded_org, db_session,
    ) -> None:
        _attach_atlas(client, _mini_atlas_repo())
        client.get("/api/auto-pilot/jobs")  # legt Default an

        r = client.put("/api/auto-pilot/jobs/dguv-aushaenge/deaktivieren")
        assert r.status_code == 200, r.text
        assert r.json()["aktiv"] is False

        r = client.put("/api/auto-pilot/jobs/dguv-aushaenge/aktivieren")
        assert r.status_code == 200, r.text
        assert r.json()["aktiv"] is True

    def test_run_now_generates_documents(
        self, client, onboarded_org, db_session,
    ) -> None:
        _attach_atlas(client, _mini_atlas_repo())
        # ersten GET aufrufen, damit der Job-Eintrag existiert
        client.get("/api/auto-pilot/jobs")

        r = client.post("/api/auto-pilot/jobs/dguv-aushaenge/run-now")
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["job_typ"] == "dguv-aushaenge"
        assert len(data["generated_documents"]) == 2
        assert data["skipped"] == []

    def test_run_now_unsupported_returns_501(
        self, client, onboarded_org, db_session,
    ) -> None:
        _attach_atlas(client, _mini_atlas_repo())
        r = client.post("/api/auto-pilot/jobs/voice-memo/run-now")
        assert r.status_code == 501, r.text

    def test_role_gate_pflegekraft_blocked(
        self, client, onboarded_org, db_session,
    ) -> None:
        """Inhaber kann, Pflegekraft nicht.

        Wir flippen die Rolle in DB und loggen die Pflegekraft neu ein, damit das
        Cookie-Token den frischen Role-Claim mitfuehrt. Sonst wuerde der
        Token-Konsistenz-Check 401 statt 403 werfen (was zwar auch ein Block ist,
        aber nicht den hier interessanten Role-Gate-Codepfad trifft).
        """
        from app.core.security import hash_password

        user = (
            db_session.query(User)
            .filter(User.email == onboarded_org["email"])
            .one()
        )
        user.role = "pflegekraft"
        # Passwort neu setzen, damit Login-Flow deterministisch ist.
        user.password_hash = hash_password("verysecret123")
        db_session.commit()

        # Auch die Mitgliedschaft umstellen, falls vorhanden.
        from app.models.user_org_membership import UserOrgMembership

        mship = (
            db_session.query(UserOrgMembership)
            .filter(UserOrgMembership.user_id == user.id)
            .one_or_none()
        )
        if mship is not None:
            mship.role = "pflegekraft"
            db_session.commit()

        # Re-login → frische Cookies mit role=pflegekraft.
        login = client.post(
            "/auth/login",
            json={"email": user.email, "password": "verysecret123"},
        )
        assert login.status_code == 200, login.text

        r = client.get("/api/auto-pilot/jobs")
        assert r.status_code == 403, r.text


# ─── Atlas-End-to-End (echter Snapshot, optional) ────────────────────────────


class TestIdempotency:
    """Regression: Mehrfach-Aufruf darf NICHT Document-Duplikate erzeugen."""

    def test_double_run_now_dedupes(
        self, client, onboarded_org, db_session, monkeypatch,
    ) -> None:
        _attach_atlas(client, _mini_atlas_repo())
        client.get("/api/auto-pilot/jobs")  # Default-Job anlegen

        # 1. Lauf — erzeugt 2 Dokumente
        r1 = client.post("/api/auto-pilot/jobs/dguv-aushaenge/run-now")
        assert r1.status_code == 200, r1.text
        assert len(r1.json()["generated_documents"]) == 2

        # 2. Lauf am selben Tag — darf KEINE neuen Dokumente erzeugen
        r2 = client.post("/api/auto-pilot/jobs/dguv-aushaenge/run-now")
        assert r2.status_code == 200, r2.text
        assert len(r2.json()["generated_documents"]) == 0

        # In Summe NUR 2 Dokumente in der DB
        org = _org_for(db_session, onboarded_org["email"])
        docs = (
            db_session.query(Document)
            .filter(Document.org_id == org.id)
            .filter(Document.generator_template_id.like("auto_pilot_dguv:%"))
            .all()
        )
        assert len(docs) == 2


class TestRobustness:
    """Regression: 100% PDF-Render-Fail darf NICHT die Periode weiterschieben."""

    def test_all_pdf_renders_fail_does_not_advance_period(
        self, client, onboarded_org, db_session, monkeypatch,
    ) -> None:
        from app.services.auto_pilot import dguv_aushaenge

        org = _org_for(db_session, onboarded_org["email"])
        # Job mit alter naechste_ausfuehrung — wenn die Periode trotz Total-
        # Fail weitergeschoben wuerde, waere sie >= heute+360 Tage.
        original_naechste = date.today() - timedelta(days=1)
        job = AutoPilotJob(
            org_id=org.id, job_typ="dguv-aushaenge",
            naechste_ausfuehrung=original_naechste, aktiv=True,
        )
        db_session.add(job)
        db_session.commit()

        # Renderer monkeypatchen → wirft fuer JEDE Pflicht.
        def _broken_render(pflicht, org_name):  # noqa: ANN001
            raise RuntimeError(f"render-fail-{pflicht.id}")

        monkeypatch.setattr(
            dguv_aushaenge, "_render_aushang_pdf", _broken_render,
        )

        result = dguv_aushaenge.run_for_org(
            db_session, org_id=org.id,
            atlas_repo=_mini_atlas_repo(), actor_user_id=None,
        )

        assert result.count == 0
        assert len(result.skipped) == 2

        db_session.refresh(job)
        # Periode NICHT weitergeschoben — der naechste Versuch ist nicht in
        # 12 Monaten, sondern bleibt am alten Datum stehen.
        assert job.naechste_ausfuehrung == original_naechste


@requires_atlas
def test_end_to_end_with_real_atlas(client, onboarded_org, db_session) -> None:
    """Smoke-Test: echter Atlas-Snapshot, run_for_org laeuft durch.

    Mindestens 1 DGUV-Aushang ist im Snapshot (siehe Atlas-Versionierung;
    Repo enthaelt z.B. dguv-v1-aushang-uvv-zugaenglich.yaml).

    ADR 0005: Wir laden den Atlas mit reife_filter_mode='all', damit der Test
    auch laeuft, solange die DGUV-Aushang-Pflichten noch atlas_reife='entwurf'
    sind. Sobald sie auf 'review'/'freigegeben' gehoben werden, kann der
    Mode-Override entfallen — die Test-Intention ist ohnehin der Service,
    nicht der Reife-Filter.
    """
    from app.atlas import load_atlas
    from app.services.auto_pilot.dguv_aushaenge import (
        run_for_org, select_dguv_aushaenge,
    )

    repo = load_atlas(strict=False, reife_filter_mode="all")
    pflichten = select_dguv_aushaenge(repo)
    assert len(pflichten) >= 1

    org = _org_for(db_session, onboarded_org["email"])
    result = run_for_org(db_session, org_id=org.id, atlas_repo=repo)
    assert result.count == len(pflichten)
