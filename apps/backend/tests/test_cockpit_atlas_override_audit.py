"""Follow-up-Test aus Cross-Modell-Review (Issues #257+#253+#254+#259).

Reviewer-Befund: Override-POST erzeugt zwar History-Zeile, aber nirgends ist
verifiziert, dass alt_status/alt_status_quelle/neu_status korrekt befüllt sind.
"""
from __future__ import annotations

import pytest

from app.models.org_pflicht_status import OrgPflichtStatusHistory
from app.models.organization import Organization
from app.models.user import User
from app.repositories import org_pflicht_status_repository as status_repo


def _force_atlas_loaded(client):
    from app.main import app
    app.state.atlas_repo = object()


def _atlas_with_pflicht(client, pid: str):
    """Atlas-Mock mit einer Test-Pflicht."""
    from app.atlas.models import Geltungsbereich, Pflicht, PflichtArt, PflichtInhalt, Quelle
    from datetime import date
    from app.main import app

    p = Pflicht(
        id=pid, titel=f"Test {pid}", kategorie="arbeitsschutz",
        quelle=Quelle(gesetz="X", link="https://example.com", abgerufen=date(2026, 5, 31)),
        geltungsbereich=Geltungsbereich(branche=["pflege-ambulant"]),
        pflicht=PflichtInhalt(
            art=PflichtArt.NACHWEIS, beschreibung="Test-Beschreibung lang genug",
            verantwortlich=["inhaber"], frequenz="jaehrlich",
        ),
    )

    class FakeRepo:
        pflichten_by_id = {pid: p}

        @property
        def pflichten(self): return [p]

        @property
        def master_pflichten(self): return [p]

        def get(self, x): return p if x == pid else None

        def by_kategorie(self, k): return [p] if k == "arbeitsschutz" else []

        def get_tier(self, x): return "A" if x == pid else None

        version = "test"
        version_meta = {"date": "2026-05-31", "schema_version": "0.2.0"}
        profil_vocabulary = {}
        tier_by_pflicht_id = {pid: "A"}

    app.state.atlas_repo = FakeRepo()


def _ids(db, onboarded_org):
    user = db.query(User).filter(User.email == onboarded_org["email"]).one()
    org = db.query(Organization).first()
    return org.id, user.id


class TestOverrideHistoryAudit:
    def test_override_persistiert_alt_status_und_neu_status_korrekt(
        self, client, db_session, onboarded_org,
    ):
        """Reviewer: alt_status/alt_status_quelle/neu_status müssen explizit
        in der History-Zeile stehen — Audit-Trail-Vollständigkeit."""
        _atlas_with_pflicht(client, "audit-target")
        org_id, user_id = _ids(db_session, onboarded_org)

        # Schritt 1: Inferenz setzt erforderlich (initial-History alt=None)
        status_repo.upsert(
            db_session, org_id=org_id, pflicht_id="audit-target",
            status="erforderlich", status_quelle="inferenz",
            grund="Inferenz-Lauf",
        )
        db_session.commit()

        # Schritt 2: User overridet via API
        r = client.post(
            "/api/cockpit/atlas/status",
            json={
                "pflicht_id": "audit-target",
                "status": "nicht-erforderlich",
                "grund": "Wir machen das nicht — separate VVT",
            },
        )
        assert r.status_code == 200, r.text

        # Schritt 3: History-Zeile prüfen
        db_session.expire_all()
        hist = (
            db_session.query(OrgPflichtStatusHistory)
            .filter(
                OrgPflichtStatusHistory.org_id == org_id,
                OrgPflichtStatusHistory.pflicht_id == "audit-target",
            )
            .order_by(OrgPflichtStatusHistory.geaendert_am.desc())
            .all()
        )
        # 2 Einträge: Initial + Override
        assert len(hist) == 2
        # Neueste Zeile = Override
        override_entry = hist[0]
        assert override_entry.alt_status == "erforderlich"
        assert override_entry.alt_status_quelle == "inferenz"
        assert override_entry.neu_status == "nicht-erforderlich"
        assert override_entry.neu_status_quelle == "manuell"
        assert override_entry.geaendert_durch == user_id
        assert "VVT" in (override_entry.grund or "")

    def test_override_inferenz_wiederholung_schuetzt_override(
        self, client, db_session, onboarded_org,
    ):
        """Override muss überleben: erneuter Inferenz-Lauf schreibt NICHT zurück."""
        _atlas_with_pflicht(client, "protect-test")
        org_id, user_id = _ids(db_session, onboarded_org)

        # Initial: Inferenz erforderlich
        status_repo.upsert(
            db_session, org_id=org_id, pflicht_id="protect-test",
            status="erforderlich", status_quelle="inferenz",
        )
        db_session.commit()

        # User-Override
        r = client.post(
            "/api/cockpit/atlas/status",
            json={"pflicht_id": "protect-test", "status": "erfuellt",
                  "grund": "Hochgeladen"},
        )
        assert r.status_code == 200

        # Bulk-Inferenz versucht zurück auf erforderlich
        status_repo.bulk_upsert(
            db_session, org_id=org_id,
            items=[{"pflicht_id": "protect-test", "status": "erforderlich"}],
            status_quelle="inferenz",
        )
        db_session.commit()

        # Override muss überleben
        db_session.expire_all()
        s = status_repo.get(db_session, org_id, "protect-test")
        assert s.status == "erfuellt"
        assert s.status_quelle == "manuell"
        assert s.ueberschrieben_durch == user_id
