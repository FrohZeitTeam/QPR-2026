"""Tests fuer den Mappen-Snapshot-Export (Issue #272).

Deckt:
  - POST /api/mappe/snapshot erzeugt ZIP mit Dokumenten + manifest.json
  - Manifest enthaelt created_at, org_name, item_count, items[]
  - GET /api/mappe/snapshots listet Snapshots der eigenen Org (neueste zuerst)
  - GET /api/mappe/snapshots/{id}/download streamt ZIP-Bytes
  - DELETE /api/mappe/snapshots/{id} entfernt DB-Record + Datei
  - Auto-Rotation: max. 10 Snapshots/Org, aelteste wird geloescht
  - Tenant-Isolation: Org B sieht Snapshots von Org A nicht (404 bei Zugriff)
  - Role-Gate: nicht-Inhaber/QMB dürfen NICHT POST/DELETE machen
  - Audit-Log enthaelt snapshot_created / snapshot_deleted
"""

from __future__ import annotations

import io
import json
import os
import shutil
import zipfile
from pathlib import Path

import pytest

from app.models.audit_log import AuditLog
from app.models.mappe_snapshot import MappeSnapshot
from app.services import mappe_snapshot_service


# ─── Hilfsfunktionen ────────────────────────────────────────────────────────


def _make_pdf_bytes() -> bytes:
    """Minimales, gueltiges PDF fuer Tests."""
    return b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF"


def _upload(client, *, filename="test.pdf", content_type="application/pdf",
            title="Test-Dokument", doc_type="sonstiges", qb_key=None,
            data=None):
    if data is None:
        data = _make_pdf_bytes()
    fields = {"title": title, "doc_type": doc_type}
    if qb_key:
        fields["qb_key"] = qb_key
    return client.post(
        "/api/documents",
        files={"file": (filename, io.BytesIO(data), content_type)},
        data=fields,
    )


@pytest.fixture(autouse=True)
def _snapshot_cleanup(tmp_path, monkeypatch):
    """Snapshot-Basisdir auf tmp_path umlenken — kein Muell im Repo-Verzeichnis.

    Die Service-Modulvariable ``_SNAPSHOT_BASE_DIR`` wird per monkeypatch fuer
    die Test-Laufzeit auf ein frisches Verzeichnis gesetzt; danach wieder
    auto-aufgeraeumt durch pytest-tmp-Cleanup.
    """
    base = tmp_path / "snapshots"
    base.mkdir()
    monkeypatch.setattr(mappe_snapshot_service, "_SNAPSHOT_BASE_DIR", base)
    yield
    # tmp_path wird von pytest selbst gecleaned.


# ─── Service-Logik (reine Unit-Tests) ────────────────────────────────────────


def test_build_snapshot_creates_zip_with_manifest(client, onboarded_org, db_session):
    """Snapshot enthaelt manifest.json plus hochgeladene Dokumente."""
    r = _upload(client, title="Hygieneplan", qb_key="QB2")
    assert r.status_code == 201

    snap = mappe_snapshot_service.build_snapshot(
        db_session,
        org_id=onboarded_org["org_id"],
        user_id=onboarded_org["id"],
        label="Vor MD-Pruefung",
    )

    assert snap.id is not None
    assert snap.label == "Vor MD-Pruefung"
    assert snap.item_count == 1
    assert snap.size_bytes > 0

    # ZIP-Datei lesbar + enthaelt manifest.json
    zip_path = Path(snap.zip_path)
    assert zip_path.exists()
    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        assert "manifest.json" in names
        manifest = json.loads(zf.read("manifest.json"))
        assert manifest["org_name"] == "Pflegedienst Muster GmbH"
        assert manifest["item_count"] == 1
        assert manifest["label"] == "Vor MD-Pruefung"
        assert len(manifest["items"]) == 1
        item = manifest["items"][0]
        assert item["titel"] == "Hygieneplan"
        assert item["pflicht_id"] == "QB2"
        # Die referenzierte Datei muss im ZIP sein
        assert item["dateipfad"] in names


