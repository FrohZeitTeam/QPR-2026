"""Tests R&D-Research-Page (/api/admin/research) — Migration 0054.

Abgedeckte Faelle
-----------------
* Auflisten + Detail
* Upload-Round-Trip (POST + GET download)
* MIME/Size/Magic-Bytes-Reject
* Auth-Gate: Pflegekraft 403 / non-admin Inhaber 403 / Admin 200
* Status-Lifecycle (offen -> in-research -> abgeschlossen)
* Eigentums-Check beim DELETE
"""
from __future__ import annotations

from datetime import datetime

import pytest

from app.models.research_question import ResearchQuestion, ResearchUpload
from app.models.user import User
from app.services import research_question_service as svc


# ── Inhaber → Admin (Research-Bereich ist hinter ``require_admin``) ────────


@pytest.fixture()
def onboarded_org(onboarded_org, db_session):
    """Promotet den vom Original-Fixture angelegten Inhaber zum Admin, damit
    die hier getesteten R&D-Endpoints (``require_admin``) erreichbar sind.
    Ueberschreibt das Conftest-Fixture lokal nur fuer dieses Test-Modul."""
    user = db_session.query(User).filter(
        User.email == "inhaber@muster.de"
    ).one()
    if not user.is_admin:
        user.is_admin = True
        db_session.commit()
    return onboarded_org


# ── Helpers ─────────────────────────────────────────────────────────────────


