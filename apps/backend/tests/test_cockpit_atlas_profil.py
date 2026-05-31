"""Tests für den Profil-First-Wizard (Issue #251).

GET /api/cockpit/atlas/profil   — Defaults + geantwortete_felder
PUT /api/cockpit/atlas/profil   — partielles Update via Pfad-Notation

Wir patchen app.state.atlas_repo in jedem Test auf einen Truthy-Sentinel,
damit die 503-Wache nicht greift (der Endpoint braucht nur DB, nicht den
Atlas-Inhalt). Echte 503-Pfad-Tests setzen explizit auf None.
"""
from __future__ import annotations

from app.models.intake import OrgFact
from app.models.organization import Organization
from app.models.user import User


# ─── Helpers ────────────────────────────────────────────────────────────────

def _force_atlas_loaded(client) -> None:
    """Setzt einen leichten Sentinel statt eines echten Atlas-Repos."""
    client.app.state.atlas_repo = object()


def _force_atlas_none(client) -> None:
    client.app.state.atlas_repo = None


def _org_user_ids(db, onboarded_org):
    user = db.query(User).filter(User.email == onboarded_org["email"]).one()
    org = db.query(Organization).filter(Organization.id == user.org_id).one()
    return org.id, user.id


# ─── GET /profil ────────────────────────────────────────────────────────────

class TestGetProfil:
    def test_liefert_defaults_für_leere_org(self, client, onboarded_org):
        _force_atlas_loaded(client)
        r = client.get("/api/cockpit/atlas/profil")
        assert r.status_code == 200, r.text
        body = r.json()
        # Defaults aus profil-vocabulary.yaml / OrgProfil
        assert body["org_dienst_kfz"] is True
        assert body["org_btm_behandlung"] is False
        assert body["org_alleinarbeit"] is True
        assert body["org_standorte_anzahl"] == 1
        # Branche aus pruefteil-Heuristik
        assert body["branche"] == ["pflege-ambulant"]
        # Noch nichts explizit beantwortet
        assert body["geantwortete_felder"] == []

    def test_503_wenn_atlas_repo_none(self, client, onboarded_org):
        _force_atlas_none(client)
        r = client.get("/api/cockpit/atlas/profil")
        assert r.status_code == 503

    def test_403_für_pflegekraft(self, client, db_session, onboarded_org):
        """Eine PDL/Pflegekraft darf das Profil NICHT lesen — Test über frischen
        Login eines per Invite angelegten Pflegekraft-Users.
        """
        _force_atlas_loaded(client)

        # 1) Inhaber lädt eine Pflegekraft ein (server generates pw, we set it)
        # Schlanker Weg: User direkt in der DB anlegen + Membership einhängen.
        from app.models.user_org_membership import UserOrgMembership
        from app.core.security import hash_password
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        pk = User(
            email="pk@muster.de",
            password_hash=hash_password("verysecret123"),
            first_name="P", last_name="K",
            role="pflegekraft",
            org_id=org_id,
            is_active=True,
        )
        from datetime import datetime
        pk.verified_email_at = datetime.utcnow()
        db_session.add(pk)
        db_session.flush()
        db_session.add(UserOrgMembership(
            user_id=pk.id, org_id=org_id, role="pflegekraft", is_primary=True,
        ))
        db_session.commit()

        # 2) PK-Login via Cookie-Jar in eigenem Client
        from fastapi.testclient import TestClient
        from app.main import app
        from app.db.session import get_db

        def _override():
            yield db_session

        app.dependency_overrides[get_db] = _override
        with TestClient(app) as pk_client:
            login = pk_client.post(
                "/auth/login",
                json={"email": "pk@muster.de", "password": "verysecret123"},
            )
            assert login.status_code == 200, login.text
            pk_client.app.state.atlas_repo = object()

            r = pk_client.get("/api/cockpit/atlas/profil")
            assert r.status_code == 403, r.text


# ─── PUT /profil ────────────────────────────────────────────────────────────