def test_build_snapshot_empty_org_creates_manifest_only(db_session, onboarded_org):
    """Auch ohne Dokumente: Snapshot mit Manifest (item_count=0) entsteht."""
    snap = mappe_snapshot_service.build_snapshot(
        db_session,
        org_id=onboarded_org["org_id"],
        user_id=onboarded_org["id"],
    )
    assert snap.item_count == 0
    with zipfile.ZipFile(snap.zip_path) as zf:
        assert "manifest.json" in zf.namelist()
        manifest = json.loads(zf.read("manifest.json"))
        assert manifest["items"] == []


def test_auto_rotation_max_10_snapshots_per_org(db_session, onboarded_org):
    """Bei 11. Snapshot wird der aelteste DB-Eintrag + ZIP geloescht."""
    org_id = onboarded_org["org_id"]
    user_id = onboarded_org["id"]
    created = []
    for i in range(mappe_snapshot_service.MAX_SNAPSHOTS_PER_ORG + 1):
        s = mappe_snapshot_service.build_snapshot(
            db_session, org_id=org_id, user_id=user_id, label=f"snap-{i}",
        )
        created.append(s.id)

    rows = mappe_snapshot_service.list_snapshots(db_session, org_id)
    assert len(rows) == mappe_snapshot_service.MAX_SNAPSHOTS_PER_ORG
    # Aeltester (= erster erstellter) muss raus sein
    surviving_ids = {r.id for r in rows}
    assert created[0] not in surviving_ids
    assert created[-1] in surviving_ids


# ─── API-Endpoints ──────────────────────────────────────────────────────────


