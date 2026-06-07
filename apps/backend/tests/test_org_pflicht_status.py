"""Tests für OrgPflichtStatus + Repository + Audit-Trail (Issue #246)."""
from __future__ import annotations

import pytest

from app.models.org_pflicht_status import OrgPflichtStatus, OrgPflichtStatusHistory
from app.models.organization import Organization
from app.models.user import User
from app.repositories import org_pflicht_status_repository as repo


def _ids(db, onboarded_org):
    """Holt aus dem db_session die org_id + user_id für die onboardete Org."""
    user = db.query(User).filter(User.email == onboarded_org["email"]).one()
    org = db.query(Organization).first()
    return org.id, user.id


class TestModelBasic:
    def test_status_default_is_klaerung_noetig(self, db_session, onboarded_org):
        org_id, _ = _ids(db_session, onboarded_org)
        row = OrgPflichtStatus(org_id=org_id, pflicht_id="test-pflicht")
        db_session.add(row)
        db_session.commit()
        db_session.refresh(row)
        assert row.status == "klaerung-noetig"
        assert row.status_quelle == "default"
        assert row.dokumente_links == []

    def test_unique_org_pflicht(self, db_session, onboarded_org):
        org_id, _ = _ids(db_session, onboarded_org)
        db_session.add(OrgPflichtStatus(org_id=org_id, pflicht_id="dup-test", status="erforderlich"))
        db_session.commit()
        from sqlalchemy.exc import IntegrityError
        db_session.add(OrgPflichtStatus(org_id=org_id, pflicht_id="dup-test", status="erfuellt"))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


class TestRepository:
    def test_upsert_create_then_update(self, db_session, onboarded_org):
        org_id, _ = _ids(db_session, onboarded_org)
        row1 = repo.upsert(db_session, org_id=org_id, pflicht_id="arbschg-§5",
                           status="erforderlich", status_quelle="inferenz",
                           grund="Inferenz-Engine-Lauf")
        db_session.commit()
        assert row1.status == "erforderlich"

        row2 = repo.upsert(db_session, org_id=org_id, pflicht_id="arbschg-§5",
                           status="erfuellt", status_quelle="manuell",
                           notiz="Hochgeladen am 15.06.", grund="GBU bestätigt")
        db_session.commit()
        assert row1.id == row2.id
        assert row2.status == "erfuellt"
        assert row2.notiz == "Hochgeladen am 15.06."

    def test_upsert_creates_history_entries(self, db_session, onboarded_org):
        org_id, _ = _ids(db_session, onboarded_org)
        repo.upsert(db_session, org_id=org_id, pflicht_id="ifsg-§36",
                    status="erforderlich", status_quelle="inferenz", grund="Initial")
        db_session.commit()
        repo.upsert(db_session, org_id=org_id, pflicht_id="ifsg-§36",
                    status="erfuellt", status_quelle="manuell", grund="Bestätigt")
        db_session.commit()

        hist = repo.get_history(db_session, org_id, "ifsg-§36")
        assert len(hist) == 2
        assert hist[0].neu_status == "erfuellt"
        assert hist[0].alt_status == "erforderlich"
        assert hist[0].alt_status_quelle == "inferenz"
        assert hist[1].alt_status is None  # initial

    def test_override_setzt_ueberschrieben_durch(self, db_session, onboarded_org):
        org_id, user_id = _ids(db_session, onboarded_org)
        repo.upsert(db_session, org_id=org_id, pflicht_id="dsgvo-art30",
                    status="erforderlich", status_quelle="inferenz")
        db_session.commit()
        row = repo.override(db_session, org_id=org_id, pflicht_id="dsgvo-art30",
                            status="nicht-erforderlich", user_id=user_id,
                            grund="Separate VVT in der Cloud-Software")
        db_session.commit()
        assert row.status == "nicht-erforderlich"
        assert row.status_quelle == "manuell"
        assert row.ueberschrieben_durch == user_id
        assert row.ueberschrieben_am is not None

    def test_bulk_upsert_respektiert_user_overrides(self, db_session, onboarded_org):
        org_id, user_id = _ids(db_session, onboarded_org)
        # User-Override setzen
        repo.upsert(db_session, org_id=org_id, pflicht_id="muschg-§10",
                    status="erforderlich", status_quelle="inferenz")
        db_session.commit()
        repo.override(db_session, org_id=org_id, pflicht_id="muschg-§10",
                      status="nicht-erforderlich", user_id=user_id,
                      grund="Bei uns nur Männer")
        db_session.commit()

        # Bulk-Upsert (Inferenz-Re-Lauf) darf Override NICHT überschreiben
        repo.bulk_upsert(db_session, org_id=org_id,
                         items=[
                             {"pflicht_id": "muschg-§10", "status": "erforderlich"},
                             {"pflicht_id": "neue-pflicht", "status": "erforderlich"},
                         ],
                         grund="Inferenz-Re-Lauf")
        db_session.commit()

        muschg = repo.get(db_session, org_id, "muschg-§10")
        assert muschg.status == "nicht-erforderlich"
        assert muschg.ueberschrieben_durch == user_id

        neue = repo.get(db_session, org_id, "neue-pflicht")
        assert neue.status == "erforderlich"
        assert neue.status_quelle == "inferenz"