class TestPutProfil:
    def test_setzt_atomare_bool_felder(self, client, db_session, onboarded_org):
        _force_atlas_loaded(client)
        org_id, _ = _org_user_ids(db_session, onboarded_org)

        r = client.put(
            "/api/cockpit/atlas/profil",
            json={"org.btm_behandlung": True, "org.ausbildende_einrichtung": True},
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert "org.btm_behandlung" in body["geaenderte_felder"]
        assert body["profil"]["org_btm_behandlung"] is True
        assert body["profil"]["org_ausbildende_einrichtung"] is True
        # geantwortete_felder enthält die zwei Pfade
        assert set(body["profil"]["geantwortete_felder"]) >= {
            "org.btm_behandlung", "org.ausbildende_einrichtung"
        }

        # DB-Verifikation: zwei OrgFact-Zeilen mit atlas.-Prefix
        db_session.expire_all()
        facts = db_session.query(OrgFact).filter(
            OrgFact.org_id == org_id,
            OrgFact.fact_key.like("atlas.%"),
        ).all()
        keys = {f.fact_key for f in facts}
        assert keys == {"atlas.org_btm_behandlung", "atlas.org_ausbildende_einrichtung"}
        for f in facts:
            assert f.source == "manuell"
            assert f.confidence == "explizit"

    def test_setzt_enum_array_branche(self, client, onboarded_org):
        _force_atlas_loaded(client)
        r = client.put(
            "/api/cockpit/atlas/profil",
            json={"branche": ["pflege-ambulant", "tagespflege"]},
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["profil"]["branche"] == ["pflege-ambulant", "tagespflege"]

    def test_setzt_rollen_sub_dict(self, client, db_session, onboarded_org):
        _force_atlas_loaded(client)
        r = client.put(
            "/api/cockpit/atlas/profil",
            json={
                "org.bestehende_rollen.pdl": True,
                "org.bestehende_rollen.qmb": True,
                "org.bestehende_rollen.brandschutzhelfer_anzahl": 3,
            },
        )
        assert r.status_code == 200, r.text
        body = r.json()
        rollen = body["profil"]["org_bestehende_rollen"]
        assert rollen.get("pdl") is True
        assert rollen.get("qmb") is True
        assert rollen.get("brandschutzhelfer_anzahl") == 3

        # GET liefert dieselben Werte
        r2 = client.get("/api/cockpit/atlas/profil")
        assert r2.status_code == 200
        rollen2 = r2.json()["org_bestehende_rollen"]
        assert rollen2.get("pdl") is True
        assert rollen2.get("brandschutzhelfer_anzahl") == 3

    def test_setzt_int_und_enum(self, client, onboarded_org):
        _force_atlas_loaded(client)
        r = client.put(
            "/api/cockpit/atlas/profil",
            json={
                "rechtsform": "GmbH",
                "groesse.min_beschaeftigte": 12,
                "org.standorte_anzahl": 2,
            },
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["profil"]["rechtsform"] == "GmbH"
        assert body["profil"]["groesse_min_beschaeftigte"] == 12
        assert body["profil"]["org_standorte_anzahl"] == 2

    def test_unbekanntes_feld_422(self, client, onboarded_org):
        _force_atlas_loaded(client)
        r = client.put(
            "/api/cockpit/atlas/profil",
            json={"org.gibts_nicht": True},
        )
        assert r.status_code == 422
        assert "unbekanntes Feld" in r.json()["detail"]

    def test_falscher_typ_422(self, client, onboarded_org):
        _force_atlas_loaded(client)
        r = client.put(
            "/api/cockpit/atlas/profil",
            json={"org.btm_behandlung": "vielleicht"},
        )
        assert r.status_code == 422

    def test_enum_wert_nicht_erlaubt_422(self, client, onboarded_org):
        _force_atlas_loaded(client)
        r = client.put(
            "/api/cockpit/atlas/profil",
            json={"rechtsform": "Pirat"},
        )
        assert r.status_code == 422

    def test_503_wenn_atlas_repo_none(self, client, onboarded_org):
        _force_atlas_none(client)
        r = client.put(
            "/api/cockpit/atlas/profil",
            json={"org.btm_behandlung": True},
        )
        assert r.status_code == 503

    def test_get_nach_put_zeigt_aenderungen(self, client, onboarded_org):
        _force_atlas_loaded(client)
        client.put(
            "/api/cockpit/atlas/profil",
            json={"org.btm_behandlung": True, "rechtsform": "GmbH"},
        )
        r = client.get("/api/cockpit/atlas/profil")
        assert r.status_code == 200
        body = r.json()
        assert body["org_btm_behandlung"] is True
        assert body["rechtsform"] == "GmbH"
        assert set(body["geantwortete_felder"]) == {"org.btm_behandlung", "rechtsform"}


# ─── Tenant-Isolation ───────────────────────────────────────────────────────

class TestTenantIsolation:
    def test_zweite_org_sieht_eigenes_profil(
        self, client, db_session, onboarded_org, second_org_client
    ):
        _force_atlas_loaded(client)
        _force_atlas_loaded(second_org_client)

        # Org A schreibt einen unverwechselbaren Wert
        ra = client.put(
            "/api/cockpit/atlas/profil",
            json={"org.btm_behandlung": True},
        )
        assert ra.status_code == 200

        # Org B liest — DEFAULT, kein Cross-Tenant-Leak
        rb = second_org_client.get("/api/cockpit/atlas/profil")
        assert rb.status_code == 200
        bod_b = rb.json()
        assert bod_b["org_btm_behandlung"] is False
        assert bod_b["geantwortete_felder"] == []

        # Org B schreibt eigenes Feld
        rb2 = second_org_client.put(
            "/api/cockpit/atlas/profil",
            json={"rechtsform": "eG"},
        )
        assert rb2.status_code == 200

        # Org A unverändert
        ra2 = client.get("/api/cockpit/atlas/profil")
        bod_a = ra2.json()
        assert bod_a["rechtsform"] != "eG"
        assert bod_a["org_btm_behandlung"] is True
