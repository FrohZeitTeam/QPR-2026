"""Tests für die User-Override-Endpunkte (Issue #259).

POST /api/cockpit/atlas/status            — Override anlegen
GET  /api/cockpit/atlas/status/{id}/history — Audit-Trail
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
    """Holt eine Pflicht-ID, die im aktiven Atlas garantiert existiert."""
    r = client.get("/api/cockpit/atlas/relevante-pflichten")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data, "Atlas liefert keine relevanten Pflichten — Setup defekt"
    return data[0]["id"]


# ─── POST /status ────────────────────────────────────────────────────────────

class TestPostStatusOverride:
    @requires_atlas
    def test_override_setzt_status_quelle_manuell_und_ueberschrieben_durch(
        self, client, db_session, onboarded_org
    ):
        _ensure_atlas_loaded(client)
        org_id, user_id = _org_user_ids(db_session, onboarded_org)
        pid = _pick_known_pflicht_id(client)

        r = client.post(
            "/api/cockpit/atlas/status",
            json={"pflicht_id": pid, "status": "erfuellt", "grund": "Doku vorhanden"},
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["id"] == pid
        assert body["status"] == "erfuellt"
        assert body["status_quelle"] == "manuell"
        # Inferenz-Begründung nach Override ausgeblendet
        assert body["inferenz_begruendung"] is None

        # DB-Check: Override-Trail gesetzt
        db_session.expire_all()
        row = status_repo.get(db_session, org_id, pid)
        assert row.status == "erfuellt"
        assert row.status_quelle == "manuell"
        assert row.ueberschrieben_durch == user_id
        assert row.ueberschrieben_am is not None

    @requires_atlas
    def test_unbekannte_pflicht_id_liefert_422(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        r = client.post(
            "/api/cockpit/atlas/status",
            json={"pflicht_id": "gibt-es-nicht-im-atlas", "status": "erfuellt"},
        )
        assert r.status_code == 422
        assert "Atlas" in r.json()["detail"]

    @requires_atlas
    def test_invalider_status_wert_liefert_422(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        pid = _pick_known_pflicht_id(client)
        r = client.post(
            "/api/cockpit/atlas/status",
            json={"pflicht_id": pid, "status": "phantasie-wert"},
        )
        assert r.status_code == 422

    def test_503_wenn_atlas_repo_none(self, client, onboarded_org):
        _force_atlas_none(client)
        r = client.post(
            "/api/cockpit/atlas/status",
            json={"pflicht_id": "irgendwas", "status": "erfuellt"},
        )
        assert r.status_code == 503

    @requires_atlas
    def test_tenant_isolation_override_landet_nur_in_eigener_org(
        self, client, db_session, onboarded_org, second_org_client,
    ):
        """Org A overrided — Org B sieht den Override NICHT (eigene Status-Zeile
        oder None, jedenfalls nicht "erfuellt/manuell" von Org A)."""
        _ensure_atlas_loaded(client)
        _ensure_atlas_loaded(second_org_client)
        pid = _pick_known_pflicht_id(client)

        ra = client.post(
            "/api/cockpit/atlas/status",
            json={"pflicht_id": pid, "status": "nicht-erforderlich",
                  "grund": "A-only"},
        )
        assert ra.status_code == 200

        # Org B liest dieselbe Pflicht
        rb = second_org_client.get("/api/cockpit/atlas/relevante-pflichten")
        assert rb.status_code == 200
        b_view = {p["id"]: p for p in rb.json()}
        # Pflicht kann existieren (Atlas ist shared), aber NICHT mit A's
        # manuellem Override-Status.
        if pid in b_view:
            assert not (
                b_view[pid]["status"] == "nicht-erforderlich"
                and b_view[pid]["status_quelle"] == "manuell"
            )


# ─── GET /status/{pflicht_id}/history ────────────────────────────────────────

class TestGetStatusHistory:
    @requires_atlas
    def test_history_enthaelt_chronologische_user_email_eintraege(
        self, client, db_session, onboarded_org,
    ):
        _ensure_atlas_loaded(client)
        pid = _pick_known_pflicht_id(client)

        # Drei aufeinanderfolgende Overrides
        for st, gr in (
            ("in-arbeit", "Doku in Arbeit"),
            ("erfuellt", "Doku abgelegt"),
            ("anlassbezogen", "Korrektur"),
        ):
            r = client.post(
                "/api/cockpit/atlas/status",
                json={"pflicht_id": pid, "status": st, "grund": gr},
            )
            assert r.status_code == 200, r.text

        hr = client.get(f"/api/cockpit/atlas/status/{pid}/history")
        assert hr.status_code == 200, hr.text
        hist = hr.json()
        assert len(hist) >= 3
        # Jüngste zuerst
        ts = [h["geaendert_am"] for h in hist]
        assert ts == sorted(ts, reverse=True)
        # Override-Zeilen — durch den Onboarding-Inferenz-Hook kann in der
        # History VOR den manuellen Overrides eine 'inferenz'-Initialzeile
        # stehen. Wir prüfen daher nur, dass die JÜNGSTEN drei Einträge
        # (die unsere Overrides oben sind) 'manuell' sind und die Email
        # tragen.
        latest_3 = hist[:3]
        assert all(h["neu_status_quelle"] == "manuell" for h in latest_3)
        assert all(h["geaendert_durch"] == onboarded_org["email"] for h in latest_3)

    @requires_atlas
    def test_history_leer_wenn_pflicht_nie_geaendert(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        # Wir suchen eine Pflicht, die der Onboarding-Inferenz-Hook NICHT
        # bewertet hat (Pflichten ohne Inferenz-Regel ODER ohne matching
        # Profil → status=None). Sonst hätte sie schon einen History-Eintrag.
        r = client.get("/api/cockpit/atlas/relevante-pflichten")
        assert r.status_code == 200
        unevaluiert = [p for p in r.json() if p.get("status") is None]
        assert unevaluiert, "Atlas/Setup defekt — keine unbewertete Pflicht"
        pid = unevaluiert[0]["id"]
        r = client.get(f"/api/cockpit/atlas/status/{pid}/history")
        assert r.status_code == 200
        assert r.json() == []

    def test_503_wenn_atlas_repo_none(self, client, onboarded_org):
        _force_atlas_none(client)
        r = client.get("/api/cockpit/atlas/status/irgendwas/history")
        assert r.status_code == 503

    @requires_atlas
    def test_tenant_isolation_history_zeigt_nur_eigene_org(
        self, client, db_session, onboarded_org, second_org_client,
    ):
        _ensure_atlas_loaded(client)
        _ensure_atlas_loaded(second_org_client)
        pid = _pick_known_pflicht_id(client)

        # Beide Orgs overriden DIESELBE Pflicht-ID
        client.post(
            "/api/cockpit/atlas/status",
            json={"pflicht_id": pid, "status": "erfuellt", "grund": "A"},
        )
        second_org_client.post(
            "/api/cockpit/atlas/status",
            json={"pflicht_id": pid, "status": "anlassbezogen", "grund": "B"},
        )

        # Org A sieht ihren manuellen Override-Eintrag (kann zusätzlich eine
        # Inferenz-Initialzeile durch den Onboarding-Hook enthalten — die
        # ist Org-eigen). Wir filtern auf manuelle Override-Zeilen.
        ra = client.get(f"/api/cockpit/atlas/status/{pid}/history")
        assert ra.status_code == 200
        a_manuell = [h for h in ra.json() if h["neu_status_quelle"] == "manuell"]
        assert len(a_manuell) == 1
        assert a_manuell[0]["grund"] == "A"
        assert a_manuell[0]["geaendert_durch"] == onboarded_org["email"]

        # Org B sieht nur ihren eigenen manuellen Eintrag
        rb = second_org_client.get(f"/api/cockpit/atlas/status/{pid}/history")
        assert rb.status_code == 200
        b_manuell = [h for h in rb.json() if h["neu_status_quelle"] == "manuell"]
        assert len(b_manuell) == 1
        assert b_manuell[0]["grund"] == "B"
        assert b_manuell[0]["geaendert_durch"] == "inhaber@zweiter.de"
