"""Tests Fortbildungs-Zertifikate (POST /api/staff/{id}/certificate).

Deckt ab: Cert-PDF (%PDF), Document org-scoped mit korrektem qb_key/doc_type/slot,
Erscheinen im Mappe-Fortbildungsnachweis-Slot, Tenant-Isolation (fremde Org 404).
"""

from datetime import date

from app.models.document import Document
from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.services import fortbildung_cert_service as svc
from app.services import mappe_slots


def _make_staff(db_session, org_id, **kw):
    sm = StaffMember(
        org_id=org_id,
        first_name=kw.get("first_name", "Anna"),
        last_name=kw.get("last_name", "Beispiel"),
        functions=[],
        additional_qualifications=[],
        training_history=kw.get("training_history", []),
    )
    db_session.add(sm)
    db_session.commit()
    db_session.refresh(sm)
    return sm


def test_build_certificate_pdf_starts_with_pdf_magic(db_session):
    org = Organization(name="Pflegedienst Sonne GmbH", pruefteil="1a", city="Köln")
    db_session.add(org)
    db_session.flush()
    sm = _make_staff(db_session, org.id, first_name="Max", last_name="Mustermann")

    pdf = svc.build_certificate_pdf(
        org, sm, theme="Hygiene-Grundlagen", training_date=date(2026, 3, 1), hours=8,
    )
    assert pdf[:5] == b"%PDF-"
    assert len(pdf) > 800


def test_build_certificate_pdf_without_hours(db_session):
    org = Organization(name="X GmbH", pruefteil="1a")
    db_session.add(org)
    db_session.flush()
    sm = _make_staff(db_session, org.id)
    pdf = svc.build_certificate_pdf(org, sm, theme="Brandschutz", training_date=None, hours=None)
    assert pdf[:5] == b"%PDF-"


def test_endpoint_creates_document_in_mappe_slot(client, onboarded_org, db_session):
    # Mitarbeiter mit Fortbildungshistorie anlegen
    r = client.post("/api/staff", json={
        "first_name": "Petra", "last_name": "Klein",
        "training_history": [
            {"theme": "Sturzprophylaxe", "date": "2026-02-15", "hours": 4},
        ],
    })
    assert r.status_code == 201, r.text
    sid = r.json()["id"]

    # Zertifikat aus dem ersten Historie-Eintrag erzeugen
    resp = client.post(f"/api/staff/{sid}/certificate", json={
        "training_index": 0,
        "referent": "PDL M. Muster",
        "inhalte": "Sturzrisiken erkennen, Umgebungsanpassung, Dokumentation im Sturzprotokoll",
        "bestaetigung": True,
    })
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["doc_type"] == "fortbildungsnachweis"
    assert body["qb_key"] == "QB5"
    assert body["slot_key"] == "qb5.fortbildungsnachweise"
    assert body["status"] == "freigegeben"
    assert body["content_type"] == "application/pdf"
    assert body["valid_from"] == "2026-02-15"
    assert "Sturzprophylaxe" in body["title"]
    assert "Petra Klein" in body["title"]
    assert body["size_bytes"] > 0
    assert len(body["sha256"]) == 64

    # Document liegt org-scoped in der DB
    doc = db_session.query(Document).filter(Document.id == body["id"]).one()
    assert doc.qb_key == "QB5"
    assert doc.slot_key == "qb5.fortbildungsnachweise"
    assert doc.released_at is not None

    # Erscheint im Fortbildungsnachweis-Slot der Mappe (1a) als erfüllt
    docs = [doc]
    slots = mappe_slots.compute_slots("1a", docs, date.today())
    fb_slot = next(s for s in slots if s["slot_key"] == "qb5.fortbildungsnachweise")
    assert fb_slot["status"] in ("freigegeben", "laeuft_ab")
    assert any(d["id"] == doc.id for d in fb_slot["documents"])


def test_endpoint_with_explicit_body(client, onboarded_org):
    r = client.post("/api/staff", json={"first_name": "Tom", "last_name": "Test"})
    sid = r.json()["id"]
    resp = client.post(f"/api/staff/{sid}/certificate", json={
        "theme": "Notfallmanagement", "date": "2026-01-10", "hours": 6,
        "referent": "QMB T. Test",
        "inhalte": "Notfallkette, Erreichbarkeiten, Verhalten bei Zwischenfaellen",
        "bestaetigung": True,
    })
    assert resp.status_code == 201, resp.text
    assert "Notfallmanagement" in resp.json()["title"]


