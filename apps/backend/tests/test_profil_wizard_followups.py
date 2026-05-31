"""Follow-up-Tests aus dem Cross-Modell-Review (Issue #251).

Wichtigste Befunde:
- PUT 403 für Pflegekraft (bisher nur GET getestet)
- Atomare Partial-Writes: ein ungültiges Feld → KEIN gültiges Feld committet
- Audit-Log-Eintrag bei jedem Profil-Update
"""
from __future__ import annotations

from datetime import datetime

import pytest

from app.core.security import hash_password
from app.models.audit_log import AuditLog
from app.models.intake import OrgFact
from app.models.organization import Organization
from app.models.user import User
from app.models.user_org_membership import UserOrgMembership


def _force_atlas_loaded(client):
    """Trick wie in test_cockpit_atlas_profil.py — wir brauchen kein echtes Atlas."""
    from app.main import app
    app.state.atlas_repo = object()


def _org_user_ids(db, onboarded_org):
    user = db.query(User).filter(User.email == onboarded_org["email"]).one()
    org = db.query(Organization).first()
    return org.id, user.id


class TestPutRollenGate:
    def test_put_403_für_pflegekraft(self, client, db_session, onboarded_org):
        """Reviewer-Befund: PUT-Rollen-Schutz war nicht explizit getestet."""
        _force_atlas_loaded(client)

        org_id, _ = _org_user_ids(db_session, onboarded_org)
        pk = User(
            email="pk-put@muster.de",
            password_hash=hash_password("verysecret123"),
            first_name="P", last_name="K",
            role="pflegekraft", org_id=org_id, is_active=True,
        )
        pk.verified_email_at = datetime.utcnow()
        db_session.add(pk)
        db_session.flush()
        db_session.add(UserOrgMembership(
            user_id=pk.id, org_id=org_id, role="pflegekraft", is_primary=True,
        ))
        db_session.commit()

        from fastapi.testclient import TestClient
        from app.main import app
        from app.db.session import get_db

        def _override():
            yield db_session

        prev_override = app.dependency_overrides.get(get_db)
        app.dependency_overrides[get_db] = _override
        try:
            with TestClient(app) as pk_client:
                login = pk_client.post(
                    "/auth/login",
                    json={"email": "pk-put@muster.de", "password": "verysecret123"},
                )
                assert login.status_code == 200, login.text
                pk_client.app.state.atlas_repo = object()

                r = pk_client.put(
                    "/api/cockpit/atlas/profil",
                    json={"org.btm_behandlung": True},
                )
                assert r.status_code == 403, r.text
        finally:
            if prev_override is None:
                app.dependency_overrides.pop(get_db, None)
            else:
                app.dependency_overrides[get_db] = prev_override


class TestAtomaritaet:
    def test_partial_write_bei_ungueltigem_feld_abgebrochen(
        self, client, db_session, onboarded_org,
    ):
        """KRITISCH (Review-Befund): wenn der Body ein ungültiges Feld enthält,
        darf KEIN gültiges Feld davor committet werden — sonst Datensilo-Drift."""
        _force_atlas_loaded(client)
        org_id, _ = _org_user_ids(db_session, onboarded_org)

        # State vor dem Call: keine atlas.org_btm_behandlung-Fact
        n_before = db_session.query(OrgFact).filter(
            OrgFact.org_id == org_id,
            OrgFact.fact_key == "atlas.org_btm_behandlung",
        ).count()
        assert n_before == 0

        # Body mit 2 gültigen Feldern + 1 ungültigem
        r = client.put(
            "/api/cockpit/atlas/profil",
            json={
                "org.btm_behandlung": True,           # gültig
                "org.dienst_kfz": False,              # gültig
                "org.unbekanntes_feld_xyz": "test",  # ungültig
            },
        )
        assert r.status_code == 422, r.text

        # DB darf KEINE der gültigen Werte enthalten — atomarer Abbruch
        db_session.expire_all()
        n_after_btm = db_session.query(OrgFact).filter(
            OrgFact.org_id == org_id,
            OrgFact.fact_key == "atlas.org_btm_behandlung",
        ).count()
        assert n_after_btm == 0, (
            "Atomarität verletzt: gültiger Wert wurde trotz Validierungs-Fehler "
            "im selben Request persistiert"
        )
        n_after_kfz = db_session.query(OrgFact).filter(
            OrgFact.org_id == org_id,
            OrgFact.fact_key == "atlas.org_dienst_kfz",
        ).count()
        assert n_after_kfz == 0, "Atomarität verletzt: zweiter gültiger Wert persistiert"

    def test_atomare_writes_alle_gueltig_werden_persistiert(
        self, client, db_session, onboarded_org,
    ):
        """Positiv-Pendant: wenn ALLE Felder gültig → alle persistiert."""
        _force_atlas_loaded(client)
        org_id, _ = _org_user_ids(db_session, onboarded_org)

        r = client.put(
            "/api/cockpit/atlas/profil",
            json={
                "org.btm_behandlung": True,
                "org.dienst_kfz": False,
            },
        )
        assert r.status_code == 200, r.text
        db_session.expire_all()
        facts = {
            f.fact_key for f in db_session.query(OrgFact).filter(
                OrgFact.org_id == org_id,
                OrgFact.fact_key.like("atlas.%"),
            )
        }
        assert "atlas.org_btm_behandlung" in facts
        assert "atlas.org_dienst_kfz" in facts


class TestAuditLog:
    def test_put_erzeugt_audit_log_eintrag(self, client, db_session, onboarded_org):
        """Reviewer-Befund: Profil-Änderungen sind audit-relevant."""
        _force_atlas_loaded(client)
        org_id, user_id = _org_user_ids(db_session, onboarded_org)

        r = client.put(
            "/api/cockpit/atlas/profil",
            json={"org.btm_behandlung": True, "org.dienst_kfz": True},
        )
        assert r.status_code == 200, r.text

        db_session.expire_all()
        logs = db_session.query(AuditLog).filter(
            AuditLog.action == "profil.update",
            AuditLog.org_id == org_id,
            AuditLog.user_id == user_id,
        ).all()
        assert len(logs) == 1
        payload = logs[0].payload_json
        assert "pfade" in payload
        assert set(payload["pfade"]) == {"org.btm_behandlung", "org.dienst_kfz"}
        assert payload["count"] == 2

    def test_validierungs_fehler_erzeugt_keinen_audit_log(
        self, client, db_session, onboarded_org,
    ):
        """Wenn das Update abgebrochen wurde (422), darf kein Audit-Log
        geschrieben werden — er würde sonst suggerieren dass was passiert ist."""
        _force_atlas_loaded(client)
        org_id, _ = _org_user_ids(db_session, onboarded_org)

        r = client.put(
            "/api/cockpit/atlas/profil",
            json={"org.unbekanntes_feld_xyz": True},
        )
        assert r.status_code == 422

        db_session.expire_all()
        logs = db_session.query(AuditLog).filter(
            AuditLog.action == "profil.update",
            AuditLog.org_id == org_id,
        ).count()
        assert logs == 0
