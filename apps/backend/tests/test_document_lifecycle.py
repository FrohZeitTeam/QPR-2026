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


# ── Issue #219: Render-Fehler bei release darf NICHT silent freigeben ──────

def test_release_render_oserror_does_not_release(client, onboarded_org, db_session, monkeypatch):
    """Wenn das Re-Render eines generierten Dokuments bei release() mit OSError
    (Disk-Full, fehlende WeasyPrint-Libs) scheitert, darf das Dokument NICHT
    auf 'freigegeben' commited werden — sonst sieht der MD-Prüfer ein altes
    Entwurfs-PDF unter einem 'freigegeben'-Status. Stattdessen 503 + Audit.
    """
    from app.models.audit_log import AuditLog

    # Erste Generierung darf NICHT scheitern — wir patchen das Re-Render
    # erst NACH dem initialen Erzeugen.
    monkeypatch.setattr(
        "app.services.document_generator.render_pdf",
        lambda *a, **k: b"%PDF-1.4\n%%EOF\n",
    )
    d = client.post("/api/generator/generate", json={"template_id": "hygieneplan"}).json()
    assert d["status"] == "entwurf"

    # Jetzt das vom release() benutzte render_pdf-Symbol scheitern lassen.
    def _boom(*a, **k):
        raise OSError("Disk full")

    monkeypatch.setattr(
        "app.services.document_generator.render_pdf", _boom,
    )

    r = client.post(f"/api/documents/{d['id']}/release", json={})
    # Klare Fehlermeldung (nicht silent als 200 maskiert).
    assert r.status_code == 503, r.text

    # DB-Status darf NICHT 'freigegeben' sein.
    fresh = client.get(f"/api/documents/{d['id']}").json()
    assert fresh["status"] != "freigegeben"
    assert fresh["is_released"] is False
    # Titel-Präfix darf nicht entfernt worden sein.
    assert fresh["title"].startswith("[ENTWURF]")

    # Audit-Eintrag 'doc.release_failed' muss existieren.
    entries = (
        db_session.query(AuditLog)
        .filter(AuditLog.action == "doc.release_failed",
                AuditLog.entity_id == d["id"])
        .all()
    )
    assert len(entries) == 1, "Audit-Eintrag 'doc.release_failed' fehlt"
    assert entries[0].payload_json.get("reason") == "oserror"


def test_release_render_unexpected_exception_does_not_release(client, onboarded_org, db_session, monkeypatch):
    """Auch generische WeasyPrint-Renderfehler (RuntimeError o.ä.) dürfen das
    Dokument nicht stillschweigend freigeben."""
    from app.models.audit_log import AuditLog

    monkeypatch.setattr(
        "app.services.document_generator.render_pdf",
        lambda *a, **k: b"%PDF-1.4\n%%EOF\n",
    )
    d = client.post("/api/generator/generate", json={"template_id": "hygieneplan"}).json()

    def _boom(*a, **k):
        raise RuntimeError("weasyprint internal failure")

    monkeypatch.setattr("app.services.document_generator.render_pdf", _boom)

    r = client.post(f"/api/documents/{d['id']}/release", json={})
    # Issue #219: unbekannte/generische Fehler -> 500 (nicht mehr pauschal 503,
    # damit Monitoring/Alerts „echte" Bugs von „Service nicht verfügbar"-Lagen
    # unterscheiden können). Audit + Rollback bleiben unverändert.
    assert r.status_code == 500, r.text

    fresh = client.get(f"/api/documents/{d['id']}").json()
    assert fresh["status"] != "freigegeben"

    entries = (
        db_session.query(AuditLog)
        .filter(AuditLog.action == "doc.release_failed",
                AuditLog.entity_id == d["id"])
        .all()
    )
    assert len(entries) == 1
    assert entries[0].payload_json.get("reason") == "render_error"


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