def test_post_snapshot_201_and_response(client, onboarded_org):
    r = client.post("/api/mappe/snapshot", json={"label": "Test"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["id"] > 0
    assert body["label"] == "Test"
    assert body["item_count"] == 0
    assert body["size_bytes"] > 0
    assert body["created_at"]


def test_post_snapshot_without_label_201(client, onboarded_org):
    """Label ist optional — kein Body funktioniert."""
    r = client.post("/api/mappe/snapshot")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["label"] is None


def test_post_snapshot_label_too_long_is_422(client, onboarded_org):
    """Pydantic max_length=120 blockt zu lange Labels."""
    r = client.post("/api/mappe/snapshot", json={"label": "x" * 200})
    assert r.status_code == 422


def test_list_snapshots_returns_newest_first(client, onboarded_org, db_session):
    """Reihenfolge: created_at DESC."""
    a = client.post("/api/mappe/snapshot", json={"label": "A"}).json()
    b = client.post("/api/mappe/snapshot", json={"label": "B"}).json()
    r = client.get("/api/mappe/snapshots")
    assert r.status_code == 200
    labels = [s["label"] for s in r.json()]
    # Neuester zuerst
    assert labels[0] == "B"
    assert labels[1] == "A"


def test_download_snapshot_streams_zip(client, onboarded_org):
    _upload(client, title="Pflegevertrag", qb_key="QB1")
    create_resp = client.post("/api/mappe/snapshot", json={"label": "DL"})
    snap_id = create_resp.json()["id"]

    r = client.get(f"/api/mappe/snapshots/{snap_id}/download")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/zip"
    # Inhalte: ZIP mit manifest.json
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        assert "manifest.json" in zf.namelist()


def test_download_unknown_snapshot_404(client, onboarded_org):
    r = client.get("/api/mappe/snapshots/99999/download")
    assert r.status_code == 404


def test_delete_snapshot_removes_record_and_file(client, onboarded_org, db_session):
    snap_id = client.post("/api/mappe/snapshot", json={"label": "del"}).json()["id"]
    snap = db_session.query(MappeSnapshot).filter_by(id=snap_id).one()
    zip_path = Path(snap.zip_path)
    assert zip_path.exists()

    r = client.delete(f"/api/mappe/snapshots/{snap_id}")
    assert r.status_code == 204

    db_session.expire_all()
    assert db_session.query(MappeSnapshot).filter_by(id=snap_id).one_or_none() is None
    assert not zip_path.exists()


def test_delete_unknown_snapshot_404(client, onboarded_org):
    r = client.delete("/api/mappe/snapshots/99999")
    assert r.status_code == 404


# ─── Tenant-Isolation ───────────────────────────────────────────────────────


def test_tenant_isolation_other_org_cannot_see_or_download(
    client, onboarded_org, second_org_client, db_session,
):
    # Org A erstellt Snapshot
    snap_id = client.post("/api/mappe/snapshot", json={"label": "A-snap"}).json()["id"]

    # Org B listet → leer (nicht den von A)
    r_list = second_org_client.get("/api/mappe/snapshots")
    assert r_list.status_code == 200
    assert r_list.json() == []

    # Org B versucht Download → 404
    r_dl = second_org_client.get(f"/api/mappe/snapshots/{snap_id}/download")
    assert r_dl.status_code == 404

    # Org B versucht Loeschen → 404
    r_del = second_org_client.delete(f"/api/mappe/snapshots/{snap_id}")
    assert r_del.status_code == 404


# ─── Role-Gate ──────────────────────────────────────────────────────────────


def _login_as_member(client, db_session, *, role: str, email: str) -> None:
    """Erzeugt User mit gegebener Rolle in der bestehenden Org und logged ein."""
    from datetime import datetime

    from app.core.security import hash_password
    from app.models.user import User
    from app.models.user_org_membership import UserOrgMembership

    # Org A hat onboarded_org als Inhaber. Wir bauen einen User mit Rolle "mitarbeiter".
    org_user = db_session.query(User).filter(User.email == "inhaber@muster.de").one()
    org_id = org_user.org_id

    u = User(
        email=email,
        password_hash=hash_password("verysecret123"),
        first_name="M",
        last_name="X",
        org_id=org_id,
        role=role,
        is_active=True,
        verified_email_at=datetime.utcnow(),
    )
    db_session.add(u)
    db_session.flush()
    db_session.add(UserOrgMembership(user_id=u.id, org_id=org_id, role=role))
    db_session.commit()

    # Cookies clearen + neu einloggen
    client.cookies.clear()
    r = client.post(
        "/auth/login",
        json={"email": email, "password": "verysecret123"},
    )
    assert r.status_code == 200, r.text


def test_role_gate_pflegekraft_cannot_create_snapshot(client, onboarded_org, db_session):
    _login_as_member(client, db_session, role="pflegekraft", email="mit@muster.de")
    r = client.post("/api/mappe/snapshot", json={"label": "blocked"})
    assert r.status_code == 403


def test_role_gate_pflegekraft_cannot_delete_snapshot(client, onboarded_org, db_session):
    # Inhaber erstellt Snapshot zuerst
    snap_id = client.post("/api/mappe/snapshot", json={"label": "x"}).json()["id"]
    _login_as_member(client, db_session, role="pflegekraft", email="mit2@muster.de")
    r = client.delete(f"/api/mappe/snapshots/{snap_id}")
    assert r.status_code == 403


def test_role_gate_qmb_can_create_snapshot(client, onboarded_org, db_session):
    _login_as_member(client, db_session, role="qmb", email="qmb@muster.de")
    r = client.post("/api/mappe/snapshot", json={"label": "qmb"})
    assert r.status_code == 201


# ─── Audit ──────────────────────────────────────────────────────────────────


def test_audit_log_on_create_and_delete(client, onboarded_org, db_session):
    snap_id = client.post("/api/mappe/snapshot", json={"label": "audit"}).json()["id"]
    r = client.delete(f"/api/mappe/snapshots/{snap_id}")
    assert r.status_code == 204

    actions = [
        a.action for a in db_session.query(AuditLog)
        .filter(AuditLog.action.in_(["mappe.snapshot_created", "mappe.snapshot_deleted"]))
        .all()
    ]
    assert "mappe.snapshot_created" in actions
    assert "mappe.snapshot_deleted" in actions