class TestAuditAppendOnly:
    def test_history_kann_nicht_geupdatet_werden(self, db_session, onboarded_org):
        org_id, _ = _ids(db_session, onboarded_org)
        repo.upsert(db_session, org_id=org_id, pflicht_id="test-audit",
                    status="erforderlich", status_quelle="inferenz")
        db_session.commit()
        hist = repo.get_history(db_session, org_id, "test-audit")[0]
        hist.neu_status = "TAMPERED"
        from sqlalchemy.exc import IntegrityError, OperationalError
        with pytest.raises((IntegrityError, OperationalError, Exception)):
            db_session.commit()
        db_session.rollback()

    def test_history_kann_nicht_geloescht_werden(self, db_session, onboarded_org):
        org_id, _ = _ids(db_session, onboarded_org)
        repo.upsert(db_session, org_id=org_id, pflicht_id="test-delete",
                    status="erforderlich", status_quelle="inferenz")
        db_session.commit()
        hist = repo.get_history(db_session, org_id, "test-delete")[0]
        db_session.delete(hist)
        from sqlalchemy.exc import IntegrityError, OperationalError
        with pytest.raises((IntegrityError, OperationalError, Exception)):
            db_session.commit()
        db_session.rollback()


class TestQuery:
    def test_get_by_org_filtert_korrekt(self, db_session, onboarded_org):
        org_id, _ = _ids(db_session, onboarded_org)
        repo.upsert(db_session, org_id=org_id, pflicht_id="p1", status="erforderlich")
        repo.upsert(db_session, org_id=org_id, pflicht_id="p2", status="erfuellt")
        repo.upsert(db_session, org_id=org_id, pflicht_id="p3", status="nicht-erforderlich")
        db_session.commit()

        all_status = repo.get_by_org(db_session, org_id)
        # Onboarding bootstrappt via Initial-Inferenz (org.py onboard ->
        # run_inference_safe) bereits Status-Zeilen fuer alle anwendbaren
        # Pflichten — daher KEIN assert auf eine exakte Gesamtzahl. Geprueft
        # wird der Filter-Kontrakt von get_by_org: (1) es kommen ausschliesslich
        # Zeilen DIESER Org zurueck, (2) die drei oben gesetzten Pflichten sind
        # mit korrektem Status enthalten.
        assert all(s.org_id == org_id for s in all_status)
        by_pflicht = {s.pflicht_id: s.status for s in all_status}
        assert by_pflicht.get("p1") == "erforderlich"
        assert by_pflicht.get("p2") == "erfuellt"
        assert by_pflicht.get("p3") == "nicht-erforderlich"
