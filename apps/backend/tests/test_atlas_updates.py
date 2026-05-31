"""Tests fuer Atlas-Update-Push (Issue #276).

Wir testen reine Service-/Repository-/API-Logik ohne echten qm-research-
Atlas. Stattdessen mocken wir ``AtlasRepository``-aehnliche Stubs mit
einer Pflicht-ID-Menge und einer Version.

Faelle
------
* Erster Boot → Baseline-Eintrag, kein Broadcast.
* Zweiter Boot mit neuer Version + neuen Pflichten → Broadcast an alle Orgs.
* Reload mit bereits getrackter Version → kein Eintrag.
* GET /api/updates liefert nur ungelesene, hart org-scoped.
* PUT /api/updates/{id}/gelesen setzt Flag und ist idempotent.
* Fremde Org → 404 (Tenant-Isolation).
* Mutierender PUT als MA-Rolle → 403 (Role-Gate).
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.models.atlas_update import AtlasUpdate, OrgUpdateNotification
from app.models.organization import Organization
from app.models.user import User
from app.repositories import atlas_update_repository
from app.services import atlas_update_service


# ── Helpers ─────────────────────────────────────────────────────────────────


class _FakeAtlas:
    """Stand-in fuer ``AtlasRepository`` mit den Feldern, die der Service liest."""

    def __init__(self, version: str, pflicht_ids: list[str]) -> None:
        self.version = version
        self.pflichten_by_id = {pid: object() for pid in pflicht_ids}


def _org_user_ids(db, onboarded_org) -> tuple[int, int]:
    user = db.query(User).filter(User.email == onboarded_org["email"]).one()
    org = db.query(Organization).filter(Organization.id == user.org_id).one()
    return org.id, user.id


# ── Service-Level ───────────────────────────────────────────────────────────


class TestDetectAndBroadcast:
    def test_erster_lauf_setzt_baseline_ohne_broadcast(
        self, client, db_session, onboarded_org,
    ):
        atlas = _FakeAtlas("abc1234", ["p1", "p2"])
        result = atlas_update_service.detect_and_broadcast(
            db_session, atlas_repo=atlas,
        )
        assert result["status"] == "baseline"
        assert result["benachrichtigt"] == 0

        # Eintrag liegt in der DB, aber KEINE Notifications.
        updates = db_session.query(AtlasUpdate).all()
        assert len(updates) == 1
        assert updates[0].atlas_version == "abc1234"
        notes = db_session.query(OrgUpdateNotification).all()
        assert notes == []

    def test_zweiter_lauf_mit_neuer_pflicht_broadcast_an_alle_orgs(
        self, client, db_session, onboarded_org, second_org_client,
    ):
        # Baseline
        atlas_update_service.detect_and_broadcast(
            db_session, atlas_repo=_FakeAtlas("abc1234", ["p1", "p2"]),
        )
        # Zweiter Atlas-Snapshot mit neuer Pflicht
        result = atlas_update_service.detect_and_broadcast(
            db_session, atlas_repo=_FakeAtlas("def5678", ["p1", "p2", "p3"]),
        )
        assert result["status"] == "broadcast"
        assert result["neu"] == 1
        # 2 Orgs onboarded → 2 Notifications
        assert result["benachrichtigt"] == 2

        notes = db_session.query(OrgUpdateNotification).all()
        assert len(notes) == 2
        assert all(n.gelesen is False for n in notes)

    def test_reload_mit_bekannter_version_ist_noop(
        self, client, db_session, onboarded_org,
    ):
        atlas = _FakeAtlas("abc1234", ["p1"])
        atlas_update_service.detect_and_broadcast(db_session, atlas_repo=atlas)
        # Gleicher Aufruf — keine zusaetzlichen Eintraege.
        result = atlas_update_service.detect_and_broadcast(
            db_session, atlas_repo=atlas,
        )
        assert result["status"] == "skipped"
        assert result["reason"] == "version-bekannt"
        assert db_session.query(AtlasUpdate).count() == 1

    def test_ohne_version_pin_passiert_nichts(self, db_session):
        atlas = _FakeAtlas("unknown", ["p1"])
        result = atlas_update_service.detect_and_broadcast(
            db_session, atlas_repo=atlas,
        )
        assert result["status"] == "skipped"
        assert result["reason"] == "kein-version-pin"
        assert db_session.query(AtlasUpdate).count() == 0

    def test_neue_version_ohne_neue_pflichten_kein_broadcast(
        self, client, db_session, onboarded_org,
    ):
        atlas_update_service.detect_and_broadcast(
            db_session, atlas_repo=_FakeAtlas("v1", ["p1"]),
        )
        result = atlas_update_service.detect_and_broadcast(
            db_session, atlas_repo=_FakeAtlas("v2", ["p1"]),
        )
        assert result["status"] == "no-new-pflichten"
        assert db_session.query(OrgUpdateNotification).count() == 0


# ── API-Level ───────────────────────────────────────────────────────────────


class TestUpdatesApi:
    def _seed_update(self, db, *, org_id: int) -> OrgUpdateNotification:
        """Erzeugt einen AtlasUpdate + Notification fuer die Test-Org."""
        upd = atlas_update_repository.create_update(
            db, atlas_version="v-test", neu_hinzugefuegt=["p-neu"],
        )
        atlas_update_repository.broadcast_to_all_orgs(db, atlas_update=upd)
        db.commit()
        note = (
            db.query(OrgUpdateNotification)
            .filter(
                OrgUpdateNotification.org_id == org_id,
                OrgUpdateNotification.atlas_update_id == upd.id,
            )
            .one()
        )
        return note

    def test_get_listet_ungelesene_und_zaehler(
        self, client, db_session, onboarded_org,
    ):
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        self._seed_update(db_session, org_id=org_id)

        r = client.get("/api/updates")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["ungelesen_count"] == 1
        assert len(body["items"]) == 1
        item = body["items"][0]
        assert item["atlas_version"] == "v-test"
        assert item["neu_hinzugefuegt"] == ["p-neu"]
        assert item["gelesen"] is False

    def test_put_gelesen_markiert_und_idempotent(
        self, client, db_session, onboarded_org,
    ):
        org_id, _ = _org_user_ids(db_session, onboarded_org)
        note = self._seed_update(db_session, org_id=org_id)

        r = client.put(f"/api/updates/{note.id}/gelesen")
        assert r.status_code == 200, r.text
        assert r.json()["gelesen"] is True

        # GET sieht jetzt 0 ungelesene
        r2 = client.get("/api/updates")
        assert r2.status_code == 200
        assert r2.json()["ungelesen_count"] == 0

        # Erneuter PUT bleibt 200 (idempotent)
        r3 = client.put(f"/api/updates/{note.id}/gelesen")
        assert r3.status_code == 200

    def test_put_fremde_org_404(
        self, client, db_session, onboarded_org, second_org_client,
    ):
        # Notification der ZWEITEN Org seeden.
        other_user = (
            db_session.query(User)
            .filter(User.email == "inhaber@zweiter.de")
            .one()
        )
        other_org_id = other_user.org_id
        note = self._seed_update(db_session, org_id=other_org_id)

        # Erste Org versucht, fremde Notification zu markieren.
        r = client.put(f"/api/updates/{note.id}/gelesen")
        assert r.status_code == 404

    def test_get_isoliert_org_strikt(
        self, client, db_session, onboarded_org, second_org_client,
    ):
        # Update fuer BEIDE Orgs erzeugen.
        upd = atlas_update_repository.create_update(
            db_session, atlas_version="v-iso", neu_hinzugefuegt=["x"],
        )
        atlas_update_repository.broadcast_to_all_orgs(
            db_session, atlas_update=upd,
        )
        db_session.commit()

        # Erste Org markiert ihren Eintrag gelesen.
        first = client.get("/api/updates").json()
        nid = first["items"][0]["id"]
        client.put(f"/api/updates/{nid}/gelesen")

        # Zweite Org sieht ihren Eintrag NOCH als ungelesen.
        r = second_org_client.get("/api/updates")
        assert r.status_code == 200
        assert r.json()["ungelesen_count"] == 1

    def test_put_als_pflegekraft_403(
        self, client, db_session, onboarded_org,
    ):
        # Wir downgraden die Rolle des Inhabers auf "pflegekraft" und holen
        # ein neues Token, damit der Role-Gate greift. Token wird nur beim
        # Login neu signiert — daher Re-Login nach Update.
        user = (
            db_session.query(User)
            .filter(User.email == onboarded_org["email"])
            .one()
        )
        user.role = "pflegekraft"
        db_session.commit()

        # Re-Login, damit das Token die neue Rolle enthaelt.
        r = client.post(
            "/auth/login",
            json={"email": onboarded_org["email"], "password": "verysecret123"},
        )
        assert r.status_code == 200, r.text

        # PUT wird blockiert — der Role-Gate erlaubt nur inhaber/qmb.
        r = client.put("/api/updates/9999/gelesen")
        assert r.status_code == 403