def test_endpoint_requires_theme(client, onboarded_org):
    r = client.post("/api/staff", json={"first_name": "Leer", "last_name": "Test"})
    sid = r.json()["id"]
    # Kein Thema und kein Index → 422 (Pflichtfelder vorhanden, Thema fehlt)
    resp = client.post(f"/api/staff/{sid}/certificate", json={
        "referent": "QMB T. Test",
        "inhalte": "Inhalte der dienstinternen Unterweisung",
        "bestaetigung": True,
    })
    assert resp.status_code == 422


def test_endpoint_invalid_training_index(client, onboarded_org):
    r = client.post("/api/staff", json={
        "first_name": "Idx", "last_name": "Test",
        "training_history": [{"theme": "A", "date": "2026-01-01"}],
    })
    sid = r.json()["id"]
    resp = client.post(f"/api/staff/{sid}/certificate", json={
        "training_index": 5,
        "referent": "QMB T. Test",
        "inhalte": "Inhalte der dienstinternen Unterweisung",
        "bestaetigung": True,
    })
    assert resp.status_code == 404


def test_tenant_isolation_foreign_staff_404(client, onboarded_org, second_org_client):
    # Mitarbeiter in Org 2 anlegen
    r2 = second_org_client.post("/api/staff", json={
        "first_name": "Fremd", "last_name": "Person",
        "training_history": [{"theme": "X", "date": "2026-01-01"}],
    })
    assert r2.status_code == 201
    foreign_sid = r2.json()["id"]

    # Org 1 versucht, Zertifikat für fremden Mitarbeiter zu erzeugen → 404
    resp = client.post(
        f"/api/staff/{foreign_sid}/certificate", json={
            "training_index": 0,
            "referent": "QMB T. Test",
            "inhalte": "Inhalte der dienstinternen Unterweisung",
            "bestaetigung": True,
        }
    )
    assert resp.status_code == 404


# ── A6-Härtung: Pflichtfelder gegen Ein-Klick-Schein-Compliance ────────────────

_VALID_BASE = {
    "theme": "Hygiene-Unterweisung",
    "date": "2026-05-02",
    "inhalte": "Haendehygiene nach WHO-5, PSA-Nutzung, Flaechendesinfektion",
    "referent": "Hygienebeauftragte H. Beispiel",
    "bestaetigung": True,
}


def _staff_id(client) -> int:
    r = client.post("/api/staff", json={"first_name": "Haert", "last_name": "Ung"})
    return r.json()["id"]


def test_endpoint_requires_referent(client, onboarded_org):
    sid = _staff_id(client)
    payload = {k: v for k, v in _VALID_BASE.items() if k != "referent"}
    resp = client.post(f"/api/staff/{sid}/certificate", json=payload)
    assert resp.status_code == 422


def test_endpoint_requires_inhalte(client, onboarded_org):
    sid = _staff_id(client)
    payload = {k: v for k, v in _VALID_BASE.items() if k != "inhalte"}
    resp = client.post(f"/api/staff/{sid}/certificate", json=payload)
    assert resp.status_code == 422


def test_endpoint_requires_aktive_bestaetigung(client, onboarded_org):
    sid = _staff_id(client)
    payload = dict(_VALID_BASE, bestaetigung=False)
    resp = client.post(f"/api/staff/{sid}/certificate", json=payload)
    assert resp.status_code == 422


def test_endpoint_blank_referent_rejected(client, onboarded_org):
    sid = _staff_id(client)
    payload = dict(_VALID_BASE, referent="   ")
    resp = client.post(f"/api/staff/{sid}/certificate", json=payload)
    assert resp.status_code == 422


def test_audit_log_traegt_referent_und_bestaetigung(client, onboarded_org, db_session):
    from app.models.audit_log import AuditLog

    sid = _staff_id(client)
    resp = client.post(f"/api/staff/{sid}/certificate", json=dict(_VALID_BASE))
    assert resp.status_code == 201, resp.text
    log = (
        db_session.query(AuditLog)
        .filter(AuditLog.action == "staff.certificate.create")
        .order_by(AuditLog.id.desc())
        .first()
    )
    assert log is not None
    assert log.payload_json.get("referent") == "Hygienebeauftragte H. Beispiel"
    assert log.payload_json.get("durchfuehrung_bestaetigt") is True
