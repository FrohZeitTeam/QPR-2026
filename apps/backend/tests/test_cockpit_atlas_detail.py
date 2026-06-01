"""Tests für GET /api/cockpit/atlas/pflicht/{pflicht_id} (Issue #258).

Volle Atlas-Sicht einer Pflicht: Quelle, Sanktion, Cross-Refs (resolved),
Nachweis, Recherche-Notiz + Org-Status.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from app.models.organization import Organization
from app.models.user import User


ATLAS_PATH = Path(__file__).resolve().parent.parent / "atlas"
requires_atlas = pytest.mark.skipif(
    not (ATLAS_PATH / "pflichten" / "_schema.json").exists(),
    reason="Atlas-Snapshot fehlt unter apps/backend/atlas/",
)


def _org_user_ids(db, onboarded_org):
    user = db.query(User).filter(User.email == onboarded_org["email"]).one()
    org = db.query(Organization).filter(Organization.id == user.org_id).one()
    return org.id, user.id


def _ensure_atlas_loaded(client):
    from app.atlas import load_atlas
    if getattr(client.app.state, "atlas_repo", None) is None:
        try:
            client.app.state.atlas_repo = load_atlas(strict=False)
        except Exception:
            client.app.state.atlas_repo = None


def _force_atlas_none(client):
    client.app.state.atlas_repo = None


def _pick_known_pflicht_id(client) -> str:
    r = client.get("/api/cockpit/atlas/relevante-pflichten")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data, "Atlas liefert keine relevanten Pflichten — Setup defekt"
    return data[0]["id"]


def _find_pflicht_with(client, predicate) -> str | None:
    """Sucht im geladenen Atlas eine Pflicht-ID, die ein Prädikat erfüllt."""
    repo = client.app.state.atlas_repo
    if repo is None:
        return None
    for p in repo.master_pflichten:
        if predicate(p):
            return p.id
    return None


# ─── GET /pflicht/{id} — Happy-Path ─────────────────────────────────────────


class TestGetPflichtDetail:
    @requires_atlas
    def test_liefert_volle_atlas_felder(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        pid = _pick_known_pflicht_id(client)

        r = client.get(f"/api/cockpit/atlas/pflicht/{pid}")
        assert r.status_code == 200, r.text
        body = r.json()

        # Identität
        assert body["id"] == pid
        assert isinstance(body["titel"], str) and body["titel"]
        assert isinstance(body["kategorie"], str) and body["kategorie"]
        assert body["tier"] in (None, "A", "B", "C")
        assert isinstance(body["tags"], list)

        # Quelle vollständig
        q = body["quelle"]
        assert q["gesetz"]
        assert q["link"].startswith(("http://", "https://"))
        assert q["abgerufen"]  # YYYY-MM-DD

        # Pflicht-Block
        pf = body["pflicht"]
        assert pf["art"]
        assert pf["beschreibung"]
        assert isinstance(pf["verantwortlich"], list) and pf["verantwortlich"]
        assert pf["frequenz"]

        # Geltungsbereich, Cross-Refs, Abhängigkeiten als Listen-/Dict-Form
        assert isinstance(body["geltungsbereich"], dict)
        assert isinstance(body["cross_refs"], list)
        assert isinstance(body["abhaengigkeiten"], dict)
        assert "setzt_voraus" in body["abhaengigkeiten"]
        assert "ersetzt" in body["abhaengigkeiten"]

        # Status-Felder (kein vorheriger Override → leer)
        assert "status" in body
        assert "status_quelle" in body
        assert "naechste_pruefung" in body
        assert "ueberschrieben_durch_email" in body
        assert "inferenz_begruendung" in body

    @requires_atlas
    def test_404_bei_unbekannter_pflicht_id(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        r = client.get("/api/cockpit/atlas/pflicht/gibt-es-nicht-im-atlas")
        assert r.status_code == 404
        assert "Atlas" in r.json()["detail"]

    def test_503_wenn_atlas_repo_none(self, client, onboarded_org):
        _force_atlas_none(client)
        r = client.get("/api/cockpit/atlas/pflicht/irgendwas")
        assert r.status_code == 503

    @requires_atlas
    def test_403_für_pflegekraft(self, client, db_session, onboarded_org):
        """PDL/Pflegekraft darf den Drawer NICHT öffnen (gleiche Auth wie der
        Rest des Atlas-Tabs)."""
        _ensure_atlas_loaded(client)
        from app.models.user_org_membership import UserOrgMembership
        from app.core.security import hash_password
        org_id, _ = _org_user_ids(db_session, onboarded_org)

        pk = User(
            email="pk-detail@muster.de",
            password_hash=hash_password("verysecret123"),
            first_name="P", last_name="K",
            role="pflegekraft",
            org_id=org_id,
            is_active=True,
        )
        pk.verified_email_at = datetime.utcnow()
        db_session.add(pk)
        db_session.flush()
        db_session.add(UserOrgMembership(
            user_id=pk.id, org_id=org_id, role="pflegekraft", is_primary=True,
        ))
        db_session.commit()

        # PK-Login mit eigenem Cookie-Jar
        from fastapi.testclient import TestClient
        from app.main import app
        from app.db.session import get_db

        def _override():
            yield db_session

        app.dependency_overrides[get_db] = _override
        with TestClient(app) as pk_client:
            login = pk_client.post(
                "/auth/login",
                json={"email": "pk-detail@muster.de", "password": "verysecret123"},
            )
            assert login.status_code == 200, login.text
            # Atlas im PK-Client präsent halten, damit 403 (nicht 503) greift
            pk_client.app.state.atlas_repo = client.app.state.atlas_repo

            pid = _pick_known_pflicht_id(client)
            r = pk_client.get(f"/api/cockpit/atlas/pflicht/{pid}")
            assert r.status_code == 403, r.text


# ─── Cross-Ref / Abhängigkeiten-Resolve ──────────────────────────────────────


class TestCrossRefResolve:
    @requires_atlas
    def test_cross_refs_werden_mit_titel_resolved(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        # Pflicht suchen, die nicht-leere cross_refs hat
        pid = _find_pflicht_with(
            client, lambda p: bool(getattr(p, "cross_refs", None))
        )
        if pid is None:
            pytest.skip("Atlas hat aktuell keine Pflicht mit cross_refs")

        r = client.get(f"/api/cockpit/atlas/pflicht/{pid}")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["cross_refs"], "cross_refs leer trotz Filter"
        for cr in body["cross_refs"]:
            assert "id" in cr and "titel" in cr
            assert isinstance(cr["titel"], str) and cr["titel"]
            # Resolved-Vertrag: NICHT nur die ID gespiegelt
            assert cr["titel"] != cr["id"] or cr["titel"] == "[unbekannt]"

    @requires_atlas
    def test_abhaengigkeiten_setzt_voraus_resolved(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        # Pflicht suchen, die setzt_voraus mit mindestens 1 Eintrag hat
        def _pred(p):
            extra = p.model_extra or {}
            abh = extra.get("abhaengigkeiten") or {}
            return bool(abh.get("setzt_voraus"))

        pid = _find_pflicht_with(client, _pred)
        if pid is None:
            pytest.skip("Atlas hat aktuell keine Pflicht mit abhaengigkeiten.setzt_voraus")

        r = client.get(f"/api/cockpit/atlas/pflicht/{pid}")
        assert r.status_code == 200, r.text
        body = r.json()
        sv = body["abhaengigkeiten"]["setzt_voraus"]
        assert sv, "setzt_voraus leer trotz Filter"
        for cr in sv:
            assert "id" in cr and "titel" in cr
            assert isinstance(cr["titel"], str) and cr["titel"]

    @requires_atlas
    def test_defekter_cross_ref_liefert_unbekannt(
        self, client, onboarded_org, monkeypatch,
    ):
        """Wenn ein YAML auf eine nicht-existierende Pflicht zeigt, antwortet
        der Endpoint mit titel='[unbekannt]' statt 500 (graceful degradation).
        """
        _ensure_atlas_loaded(client)
        repo = client.app.state.atlas_repo
        # Pflicht mit cross_refs + 1 defekten Eintrag patchen.
        target = None
        for p in repo.master_pflichten:
            if getattr(p, "cross_refs", None) is None:
                target = p
                break
        if target is None:
            pytest.skip("Kein Test-Pflicht-Subject ohne cross_refs verfügbar")

        original = target.cross_refs
        target.cross_refs = ["definitiv-nicht-im-atlas-id-xyz"]
        try:
            r = client.get(f"/api/cockpit/atlas/pflicht/{target.id}")
            assert r.status_code == 200, r.text
            body = r.json()
            assert len(body["cross_refs"]) == 1
            assert body["cross_refs"][0]["id"] == "definitiv-nicht-im-atlas-id-xyz"
            assert body["cross_refs"][0]["titel"] == "[unbekannt]"
        finally:
            target.cross_refs = original


# ─── Status-Anreicherung ─────────────────────────────────────────────────────


class TestStatusAnreicherung:
    @requires_atlas
    def test_status_kommt_mit_wenn_override_existiert(
        self, client, db_session, onboarded_org,
    ):
        _ensure_atlas_loaded(client)
        pid = _pick_known_pflicht_id(client)

        # Override anlegen
        ro = client.post(
            "/api/cockpit/atlas/status",
            json={"pflicht_id": pid, "status": "erfuellt", "grund": "test"},
        )
        assert ro.status_code == 200, ro.text

        # Detail lesen — Status muss mitkommen
        r = client.get(f"/api/cockpit/atlas/pflicht/{pid}")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["status"] == "erfuellt"
        assert body["status_quelle"] == "manuell"
        # Override-Marker
        assert body["ueberschrieben_durch_email"] == onboarded_org["email"]
        # Inferenz-Begründung NICHT mitgeben, wenn Quelle = manuell
        assert body["inferenz_begruendung"] is None

    @requires_atlas
    def test_status_felder_none_wenn_nie_evaluiert(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        # Wir suchen eine Pflicht, die der Onboarding-Inferenz-Hook NICHT
        # bewertet hat (z. B. ohne Inferenz-Regel) — sonst hätte sie schon
        # status/status_quelle gesetzt. Vor dem Hook genügte _pick_known_pflicht_id.
        r_list = client.get("/api/cockpit/atlas/relevante-pflichten")
        assert r_list.status_code == 200
        unevaluiert = [p for p in r_list.json() if p.get("status") is None]
        assert unevaluiert, "Setup defekt — keine unbewertete Pflicht"
        pid = unevaluiert[0]["id"]
        r = client.get(f"/api/cockpit/atlas/pflicht/{pid}")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["status"] is None
        assert body["status_quelle"] is None
        assert body["ueberschrieben_durch_email"] is None
        assert body["inferenz_begruendung"] is None

    @requires_atlas
    def test_tenant_isolation_status_nicht_geleakt(
        self, client, onboarded_org, second_org_client,
    ):
        """Org A overrided Pflicht X. Org B sieht im /pflicht/X-Detail
        weder den Status noch die ueberschrieben_durch-Email von A."""
        _ensure_atlas_loaded(client)
        _ensure_atlas_loaded(second_org_client)
        pid = _pick_known_pflicht_id(client)

        ra = client.post(
            "/api/cockpit/atlas/status",
            json={"pflicht_id": pid, "status": "nicht-erforderlich",
                  "grund": "A-only"},
        )
        assert ra.status_code == 200

        rb = second_org_client.get(f"/api/cockpit/atlas/pflicht/{pid}")
        assert rb.status_code == 200
        body = rb.json()
        # Pflicht selbst ist shared — aber NIE mit A's manueller Override-Email
        assert body["ueberschrieben_durch_email"] != onboarded_org["email"]
        # Org B hat keinen eigenen Override → Status muss None sein
        assert body["status"] is None
        assert body["status_quelle"] is None
