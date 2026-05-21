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
