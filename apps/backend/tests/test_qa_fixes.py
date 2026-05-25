"""Regressionstests für die im QA-Orchester gefundenen und behobenen Bugs.

Deckt ab:
  - BUG-02: abgeschlossenes Assessment ist nicht mehr beantwortbar (422)
  - BUG-01: Evidence nur an Antworten DES Pfad-Assessments (404 sonst)
  - BUG-03: Antwort nur auf Items der Katalogversion des Assessments (404 sonst)
  - BUG-05: Upload mit ungültigem doc_type → 422 (statt 500)
  - BUG-13: responsible_user_id muss zur eigenen Org gehören (404 sonst)
"""

from __future__ import annotations

import io

import pytest

from seed.seed_checklists import seed_from_files


@pytest.fixture()
def seeded_client(client, db_session, onboarded_org):
    seed_from_files(db_session)
    return client


def _first_item_id(client) -> int:
    body = client.get("/api/catalog/active").json()
    return body["aspects"][0]["items"][0]["id"]


def _new_assessment(client) -> int:
    return client.post("/api/readiness/assessments", json={"title": "T"}).json()["id"]


# ─── BUG-02 ──────────────────────────────────────────────────────────────────


def test_completed_assessment_not_answerable(seeded_client):
    aid = _new_assessment(seeded_client)
    item_id = _first_item_id(seeded_client)
    assert (
        seeded_client.put(
            f"/api/readiness/assessments/{aid}/answers/{item_id}",
            json={"status": "erfuellt"},
        ).status_code
        == 200
    )
    assert seeded_client.post(f"/api/readiness/assessments/{aid}/complete").status_code == 200
    # Nach Abschluss: kein weiteres Beantworten
    resp = seeded_client.put(
        f"/api/readiness/assessments/{aid}/answers/{item_id}",
        json={"status": "offen"},
    )
    assert resp.status_code == 422, resp.text


# ─── BUG-01 ──────────────────────────────────────────────────────────────────


def test_evidence_only_for_path_assessment(seeded_client):
    item_id = _first_item_id(seeded_client)
    aid1 = _new_assessment(seeded_client)
    aid2 = _new_assessment(seeded_client)
    answer = seeded_client.put(
        f"/api/readiness/assessments/{aid1}/answers/{item_id}",
        json={"status": "teilweise"},
    ).json()
    # answer gehört zu aid1 — über aid2 darf sie nicht adressierbar sein
    resp = seeded_client.post(
        f"/api/readiness/assessments/{aid2}/answers/{answer['id']}/evidence",
        json={"document_id": 1},
    )
    assert resp.status_code == 404, resp.text


# ─── BUG-03 ──────────────────────────────────────────────────────────────────


def test_answer_rejects_item_from_other_version(seeded_client, db_session):
    """Org A ist 1a; ein 1b-Item darf nicht beantwortbar sein."""
    from app.models.checklist import ChecklistAspect, ChecklistItem, ChecklistVersion

    v1b = (
        db_session.query(ChecklistVersion)
        .filter(ChecklistVersion.pruefteil == "1b")
        .first()
    )
    assert v1b is not None, "1b-Katalog sollte geseedet sein"
    foreign_item = (
        db_session.query(ChecklistItem)
        .join(ChecklistAspect, ChecklistItem.aspect_id == ChecklistAspect.id)
        .filter(ChecklistAspect.version_id == v1b.id)
        .first()
    )
    aid = _new_assessment(seeded_client)  # 1a-Assessment
    resp = seeded_client.put(
        f"/api/readiness/assessments/{aid}/answers/{foreign_item.id}",
        json={"status": "erfuellt"},
    )
    assert resp.status_code == 404, resp.text


# ─── BUG-05 ──────────────────────────────────────────────────────────────────


def test_upload_invalid_doc_type_is_422(seeded_client):
    files = {"file": ("x.txt", io.BytesIO(b"hallo"), "text/plain")}
    resp = seeded_client.post(
        "/api/documents",
        data={"title": "X", "doc_type": "kein_gueltiger_typ"},
        files=files,
    )
    assert resp.status_code == 422, resp.text


def test_upload_invalid_qb_key_is_422(seeded_client):
    files = {"file": ("x.txt", io.BytesIO(b"hallo"), "text/plain")}
    resp = seeded_client.post(
        "/api/documents",
        data={"title": "X", "doc_type": "qm_handbuch", "qb_key": "QB9"},
        files=files,
    )
    assert resp.status_code == 422, resp.text


# ─── BUG-13 ──────────────────────────────────────────────────────────────────


def test_event_action_responsible_user_must_be_same_org(
    seeded_client, second_org_client, db_session
):
    from app.models.user import User

    org_a_user_id = seeded_client.get("/auth/me").json()["id"]
    foreign_user = (
        db_session.query(User).filter(User.org_id != 0, User.id != org_a_user_id).first()
    )
    assert foreign_user is not None, "Zweiter User (Org B) sollte existieren"

    event = seeded_client.post(
        "/api/events",
        json={
            "event_type": "sturz",
            "severity": "mittel",
            "occurred_at": "2026-05-20T10:00:00",
            "title": "T",
            "description": "D",
        },
    ).json()
    resp = seeded_client.post(
        f"/api/events/{event['id']}/actions",
        json={"action_text": "Maßnahme", "responsible_user_id": foreign_user.id},
    )
    assert resp.status_code == 404, resp.text


# ─── K-1: QMB darf keinen Inhaber einladen (Rechte-Eskalation) ───────────────


