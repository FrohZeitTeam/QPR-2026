"""Tests für den Inferenz-Hook in PUT /api/cockpit/atlas/profil + Onboarding.

Hintergrund: Vorher lief die N2-Inferenz NUR auf explizites POST /inferenz-run.
Folge: ``org_pflicht_status`` war für alle Orgs leer, der Chat-USP „Was gilt
für mich?" lieferte konsequent Null. Diese Tests pinnen das neue Verhalten:

* PUT /profil triggert automatisch Inferenz (sofern ``geaenderte_felder`` > 0)
* Onboarding triggert Initial-Inferenz
* Bei Atlas-503-Boot wird KEIN Fehler propagiert (best-effort)
"""
from __future__ import annotations

from pathlib import Path

import pytest

from app.models.organization import Organization
from app.models.user import User
from app.repositories import org_pflicht_status_repository as status_repo


ATLAS_PATH = Path(__file__).resolve().parent.parent / "atlas"
requires_atlas = pytest.mark.skipif(
    not (ATLAS_PATH / "pflichten" / "_schema.json").exists(),
    reason="Atlas-Snapshot fehlt unter apps/backend/atlas/",
)


def _ensure_atlas_loaded(client):
    from app.atlas import load_atlas
    if getattr(client.app.state, "atlas_repo", None) is None:
        try:
            client.app.state.atlas_repo = load_atlas(strict=False)
        except Exception:
            client.app.state.atlas_repo = None


def _org_id(db, onboarded_org):
    user = db.query(User).filter(User.email == onboarded_org["email"]).one()
    org = db.query(Organization).filter(Organization.id == user.org_id).one()
    return org.id


class TestProfilePutTriggersInferenz:
    @requires_atlas
    def test_put_profil_füllt_org_pflicht_status(
        self, client, db_session, onboarded_org,
    ):
        """Nach PUT /profil muss org_pflicht_status mind. einen Eintrag haben
        — sonst bliebe der Chat-USP leer (das eigentliche Problem)."""
        _ensure_atlas_loaded(client)
        org_id = _org_id(db_session, onboarded_org)

        # Onboarding triggert bereits Initial-Inferenz — wir wischen die DB
        # erstmal, um isoliert den PUT-Hook zu testen.
        from app.models.org_pflicht_status import OrgPflichtStatus
        db_session.query(OrgPflichtStatus).filter(
            OrgPflichtStatus.org_id == org_id
        ).delete()
        db_session.commit()

        # Vorher: leer
        assert len(status_repo.get_by_org(db_session, org_id)) == 0

        # PUT /profil mit einer Profil-Änderung
        r = client.put(
            "/api/cockpit/atlas/profil",
            json={"org.btm_behandlung": True},
        )
        assert r.status_code == 200, r.text

        # Nachher: mind. ein Status-Eintrag aus Inferenz
        db_session.expire_all()
        rows = status_repo.get_by_org(db_session, org_id)
        assert len(rows) >= 1, (
            "PUT /profil hat KEINE Inferenz-Einträge erzeugt — der Hook greift nicht"
        )
        assert any(s.status_quelle == "inferenz" for s in rows)

    @requires_atlas
    def test_put_profil_ohne_aenderung_kein_unnötiger_lauf(
        self, client, db_session, onboarded_org, monkeypatch,
    ):
        """Ein leeres PUT (keine geänderten Felder) löst KEINE Inferenz aus —
        wir vermeiden unnötige bulk_upsert-Calls bei No-Op-Requests."""
        _ensure_atlas_loaded(client)

        from app.api import cockpit_atlas as ca
        calls: list[int] = []

        def _spy(db, org_id, atlas_repo, **kw):
            calls.append(org_id)
            return None

        monkeypatch.setattr(ca, "run_inference_safe", _spy)

        # Leeres PUT — keine Felder
        r = client.put("/api/cockpit/atlas/profil", json={})
        assert r.status_code == 200, r.text
        assert calls == [], "Inferenz wurde bei leerem PUT fälschlich gerufen"

    def test_run_inference_safe_schluckt_engine_fehler(
        self, db_session, onboarded_org, monkeypatch,
    ):
        """Direktes Unit-Test des safe-Wrappers: bei Engine-Crash → None,
        kein raise. Das ist die Garantie, die der View-Hook braucht, damit
        ein Profil-PUT nie an einer Inferenz-Panne stirbt.
        """
        from app.services import inferenz_service

        def _boom(*a, **kw):
            raise RuntimeError("simulierter Inferenz-Crash")

        monkeypatch.setattr(inferenz_service, "run_inference_for_org", _boom)
        org_id = _org_id(db_session, onboarded_org)
        result = inferenz_service.run_inference_safe(
            db_session, org_id, atlas_repo=object(),
        )
        assert result is None  # Fehler geschluckt


class TestOnboardingTriggersInferenz:
    @requires_atlas
    def test_onboarding_füllt_status_initial(
        self, client, db_session, onboarded_org,
    ):
        """Nach erfolgreichem Onboarding hat die neue Org bereits Inferenz-
        Einträge (Initial-Lauf mit Default-Profil = pruefteil-Heuristik).
        """
        # onboarded_org wurde bereits in der Fixture per /api/org/onboard
        # erzeugt. Wenn der Atlas beim Test-Boot geladen war, MUSS der Hook
        # gegriffen haben.
        _ensure_atlas_loaded(client)
        if client.app.state.atlas_repo is None:
            pytest.skip("Atlas nicht geladen — Hook kann nicht greifen")

        org_id = _org_id(db_session, onboarded_org)
        db_session.expire_all()
        rows = status_repo.get_by_org(db_session, org_id)
        assert len(rows) >= 1, (
            "Onboarding hat keine Initial-Inferenz ausgeführt — "
            "org_pflicht_status bleibt leer und Chat-USP liefert Null."
        )
        assert any(s.status_quelle == "inferenz" for s in rows)
