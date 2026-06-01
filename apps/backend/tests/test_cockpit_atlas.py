"""Tests für die Atlas-Cockpit-Endpunkte (Issues #247 + #248).

Voraussetzung: apps/backend/atlas/ ist vorhanden (echter qm-research-Snapshot).
Wenn der Atlas-Mount fehlt, werden die End-to-End-Tests übersprungen, die
503-Tests laufen aber immer (sie patchen app.state.atlas_repo explizit auf None).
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


# ─── Hilfen ──────────────────────────────────────────────────────────────────

def _org_user_ids(db, onboarded_org):
    user = db.query(User).filter(User.email == onboarded_org["email"]).one()
    org = db.query(Organization).filter(Organization.id == user.org_id).one()
    return org.id, user.id


def _ensure_atlas_loaded(client):
    """Forciert den Boot-Hook explizit (TestClient ruft startup einmal beim
    Context-Enter; wir setzen hier sicher den Repo)."""
    from app.atlas import load_atlas
    if getattr(client.app.state, "atlas_repo", None) is None:
        try:
            client.app.state.atlas_repo = load_atlas(strict=False)
        except Exception:
            client.app.state.atlas_repo = None


def _force_atlas_none(client):
    client.app.state.atlas_repo = None


# ─── GET /relevante-pflichten ────────────────────────────────────────────────

class TestGetRelevantePflichten:
    @requires_atlas
    def test_liefert_mindestens_eine_pflicht_für_onboarded_org(
        self, client, onboarded_org
    ):
        _ensure_atlas_loaded(client)
        r = client.get("/api/cockpit/atlas/relevante-pflichten")
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        # Schema-Form prüfen
        first = data[0]
        assert "id" in first and "titel" in first and "kategorie" in first
        # Hinweis: durch den Onboarding-Inferenz-Hook (Service
        # ``inferenz_service.run_inference_safe``) hat eine frisch
        # onboarded-Org JETZT bereits Status-Einträge — vor dem Hook war
        # ``status`` hier immer None. Wir prüfen daher nur noch Schema-Form,
        # nicht den konkreten Wert.
        assert "status" in first

    def test_503_wenn_atlas_repo_none(self, client, onboarded_org):
        _force_atlas_none(client)
        r = client.get("/api/cockpit/atlas/relevante-pflichten")
        assert r.status_code == 503
        assert "Atlas" in r.json()["detail"]

    @requires_atlas
    def test_liefert_verantwortlich_pro_pflicht(self, client, onboarded_org):
        """Issue #261 — jede Pflicht trägt die Liste verantwortlicher Rollen
        (für den Rollen-Filter-Chip-Bar im Cockpit).

        Mindestens eine Pflicht muss eine nicht-leere verantwortlich-Liste
        haben (sonst wäre der Filter sinnlos) und alle Werte sind strings.
        """
        _ensure_atlas_loaded(client)
        r = client.get("/api/cockpit/atlas/relevante-pflichten")
        assert r.status_code == 200, r.text
        data = r.json()
        assert all("verantwortlich" in p for p in data), \
            "verantwortlich fehlt in mindestens einer Pflicht"
        assert all(isinstance(p["verantwortlich"], list) for p in data)
        # Strings only — Frontend filtert direkt darauf
        for p in data:
            for r_ in p["verantwortlich"]:
                assert isinstance(r_, str)
        # Mindestens eine Pflicht hat Rollen — sonst nutzlos
        assert any(p["verantwortlich"] for p in data)

    @requires_atlas
    def test_zeigt_status_aus_db_nach_inferenz_run(
        self, client, db_session, onboarded_org
    ):
        _ensure_atlas_loaded(client)
        # Inferenz triggern
        post = client.post("/api/cockpit/atlas/inferenz-run")
        assert post.status_code == 200, post.text
        # Dann lesen — mindestens eine Pflicht hat jetzt einen Status
        r = client.get("/api/cockpit/atlas/relevante-pflichten")
        assert r.status_code == 200
        with_status = [p for p in r.json() if p.get("status")]
        assert len(with_status) >= 1
        # status_quelle wurde gesetzt
        assert any(p.get("status_quelle") == "inferenz" for p in with_status)


# ─── POST /inferenz-run ──────────────────────────────────────────────────────

class TestPostInferenzRun:
    @requires_atlas
    def test_leerer_body_und_schreibt_status_in_db(
        self, client, db_session, onboarded_org
    ):
        _ensure_atlas_loaded(client)
        org_id, _ = _org_user_ids(db_session, onboarded_org)

        r = client.post("/api/cockpit/atlas/inferenz-run")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["count_evaluated"] >= 1
        assert body["count_upserted"] >= 1
        assert body["count_overrides_geschuetzt"] == 0  # noch keine Overrides

        # DB-Verifikation
        db_session.expire_all()
        rows = status_repo.get_by_org(db_session, org_id)
        assert len(rows) >= 1
        assert all(s.status_quelle == "inferenz" for s in rows)

    @requires_atlas
    def test_bestehender_user_override_bleibt_erhalten(
        self, client, db_session, onboarded_org
    ):
        _ensure_atlas_loaded(client)
        org_id, user_id = _org_user_ids(db_session, onboarded_org)

        # Erst initiale Inferenz, damit wir eine echte Pflicht-ID kennen
        r1 = client.post("/api/cockpit/atlas/inferenz-run")
        assert r1.status_code == 200

        db_session.expire_all()
        rows = status_repo.get_by_org(db_session, org_id)
        assert rows, "Initialer Inferenz-Lauf hat nichts geschrieben"

        # Eine Pflicht per Override fixieren
        target_id = rows[0].pflicht_id
        status_repo.override(
            db_session,
            org_id=org_id,
            pflicht_id=target_id,
            status="nicht-erforderlich",
            user_id=user_id,
            grund="Test-Override",
        )
        db_session.commit()

        # Zweiter Inferenz-Lauf — darf den Override nicht überschreiben
        r2 = client.post("/api/cockpit/atlas/inferenz-run")
        assert r2.status_code == 200
        body = r2.json()
        assert body["count_overrides_geschuetzt"] >= 1

        db_session.expire_all()
        protected = status_repo.get(db_session, org_id, target_id)
        assert protected.status == "nicht-erforderlich"
        assert protected.status_quelle == "manuell"
        assert protected.ueberschrieben_durch == user_id

    def test_503_wenn_atlas_repo_none(self, client, onboarded_org):
        _force_atlas_none(client)
        r = client.post("/api/cockpit/atlas/inferenz-run")
        assert r.status_code == 503


# ─── Tenant-Isolation ────────────────────────────────────────────────────────

class TestTenantIsolation:
    @requires_atlas
    def test_zweite_org_sieht_nur_eigene_status(
        self, client, db_session, onboarded_org, second_org_client
    ):
        """Org A triggert Inferenz, Org B macht das auch — beide sehen
        AUSSCHLIESSLICH ihre eigenen Status. Kein Cross-Tenant-Leak.
        """
        _ensure_atlas_loaded(client)
        _ensure_atlas_loaded(second_org_client)

        # Org A: Inferenz
        ra = client.post("/api/cockpit/atlas/inferenz-run")
        assert ra.status_code == 200

        # Org A overrided eine Pflicht auf "nicht-erforderlich" — soll
        # bei Org B NICHT auftauchen
        org_a_id, user_a_id = _org_user_ids(db_session, onboarded_org)
        rows_a = status_repo.get_by_org(db_session, org_a_id)
        assert rows_a, "Org A hat nach Inferenz keinen Status — Test-Setup defekt"
        target = rows_a[0].pflicht_id
        status_repo.override(
            db_session, org_id=org_a_id, pflicht_id=target,
            status="nicht-erforderlich", user_id=user_a_id, grund="A-only",
        )
        db_session.commit()

        # Org B liest — die Pflicht darf nicht den A-Override sehen
        rb = second_org_client.get("/api/cockpit/atlas/relevante-pflichten")
        assert rb.status_code == 200
        b_view = {p["id"]: p for p in rb.json()}
        if target in b_view:
            # Org B kennt die Pflicht zwar (kommt aus Atlas), aber NICHT mit
            # A's Override-Status — entweder None oder eigener Status.
            assert b_view[target]["status"] != "nicht-erforderlich" or \
                   b_view[target]["status_quelle"] != "manuell"

        # Org B macht eigene Inferenz
        rb2 = second_org_client.post("/api/cockpit/atlas/inferenz-run")
        assert rb2.status_code == 200

        # DB-Check: A's Override unverändert
        db_session.expire_all()
        a_after = status_repo.get(db_session, org_a_id, target)
        assert a_after.status == "nicht-erforderlich"
        assert a_after.ueberschrieben_durch == user_a_id

        # Und Org B hat KEINE Status mit user_a_id als ueberschrieben_durch
        org_b = db_session.query(Organization).filter(
            Organization.id != org_a_id
        ).first()
        assert org_b is not None
        b_rows = status_repo.get_by_org(db_session, org_b.id)
        # Beide Orgs haben jetzt Status — sie überlappen in pflicht_id (Atlas
        # ist gemeinsam), aber jeder Status-Eintrag ist org-spezifisch.
        b_org_ids = {s.org_id for s in b_rows}
        assert b_org_ids == {org_b.id}, \
            f"Cross-Tenant-Leak: Org-B-Query liefert Status für Orgs {b_org_ids}"


# ─── Issue #279: ?nur_md=true Filter ─────────────────────────────────────────

class TestNurMdFilter:
    """30-Tage-MD-Sprint-Onboarding-Pfad — der GET /relevante-pflichten-Endpoint
    kann auf md_qpr_aspekt-Pflichten gefiltert werden, ohne neuen Endpoint."""

    @requires_atlas
    def test_nur_md_true_ist_echte_teilmenge_von_default(
        self, client, onboarded_org
    ):
        _ensure_atlas_loaded(client)
        full = client.get("/api/cockpit/atlas/relevante-pflichten")
        md = client.get("/api/cockpit/atlas/relevante-pflichten?nur_md=true")
        assert full.status_code == 200, full.text
        assert md.status_code == 200, md.text

        full_ids = {p["id"] for p in full.json()}
        md_ids = {p["id"] for p in md.json()}

        # MD-Filter darf nichts hinzufügen — nur reduzieren.
        assert md_ids.issubset(full_ids), \
            f"nur_md liefert IDs ausserhalb der Vollliste: {md_ids - full_ids}"

        # Filter macht nur Sinn wenn er echt filtert — sonst waere die
        # Atlas-Daten-Lage kaputt (keine Pflicht hat md_qpr_aspekt).
        # Sicherheitsnetz: mindestens 1 Pflicht muss md-relevant sein.
        assert len(md_ids) >= 1, \
            "Kein md_qpr_aspekt im Atlas — entweder Daten kaputt oder " \
            "der Filter ist falsch implementiert"

    @requires_atlas
    def test_nur_md_false_default_unveraendert(
        self, client, onboarded_org
    ):
        """Default-Verhalten darf sich durch das neue Query-Param NICHT
        aendern — sonst brechen die anderen Cockpit-Tests still."""
        _ensure_atlas_loaded(client)
        ohne = client.get("/api/cockpit/atlas/relevante-pflichten")
        explizit_false = client.get(
            "/api/cockpit/atlas/relevante-pflichten?nur_md=false"
        )
        assert ohne.status_code == 200
        assert explizit_false.status_code == 200
        assert (
            {p["id"] for p in ohne.json()}
            == {p["id"] for p in explizit_false.json()}
        )

    @requires_atlas
    def test_md_filter_haelt_dem_atlas_status_stand(
        self, client, onboarded_org, monkeypatch
    ):
        """Issue #279 polish: zwei Atlas-Edge-Cases duerfen NICHT im
        nur_md=true-Pool landen.

        1) Pflicht mit md_qpr_aspekt-Dict, aber leerer betrifft-Liste
           — Pruefteil-only ohne echten MD-Pruefpunkt.
        2) Pflicht mit md_qpr_aspekt-Dict OHNE betrifft-Key
           — Hinweis-Metadaten ohne Pruefpunkt-Mapping.

        Wir patchen die FilteredPflicht-Liste, damit das Verhalten
        unabhaengig vom konkreten Atlas-Snapshot reproduzierbar ist.
        """
        _ensure_atlas_loaded(client)

        from app.atlas.filter import FilteredPflicht
        from app.atlas.models import Pflicht
        from app.api import cockpit_atlas as cockpit_atlas_module

        atlas_repo = client.app.state.atlas_repo
        assert atlas_repo is not None, "Atlas-Setup defekt"

        # Echte Master-Pflichten aus dem Atlas leihen — wir manipulieren nur
        # das md_qpr_aspekt-Extra-Feld via model_copy, damit Geltungsbereich,
        # Quelle etc. valide bleiben und der Endpoint nicht an Pydantic crasht.
        masters = atlas_repo.master_pflichten
        assert len(masters) >= 3, "Atlas hat zu wenig Pflichten fuer den Test"

        def _with_extras(base: Pflicht, extras: dict) -> Pflicht:
            """Klont eine Pflicht und setzt model_extra deterministisch."""
            copy = base.model_copy(deep=True)
            # __pydantic_extra__ ist das Backing-Dict hinter model_extra,
            # wenn model_config(extra='allow') aktiv ist.
            object.__setattr__(copy, "__pydantic_extra__", extras)
            return copy

        # Case 1: md_qpr_aspekt vorhanden, aber betrifft = [] (leere Liste).
        leere_betrifft = _with_extras(
            masters[0],
            {"md_qpr_aspekt": {"betrifft": [], "pruefteil": "TI-1"}},
        )
        # Case 2: md_qpr_aspekt vorhanden, KEIN betrifft-Key.
        kein_betrifft_key = _with_extras(
            masters[1],
            {"md_qpr_aspekt": {"pruefteil": "TI-2"}},
        )
        # Sanity-Anchor: eine Pflicht, die DEFINITIV im md-Pool landen muss.
        positiv = _with_extras(
            masters[2],
            {"md_qpr_aspekt": {"betrifft": ["P5.1"], "pruefteil": "TI-3"}},
        )

        fake_pool = [
            FilteredPflicht(leere_betrifft),
            FilteredPflicht(kein_betrifft_key),
            FilteredPflicht(positiv),
        ]

        class _StubFilter:
            def __init__(self, repo):
                self.repo = repo

            def relevante_pflichten(self, _profil):
                return fake_pool

        monkeypatch.setattr(cockpit_atlas_module, "AtlasFilter", _StubFilter)

        r = client.get("/api/cockpit/atlas/relevante-pflichten?nur_md=true")
        assert r.status_code == 200, r.text
        ids = {p["id"] for p in r.json()}

        assert leere_betrifft.id not in ids, (
            "Pflicht mit leerer md_qpr_aspekt.betrifft-Liste darf NICHT im "
            "nur_md=true-Pool sein — sie hat keinen echten MD-Pruefpunkt."
        )
        assert kein_betrifft_key.id not in ids, (
            "Pflicht mit md_qpr_aspekt OHNE betrifft-Key darf NICHT im "
            "nur_md=true-Pool sein — Hinweis-Metadaten reichen nicht."
        )
        # Positiv-Anker: zeigt dass der Filter ueberhaupt etwas durchlaesst,
        # sonst koennte der Test wahr sein, weil der Pool leer ist.
        assert positiv.id in ids, (
            "Stub-Setup defekt — Positiv-Pflicht muesste im md-Pool sein"
        )