def test_qmb_cannot_invite_inhaber(client, onboarded_org):
    # Als Inhaber einen QMB anlegen
    r = client.post(
        "/api/org/members/invite",
        json={
            "email": "qmb@demo.de",
            "password": "verysecret123",
            "first_name": "Q",
            "last_name": "MB",
            "role": "qmb",
        },
    )
    assert r.status_code == 201, r.text

    # Als QMB einloggen (eigener Client/Cookie-Jar, gleiche DB)
    from fastapi.testclient import TestClient
    from app.main import app

    qmb = TestClient(app)
    assert qmb.post("/auth/login", json={"email": "qmb@demo.de", "password": "verysecret123"}).status_code == 200

    # QMB versucht, einen Inhaber einzuladen → 403
    resp = qmb.post(
        "/api/org/members/invite",
        json={
            "email": "boss@demo.de",
            "password": "verysecret123",
            "first_name": "B",
            "last_name": "Oss",
            "role": "inhaber",
        },
    )
    assert resp.status_code == 403, resp.text
    # QMB darf aber eine Pflegekraft einladen
    ok = qmb.post(
        "/api/org/members/invite",
        json={
            "email": "pk@demo.de",
            "password": "verysecret123",
            "first_name": "P",
            "last_name": "K",
            "role": "pflegekraft",
        },
    )
    assert ok.status_code == 201, ok.text


# ─── K-2: Onboarding mit global vergebener E-Mail → 409 (keine Ghost-Org) ────


def test_onboard_duplicate_global_email_conflicts(client):
    payload = {
        "org_name": "Erste Org",
        "pruefteil": "1a",
        "email": "dup@test.de",
        "password": "verysecret123",
        "first_name": "A",
        "last_name": "B",
        "agb_accepted": True,
        "avv_accepted": True,
    }
    assert client.post("/api/org/onboard", json=payload).status_code == 201
    # zweite Org mit gleicher E-Mail → 409
    payload2 = {**payload, "org_name": "Zweite Org", "pruefteil": "1b"}
    resp = client.post("/api/org/onboard", json=payload2)
    assert resp.status_code == 409, resp.text


# ─── H-1: Evidence an abgeschlossenem Assessment nicht änderbar ──────────────


def test_evidence_blocked_on_completed_assessment(seeded_client):
    aid = _new_assessment(seeded_client)
    item_id = _first_item_id(seeded_client)
    seeded_client.put(
        f"/api/readiness/assessments/{aid}/answers/{item_id}",
        json={"status": "erfuellt"},
    )
    answer_id = seeded_client.get(f"/api/readiness/assessments/{aid}").json()["answers"][0]["id"]
    assert seeded_client.post(f"/api/readiness/assessments/{aid}/complete").status_code == 200
    resp = seeded_client.post(
        f"/api/readiness/assessments/{aid}/answers/{answer_id}/evidence",
        json={"document_id": 1},
    )
    assert resp.status_code == 422, resp.text


# ─── M-1/M-2/M-3: Eingabevalidierung ─────────────────────────────────────────


def test_event_future_date_rejected(seeded_client):
    resp = seeded_client.post(
        "/api/events",
        json={
            "event_type": "sturz",
            "severity": "mittel",
            "occurred_at": "2099-01-01T10:00:00",
            "title": "T",
            "description": "D",
        },
    )
    assert resp.status_code == 422, resp.text


def test_event_title_too_long_rejected(seeded_client):
    resp = seeded_client.post(
        "/api/events",
        json={
            "event_type": "sturz",
            "severity": "mittel",
            "occurred_at": "2026-05-20T10:00:00",
            "title": "A" * 5000,
            "description": "D",
        },
    )
    assert resp.status_code == 422, resp.text


def test_document_valid_until_before_valid_from_rejected(seeded_client):
    files = {"file": ("x.txt", io.BytesIO(b"hi"), "text/plain")}
    resp = seeded_client.post(
        "/api/documents",
        data={
            "title": "X",
            "doc_type": "qm_handbuch",
            "valid_from": "2026-12-01",
            "valid_until": "2026-01-01",
        },
        files=files,
    )
    assert resp.status_code == 422, resp.text


# ─── DSGVO H-3: Klarnamen als sample_person_ref ablehnen ─────────────────────


def test_event_sample_person_ref_rejects_clear_name(seeded_client):
    base = {
        "event_type": "sturz",
        "severity": "mittel",
        "occurred_at": "2026-05-20T10:00:00",
        "title": "T",
        "description": "D",
    }
    # Klarname → 422
    bad = seeded_client.post("/api/events", json={**base, "sample_person_ref": "Maria Müller"})
    assert bad.status_code == 422, bad.text
    # Pseudonym → 201
    ok = seeded_client.post("/api/events", json={**base, "sample_person_ref": "Person 3"})
    assert ok.status_code == 201, ok.text


# ─── DSGVO K-4: Soft-Delete entfernt physische Datei (Art. 17) ───────────────


def test_delete_document_removes_physical_file(seeded_client, db_session):
    from app.models.document import Document
    from app.services import document_storage

    files = {"file": ("x.txt", io.BytesIO(b"inhalt"), "text/plain")}
    doc_id = seeded_client.post(
        "/api/documents", data={"title": "X", "doc_type": "qm_handbuch"}, files=files
    ).json()["id"]

    storage_key = db_session.query(Document).get(doc_id).storage_key
    path = document_storage._base_dir() / storage_key
    assert path.exists(), "Datei sollte nach Upload existieren"

    assert seeded_client.delete(f"/api/documents/{doc_id}").status_code == 204
    assert not path.exists(), "Datei muss nach Löschung physisch entfernt sein"
