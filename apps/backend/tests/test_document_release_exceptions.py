"""Tests Issue #219: spezifische Exception-Klassen in document_lifecycle.release.

Vor dem Fix fing `release` jeden Render-Fehler mit `except Exception` ab und
warf pauschal 503. Jetzt:
  - HTTPException  -> re-raise unverändert
  - FileNotFoundError -> 503 + Audit
  - OSError -> 503 + Audit
  - IntegrityError -> 409 + Audit
  - sonst -> 500 + Audit (kein silent swallow)

Bei jedem Fehlerpfad MUSS ein audit_logs-Eintrag 'doc.release_failed' geschrieben
werden, beim Erfolg 'document.release'.

Die Tests umgehen WeasyPrint absichtlich: sie laden ein PDF hoch und setzen
anschließend `generator_template_id` direkt am DB-Objekt, damit der Re-Render-
Pfad in `release()` durchlaufen wird — ohne dass die echte Engine läuft.
"""

from __future__ import annotations

import io

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.models.audit_log import AuditLog
from app.models.document import Document


def _upload_and_make_generated(client, db_session) -> dict:
    """Lädt ein PDF hoch und markiert es als 'generiert' (generator_template_id),
    damit der Re-Render-Zweig in release() greift — ohne echte WeasyPrint-
    Abhängigkeit."""
    pdf = b"%PDF-1.4\n%%EOF\n"
    r = client.post(
        "/api/documents",
        files={"file": ("doc.pdf", io.BytesIO(pdf), "application/pdf")},
        data={"title": "Test", "doc_type": "hygieneplan", "slot_key": "qb5.hygieneplan"},
    )
    assert r.status_code in (200, 201), r.text
    d = r.json()

    # Direkt am ORM-Objekt: generator_template_id setzen.
    doc = db_session.query(Document).filter(Document.id == d["id"]).first()
    doc.generator_template_id = "hygieneplan"
    doc.generator_context = {}
    db_session.commit()
    return d


def _last_audit(db_session, action: str) -> AuditLog | None:
    return (
        db_session.query(AuditLog)
        .filter(AuditLog.action == action)
        .order_by(AuditLog.id.desc())
        .first()
    )


# ── HTTPException: re-raise unverändert ─────────────────────────────────────

def test_release_http_exception_is_reraised_with_audit(
    client, onboarded_org, db_session, monkeypatch
):
    """HTTPException aus render_pdf (z. B. 503 'WeasyPrint fehlt') wird 1:1
    durchgereicht; Audit 'doc.release_failed' wird geschrieben."""
    d = _upload_and_make_generated(client, db_session)

    from app.services import document_generator

    def _boom(*a, **kw):
        raise HTTPException(status_code=503, detail="Render-Engine nicht verfügbar")

    monkeypatch.setattr(document_generator, "render_pdf", _boom)

    r = client.post(f"/api/documents/{d['id']}/release", json={})
    assert r.status_code == 503
    assert "Render-Engine" in r.json()["detail"]

    audit = _last_audit(db_session, "doc.release_failed")
    assert audit is not None
    assert audit.payload_json["reason"] == "render_http_exception"
    assert audit.entity_id == d["id"]


# ── FileNotFoundError: 503 ──────────────────────────────────────────────────

def test_release_file_not_found_returns_503_with_audit(
    client, onboarded_org, db_session, monkeypatch
):
    d = _upload_and_make_generated(client, db_session)

    from app.services import document_generator

    def _boom(*a, **kw):
        raise FileNotFoundError("template-asset weg")

    monkeypatch.setattr(document_generator, "render_pdf", _boom)

    r = client.post(f"/api/documents/{d['id']}/release", json={})
    assert r.status_code == 503
    assert "auffindbar" in r.json()["detail"].lower()

    audit = _last_audit(db_session, "doc.release_failed")
    assert audit is not None
    assert audit.payload_json["reason"] == "file_not_found"
    assert "template-asset" in audit.payload_json["detail"]


# ── OSError (Disk-Full o. Ä.): 503 ──────────────────────────────────────────

