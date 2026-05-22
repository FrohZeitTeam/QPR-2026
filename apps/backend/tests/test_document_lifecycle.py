"""Tests Phase 2: Dokument-Lebenszyklus, Versionsketten, Reminder."""

import io
from datetime import date, datetime, timedelta


def _upload(client, *, title="Doc", doc_type="hygieneplan", slot_key="qb5.hygieneplan"):
    pdf = b"%PDF-1.4\n%%EOF\n"
    return client.post(
        "/api/documents",
        files={"file": (f"{title}.pdf", io.BytesIO(pdf), "application/pdf")},
        data={"title": title, "doc_type": doc_type, "slot_key": slot_key},
    )


# ── Status-Workflow ───────────────────────────────────────────────────────────

def test_upload_starts_as_entwurf(client, onboarded_org):
    d = _upload(client).json()
    assert d["status"] == "entwurf"
    assert d["is_released"] is False
    assert d["version"] == 1


def test_submit_release_flow(client, onboarded_org):
    d = _upload(client).json()
    assert client.post(f"/api/documents/{d['id']}/submit").json()["status"] == "in_pruefung"
    rel = client.post(f"/api/documents/{d['id']}/release", json={}).json()
    assert rel["status"] == "freigegeben"
    assert rel["is_released"] is True
    assert rel["released_at"] is not None
    assert rel["review_date"] is not None  # default = valid_from + 3 Jahre


def test_release_direct_from_entwurf_for_approver(client, onboarded_org):
    # Inhaber/QMB dürfen direkt aus 'entwurf' freigeben (optionaler Vier-Augen-
    # Schritt 'einreichen' entfällt für kleine Dienste). onboarded_org = Inhaber.
    d = _upload(client).json()
    r = client.post(f"/api/documents/{d['id']}/release", json={})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "freigegeben"

    # Aus einem ungültigen Status (z. B. bereits freigegeben) bleibt es 409.
    assert client.post(f"/api/documents/{d['id']}/release", json={}).status_code == 409


def test_reject_returns_to_entwurf(client, onboarded_org):
    d = _upload(client).json()
    client.post(f"/api/documents/{d['id']}/submit")
    r = client.post(f"/api/documents/{d['id']}/reject", json={"reason": "Bitte ergänzen"})
    assert r.status_code == 200
    assert r.json()["status"] == "entwurf"


def test_reject_requires_reason(client, onboarded_org):
    d = _upload(client).json()
    client.post(f"/api/documents/{d['id']}/submit")
    assert client.post(f"/api/documents/{d['id']}/reject", json={"reason": "  "}).status_code == 422


def test_generated_doc_loses_entwurf_prefix_on_release(client, onboarded_org):
    d = client.post("/api/generator/generate", json={"template_id": "hygieneplan"}).json()
    assert d["title"].startswith("[ENTWURF]")
    client.post(f"/api/documents/{d['id']}/submit")
    rel = client.post(f"/api/documents/{d['id']}/release", json={}).json()
    assert not rel["title"].startswith("[ENTWURF]")


# ── Content-Freeze ─────────────────────────────────────────────────────────────

def test_content_frozen_after_submit(client, onboarded_org):
    d = _upload(client).json()
    client.post(f"/api/documents/{d['id']}/submit")
    # Titel ändern nach submit → 409
    r = client.patch(f"/api/documents/{d['id']}", json={"title": "Neu"})
    assert r.status_code == 409


def test_metadata_editable_after_submit(client, onboarded_org):
    d = _upload(client).json()
    client.post(f"/api/documents/{d['id']}/submit")
    # slot_key (Metadaten, kein Inhalt) bleibt änderbar
    r = client.patch(f"/api/documents/{d['id']}", json={"slot_key": "qb5.desinfektionsplan"})
    assert r.status_code == 200


def test_patch_invalid_bound_template_422(client, onboarded_org):
    d = _upload(client).json()
    r = client.patch(f"/api/documents/{d['id']}", json={"bound_template_id": "gibts_nicht"})
    assert r.status_code == 422


# ── Versionsketten / Supersede ──────────────────────────────────────────────────

def test_new_version_and_supersede(client, onboarded_org):
    d = _upload(client, title="V1").json()
    client.post(f"/api/documents/{d['id']}/submit")
    client.post(f"/api/documents/{d['id']}/release", json={})
    # neue Version
    nv = client.post(f"/api/documents/{d['id']}/new-version", json={"change_note": "Update"})
    assert nv.status_code == 201, nv.text
    child = nv.json()
    assert child["version"] == 2
    assert child["status"] == "entwurf"
    assert child["document_group_id"] == d["id"]
    # Liste zeigt nur die aktuelle (höchste) Version je Group
    docs = client.get("/api/documents").json()
    ids = [x["id"] for x in docs]
    assert child["id"] in ids and d["id"] not in ids
    # Version-Historie zeigt beide
    versions = client.get(f"/api/documents/{child['id']}/versions").json()
    assert {v["version"] for v in versions} == {1, 2}
    # release der neuen Version → Parent wird archiviert
    client.post(f"/api/documents/{child['id']}/submit")
    client.post(f"/api/documents/{child['id']}/release", json={})
    versions = client.get(f"/api/documents/{child['id']}/versions").json()
    parent = next(v for v in versions if v["version"] == 1)
    assert parent["status"] == "archiviert"


def test_new_version_requires_released(client, onboarded_org):
    d = _upload(client).json()  # entwurf
    assert client.post(f"/api/documents/{d['id']}/new-version", json={}).status_code == 409


# ── Reminder / Auto-Ablauf ──────────────────────────────────────────────────────

def test_expiry_auto_sets_abgelaufen(db_session, onboarded_org):
    from app.repositories import document_repository
    from app.services import expiry_reminder_service
    org_id = onboarded_org["org_id"]
    # Konsistente UTC-Basis (run_expiry vergleicht gegen utcnow().date(); ohne das
    # könnte um die UTC-Mitternacht local-date vs. utc-date um 1 Tag abweichen).
    now = datetime.utcnow()
    today = now.date()
    doc = document_repository.create(
        db_session, org_id=org_id, qb_key="QB5", doc_type="hygieneplan",
        title="Alt", original_filename="alt.pdf", storage_key="x/y",
        content_type="application/pdf", size_bytes=1, sha256="0" * 64,
        valid_from=today - timedelta(days=400),
        valid_until=today - timedelta(days=2),
        uploaded_by_user_id=None, status="freigegeben",
        released_at=now,
    )
    res = expiry_reminder_service.run_expiry(db_session, now=now)
    assert res["expired"] >= 1
    db_session.refresh(doc)
    assert doc.status == "abgelaufen"