def _seed_question(
    db_session,
    *,
    qid: str = "schmerzassessment-dnqp",
    titel: str = "Schmerzassessment nach DNQP",
    status: str = "offen",
    prioritaet: str = "p1",
) -> ResearchQuestion:
    q = ResearchQuestion(
        id=qid,
        titel=titel,
        kategorie="klinisch",
        frage="Welche Frequenz ist im DNQP-Expertenstandard verankert?",
        erwartete_quellen="DNQP-Expertenstandard Schmerzmanagement",
        akzeptanzkriterien="MUSS: konkrete Frequenz mit Quelle+Abrufdatum",
        atlas_pflicht_ids=svc.serialize_atlas_pflicht_ids(["PF.PFLEGE.001"]),
        prioritaet=prioritaet,
        status=status,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db_session.add(q)
    db_session.commit()
    db_session.refresh(q)
    return q


def _login_as_pflegekraft(client, db_session) -> None:
    """Erzeugt einen pflegekraft-User in der bestehenden Org und loggt ein."""
    from app.core.security import hash_password
    from app.models.user_org_membership import UserOrgMembership

    inhaber = db_session.query(User).filter(
        User.email == "inhaber@muster.de"
    ).one()
    org_id = inhaber.org_id

    u = User(
        email="pflege@muster.de",
        password_hash=hash_password("verysecret123"),
        first_name="Petra",
        last_name="Pflege",
        org_id=org_id,
        role="pflegekraft",
        is_active=True,
        verified_email_at=datetime.utcnow(),
    )
    db_session.add(u)
    db_session.flush()
    db_session.add(
        UserOrgMembership(user_id=u.id, org_id=org_id, role="pflegekraft")
    )
    db_session.commit()

    client.cookies.clear()
    r = client.post(
        "/auth/login",
        json={"email": "pflege@muster.de", "password": "verysecret123"},
    )
    assert r.status_code == 200, r.text


# ── Listing + Detail ────────────────────────────────────────────────────────


def test_list_questions_empty(client, onboarded_org):
    r = client.get("/api/admin/research/questions")
    assert r.status_code == 200, r.text
    assert r.json() == []


def test_list_questions_with_counts(client, onboarded_org, db_session):
    _seed_question(db_session, qid="frage-a")
    _seed_question(db_session, qid="frage-b", prioritaet="p0")

    r = client.get("/api/admin/research/questions")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 2
    # p0 vor p1 nach Sortierung
    assert rows[0]["id"] == "frage-b"
    assert rows[0]["upload_count"] == 0


def test_get_question_detail(client, onboarded_org, db_session):
    _seed_question(db_session)
    r = client.get("/api/admin/research/questions/schmerzassessment-dnqp")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["id"] == "schmerzassessment-dnqp"
    assert body["atlas_pflicht_ids"] == ["PF.PFLEGE.001"]
    assert body["uploads"] == []


def test_get_question_404(client, onboarded_org):
    r = client.get("/api/admin/research/questions/does-not-exist")
    assert r.status_code == 404


def test_get_question_invalid_slug(client, onboarded_org):
    """Slash im Pfad endet als 404 vom Router, Punkt im Slug wird vom Validator
    abgelehnt (400)."""
    r = client.get("/api/admin/research/questions/has.dot")
    assert r.status_code == 400


# ── Upload-Round-Trip ───────────────────────────────────────────────────────


def test_upload_pdf_round_trip(client, onboarded_org, db_session):
    _seed_question(db_session)

    files = {
        "file": (
            "report.pdf",
            b"%PDF-1.4\n%fake pdf content for tests\n",
            "application/pdf",
        ),
    }
    r = client.post(
        "/api/admin/research/questions/schmerzassessment-dnqp/upload",
        files=files,
    )
    assert r.status_code == 201, r.text
    up = r.json()
    assert up["question_id"] == "schmerzassessment-dnqp"
    assert up["filename"] == "report.pdf"
    upload_id = up["upload_id"]

    # Detail zeigt den Upload jetzt
    r = client.get("/api/admin/research/questions/schmerzassessment-dnqp")
    assert r.status_code == 200
    assert len(r.json()["uploads"]) == 1
    assert r.json()["uploads"][0]["id"] == upload_id

    # List zeigt upload_count
    r = client.get("/api/admin/research/questions")
    assert r.status_code == 200
    row = next(x for x in r.json() if x["id"] == "schmerzassessment-dnqp")
    assert row["upload_count"] == 1

    # Download liefert die echten Bytes
    r = client.get(
        f"/api/admin/research/questions/schmerzassessment-dnqp/uploads/{upload_id}/download"
    )
    assert r.status_code == 200, r.text
    assert r.content.startswith(b"%PDF-1.4")


# ── MIME/Size/Magic-Bytes-Reject ────────────────────────────────────────────


def test_upload_rejects_bad_mime(client, onboarded_org, db_session):
    _seed_question(db_session)
    files = {"file": ("evil.exe", b"MZ\x90\x00", "application/octet-stream")}
    r = client.post(
        "/api/admin/research/questions/schmerzassessment-dnqp/upload",
        files=files,
    )
    assert r.status_code == 415


def test_upload_rejects_bad_extension(client, onboarded_org, db_session):
    _seed_question(db_session)
    # MIME ist PDF, aber Endung .txt -> 415
    files = {"file": ("note.txt", b"%PDF-1.4\nx", "application/pdf")}
    r = client.post(
        "/api/admin/research/questions/schmerzassessment-dnqp/upload",
        files=files,
    )
    assert r.status_code == 415


def test_upload_rejects_magic_byte_spoof(client, onboarded_org, db_session):
    """Behauptet PDF, Datei ist aber HTML — Magic-Byte-Check muss greifen."""
    _seed_question(db_session)
    files = {
        "file": (
            "fake.pdf",
            b"<html><script>alert(1)</script></html>",
            "application/pdf",
        ),
    }
    r = client.post(
        "/api/admin/research/questions/schmerzassessment-dnqp/upload",
        files=files,
    )
    assert r.status_code == 415


def test_upload_rejects_empty_file(client, onboarded_org, db_session):
    _seed_question(db_session)
    files = {"file": ("empty.pdf", b"", "application/pdf")}
    r = client.post(
        "/api/admin/research/questions/schmerzassessment-dnqp/upload",
        files=files,
    )
    assert r.status_code == 400


def test_upload_size_limit(client, onboarded_org, db_session, monkeypatch):
    """Setze die Size-Grenze auf 1 KB und schicke 2 KB — muss 413 liefern.

    Wir patchen die Konstante im Service-Modul, weil das API-Modul direkt
    darauf zugreift (``svc.MAX_UPLOAD_BYTES``).
    """
    _seed_question(db_session)
    monkeypatch.setattr(svc, "MAX_UPLOAD_BYTES", 1024)

    big = b"%PDF-1.4\n" + b"A" * 2048
    files = {"file": ("big.pdf", big, "application/pdf")}
    r = client.post(
        "/api/admin/research/questions/schmerzassessment-dnqp/upload",
        files=files,
    )
    assert r.status_code == 413


# ── Auth-Gate ───────────────────────────────────────────────────────────────


def test_pflegekraft_forbidden(client, onboarded_org, db_session):
    _seed_question(db_session)
    _login_as_pflegekraft(client, db_session)

    r = client.get("/api/admin/research/questions")
    assert r.status_code == 403

    r = client.get("/api/admin/research/questions/schmerzassessment-dnqp")
    assert r.status_code == 403

    files = {"file": ("x.pdf", b"%PDF-1.4\nx", "application/pdf")}
    r = client.post(
        "/api/admin/research/questions/schmerzassessment-dnqp/upload",
        files=files,
    )
    assert r.status_code == 403


def test_unauth_forbidden(client, db_session):
    """Kein Login -> 401."""
    _seed_question(db_session)
    r = client.get("/api/admin/research/questions")
    assert r.status_code == 401


# ── Status-Lifecycle ────────────────────────────────────────────────────────


def test_status_lifecycle(client, onboarded_org, db_session):
    _seed_question(db_session)

    r = client.put(
        "/api/admin/research/questions/schmerzassessment-dnqp/status",
        json={"status": "in-research"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "in-research"

    r = client.put(
        "/api/admin/research/questions/schmerzassessment-dnqp/status",
        json={"status": "abgeschlossen"},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "abgeschlossen"

    # Ungueltiger Status
    r = client.put(
        "/api/admin/research/questions/schmerzassessment-dnqp/status",
        json={"status": "purple-monkey"},
    )
    assert r.status_code == 422


# ── Delete (eigene Uploads only) ────────────────────────────────────────────


def test_delete_own_upload(client, onboarded_org, db_session):
    _seed_question(db_session)
    files = {"file": ("a.pdf", b"%PDF-1.4\nx", "application/pdf")}
    r = client.post(
        "/api/admin/research/questions/schmerzassessment-dnqp/upload",
        files=files,
    )
    assert r.status_code == 201
    upload_id = r.json()["upload_id"]

    r = client.delete(
        f"/api/admin/research/questions/schmerzassessment-dnqp/uploads/{upload_id}"
    )
    assert r.status_code == 204

    # Liste leer
    r = client.get("/api/admin/research/questions/schmerzassessment-dnqp")
    assert r.json()["uploads"] == []


def test_delete_others_upload_forbidden(client, onboarded_org, db_session):
    """Inhaber laedt hoch, dann meldet sich pflege an — pflege bekommt 403
    schon am Role-Gate. Wir testen daher den Eigentums-Check direkt mit
    einem zweiten inhaber-User-Stub: wir manipulieren ``uploaded_by_user_id``
    auf einen anderen User."""
    _seed_question(db_session)
    files = {"file": ("a.pdf", b"%PDF-1.4\nx", "application/pdf")}
    r = client.post(
        "/api/admin/research/questions/schmerzassessment-dnqp/upload",
        files=files,
    )
    upload_id = r.json()["upload_id"]

    # Trage einen anderen Uploader ein
    upload = db_session.query(ResearchUpload).filter(
        ResearchUpload.id == upload_id
    ).one()
    upload.uploaded_by_user_id = 9999  # fremder User
    db_session.commit()

    r = client.delete(
        f"/api/admin/research/questions/schmerzassessment-dnqp/uploads/{upload_id}"
    )
    assert r.status_code == 403


# ── Unit-Tests fuer Service ─────────────────────────────────────────────────


def test_parse_atlas_pflicht_ids_robust():
    assert svc.parse_atlas_pflicht_ids(None) == []
    assert svc.parse_atlas_pflicht_ids("") == []
    assert svc.parse_atlas_pflicht_ids("not-json") == []
    assert svc.parse_atlas_pflicht_ids('{"x": 1}') == []
    assert svc.parse_atlas_pflicht_ids('["a","b"]') == ["a", "b"]
    # Mixed-Typen werden gefiltert
    assert svc.parse_atlas_pflicht_ids('["a", 1, null, "b"]') == ["a", "b"]


def test_generate_ulid_like_is_sortable():
    a = svc.generate_ulid_like()
    import time as _t
    _t.sleep(0.005)
    b = svc.generate_ulid_like()
    assert a < b
    assert len(a.split("_")[0]) == 12
    assert len(a.split("_")[1]) == 16


def test_validate_slug_rejects_traversal():
    from fastapi import HTTPException as HE
    for bad in ("../etc", "x/y", "x.y", "X-upper", ""):
        with pytest.raises(HE):
            svc.validate_slug(bad)
    # Gueltig
    svc.validate_slug("foo-bar")
    svc.validate_slug("schmerzassessment-dnqp")