def test_release_os_error_returns_503_with_audit(
    client, onboarded_org, db_session, monkeypatch
):
    d = _upload_and_make_generated(client, db_session)

    from app.services import document_generator

    def _boom(*a, **kw):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(document_generator, "render_pdf", _boom)

    r = client.post(f"/api/documents/{d['id']}/release", json={})
    assert r.status_code == 503
    body = r.json()
    assert "Freigabe fehlgeschlagen" in body["detail"]

    audit = _last_audit(db_session, "doc.release_failed")
    assert audit is not None
    assert audit.payload_json["reason"] == "oserror"
    assert "space" in audit.payload_json["detail"].lower()


# ── IntegrityError: 409 ─────────────────────────────────────────────────────

def test_release_integrity_error_returns_409_with_audit(
    client, onboarded_org, db_session, monkeypatch
):
    """IntegrityError (z. B. UNIQUE-Verletzung beim Speichern des neuen
    Storage-Keys) muss 409 ergeben, nicht 503."""
    d = _upload_and_make_generated(client, db_session)

    # render_pdf liefert valide Bytes, document_storage.save wirft IntegrityError.
    from app.services import document_generator, document_storage

    monkeypatch.setattr(document_generator, "render_pdf", lambda *a, **kw: b"%PDF-1.4\n%%EOF\n")

    def _boom(*a, **kw):
        raise IntegrityError("INSERT ...", {}, Exception("UNIQUE constraint failed"))

    monkeypatch.setattr(document_storage, "save", _boom)

    r = client.post(f"/api/documents/{d['id']}/release", json={})
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert "Datenkonflikt" in detail or "Constraint" in detail

    audit = _last_audit(db_session, "doc.release_failed")
    assert audit is not None
    assert audit.payload_json["reason"] == "integrity_error"


# ── Generischer Fehler: 500 (KEIN silent swallow) ───────────────────────────

def test_release_unexpected_error_returns_500_with_audit(
    client, onboarded_org, db_session, monkeypatch
):
    """RuntimeError aus WeasyPrint-Interna soll als 500 + Audit landen,
    NICHT geschluckt werden (sonst wäre Status freigegeben, Datei alt)."""
    d = _upload_and_make_generated(client, db_session)

    from app.services import document_generator

    class WeasyInternalError(RuntimeError):
        pass

    def _boom(*a, **kw):
        raise WeasyInternalError("kaputte Schrift")

    monkeypatch.setattr(document_generator, "render_pdf", _boom)

    r = client.post(f"/api/documents/{d['id']}/release", json={})
    assert r.status_code == 500
    assert "Render-Fehler" in r.json()["detail"]

    audit = _last_audit(db_session, "doc.release_failed")
    assert audit is not None
    assert audit.payload_json["reason"] == "render_error"
    assert "WeasyInternalError" in audit.payload_json["detail"]
    assert "kaputte Schrift" in audit.payload_json["detail"]


# ── Erfolgspfad: Audit 'document.release' wird geschrieben ──────────────────

def test_release_success_writes_release_audit(
    client, onboarded_org, db_session, monkeypatch
):
    """Smoke-Test: auch im Erfolgsfall MUSS ein Audit-Eintrag landen.
    Wir mocken render_pdf, damit kein WeasyPrint nötig ist."""
    d = _upload_and_make_generated(client, db_session)

    from app.services import document_generator

    monkeypatch.setattr(document_generator, "render_pdf", lambda *a, **kw: b"%PDF-1.4\n%%EOF\n")

    r = client.post(f"/api/documents/{d['id']}/release", json={})
    assert r.status_code == 200, r.text

    audit = _last_audit(db_session, "document.release")
    assert audit is not None
    assert audit.entity_id == d["id"]
    assert audit.payload_json["status"] == "freigegeben"


# ── Rollback-Garantie: nach Fehler ist Doc-Status unverändert ───────────────

def test_release_failure_rolls_back_status(
    client, onboarded_org, db_session, monkeypatch
):
    """Wenn der Re-Render scheitert, darf der Doc-Status NICHT auf
    'freigegeben' stehenbleiben (Rollback-Garantie)."""
    d = _upload_and_make_generated(client, db_session)

    from app.services import document_generator

    def _boom(*a, **kw):
        raise RuntimeError("render kaputt")

    monkeypatch.setattr(document_generator, "render_pdf", _boom)

    r = client.post(f"/api/documents/{d['id']}/release", json={})
    assert r.status_code == 500

    # Doc-Status via API zurücklesen — darf NICHT freigegeben sein.
    doc_after = client.get(f"/api/documents/{d['id']}").json()
    assert doc_after["status"] != "freigegeben"
