"""Tests für scripts/backfill_inferenz.py — Idempotenz + Filter-Logik.

Das Script bedient zwei Anwendungsfälle:

1) "fix-the-mess" (Default, --only-empty): bestehende Orgs ohne
   org_pflicht_status auf einen sinnvollen Initial-Zustand bringen — genau
   das Szenario aus dem Bug ("127 Orgs alle leer").

2) "atlas-update" (--all): nach Schema-/Atlas-Update auch Orgs neu rechnen,
   die bereits Inferenz haben — User-Overrides bleiben dabei intakt.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from app.models.organization import Organization
from app.models.org_pflicht_status import OrgPflichtStatus
from app.models.user import User
from app.repositories import org_pflicht_status_repository as status_repo


ATLAS_PATH = Path(__file__).resolve().parent.parent / "atlas"
requires_atlas = pytest.mark.skipif(
    not (ATLAS_PATH / "pflichten" / "_schema.json").exists(),
    reason="Atlas-Snapshot fehlt unter apps/backend/atlas/",
)


def _org_user_ids(db, onboarded_org):
    user = db.query(User).filter(User.email == onboarded_org["email"]).one()
    org = db.query(Organization).filter(Organization.id == user.org_id).one()
    return org.id, user.id


def _patch_session(monkeypatch, db_session):
    """Backfill nutzt SessionLocal() — wir leiten auf die Test-Session um,
    damit der Lauf gegen die SQLite-Test-DB geht."""
    import scripts.backfill_inferenz as bf

    class _SessionWrapper:
        def __init__(self):
            self._db = db_session

        def query(self, *args, **kwargs):
            return self._db.query(*args, **kwargs)

        def execute(self, *args, **kwargs):
            return self._db.execute(*args, **kwargs)

        def commit(self):
            return self._db.commit()

        def rollback(self):
            return self._db.rollback()

        def close(self):
            # Test-Session NICHT schließen — die wird vom Pytest-Fixture verwaltet.
            pass

        def __getattr__(self, name):
            return getattr(self._db, name)

    monkeypatch.setattr(bf, "SessionLocal", lambda: _SessionWrapper())


class TestBackfillIdempotent:
    @requires_atlas
    def test_only_empty_füllt_leere_org(
        self, client, db_session, onboarded_org, monkeypatch,
    ):
        """Org ist leer → Backfill füllt sie. Zweiter Lauf macht nichts mehr
        (only_empty filtert sie aus)."""
        from app.atlas import load_atlas
        client.app.state.atlas_repo = load_atlas(strict=False)

        org_id, _ = _org_user_ids(db_session, onboarded_org)
        # Onboarding-Hook hat bereits geschrieben — explizit leeren für den
        # only-empty-Test.
        db_session.query(OrgPflichtStatus).filter(
            OrgPflichtStatus.org_id == org_id
        ).delete()
        db_session.commit()
        assert len(status_repo.get_by_org(db_session, org_id)) == 0

        _patch_session(monkeypatch, db_session)
        import scripts.backfill_inferenz as bf

        # 1. Lauf — Org ist leer, sollte verarbeitet werden
        result1 = bf.run(only_empty=True, dry_run=False)
        assert result1["orgs_total"] >= 1
        assert result1["failed"] == 0

        db_session.expire_all()
        rows_after_1 = status_repo.get_by_org(db_session, org_id)
        assert len(rows_after_1) >= 1

        # 2. Lauf — Org hat jetzt Status, only_empty filtert sie raus
        result2 = bf.run(only_empty=True, dry_run=False)
        # Org wird nicht mehr in der Liste sein (oder wenn andere Orgs noch
        # leer sind, mind. nicht diese eine)
        # Wir prüfen: keine Verschlechterung & idempotent
        db_session.expire_all()
        rows_after_2 = status_repo.get_by_org(db_session, org_id)
        assert len(rows_after_2) == len(rows_after_1)
        assert result2["failed"] == 0

    @requires_atlas
    def test_dry_run_schreibt_nichts(
        self, client, db_session, onboarded_org, monkeypatch,
    ):
        from app.atlas import load_atlas
        client.app.state.atlas_repo = load_atlas(strict=False)

        org_id, _ = _org_user_ids(db_session, onboarded_org)
        db_session.query(OrgPflichtStatus).filter(
            OrgPflichtStatus.org_id == org_id
        ).delete()
        db_session.commit()

        _patch_session(monkeypatch, db_session)
        import scripts.backfill_inferenz as bf
        result = bf.run(only_empty=True, dry_run=True)
        assert result["ok"] == 0  # dry_run schreibt nichts

        db_session.expire_all()
        rows = status_repo.get_by_org(db_session, org_id)
        assert len(rows) == 0, "dry-run hat fälschlich Status geschrieben"

    @requires_atlas
    def test_all_lauf_respektiert_user_overrides(
        self, client, db_session, onboarded_org, monkeypatch,
    ):
        """--all rechnet auch nicht-leere Orgs neu — User-Overrides
        (status_quelle='manuell', ueberschrieben_durch IS NOT NULL) bleiben
        unangetastet (ADR 0004 Grundprinzip 2)."""
        from app.atlas import load_atlas
        client.app.state.atlas_repo = load_atlas(strict=False)
        org_id, user_id = _org_user_ids(db_session, onboarded_org)

        # Trigger Inferenz (über den Hook beim PUT)
        r = client.put(
            "/api/cockpit/atlas/profil",
            json={"org.btm_behandlung": True},
        )
        assert r.status_code == 200, r.text

        db_session.expire_all()
        rows = status_repo.get_by_org(db_session, org_id)
        assert rows, "Setup: Inferenz hat nichts geschrieben"
        target = rows[0].pflicht_id

        # User-Override setzen
        status_repo.override(
            db_session,
            org_id=org_id,
            pflicht_id=target,
            status="nicht-erforderlich",
            user_id=user_id,
            grund="Test-Override",
        )
        db_session.commit()

        _patch_session(monkeypatch, db_session)
        import scripts.backfill_inferenz as bf
        result = bf.run(only_empty=False, dry_run=False)
        assert result["failed"] == 0

        db_session.expire_all()
        protected = status_repo.get(db_session, org_id, target)
        assert protected.status == "nicht-erforderlich"
        assert protected.status_quelle == "manuell"
        assert protected.ueberschrieben_durch == user_id
