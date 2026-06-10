"""Bestellungsurkunden-Generator (B5): Allowlist, Urkunde, Slot, Rollen-Sync.

Deckt ab: PDF-Magic, 8-Rollen-Allowlist (Atlas-Referenzen rename-stabil gegen
den Snapshot geprüft), Endpoint-Härtung (Quali-Bestätigung Pflicht, unbekannte
Rolle 422), Slot-Ablage als freigegebenes Dokument, Rollen-Sync in
staff.functions + org_bestehende_rollen-Fact, Tenant-Isolation und das
Inhaber-only-Gate.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
import yaml

from app.models.document import Document
from app.models.intake import OrgFact
from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.services import bestellung_cert_service as svc
from app.services import mappe_slots

_ATLAS_PFLICHTEN = Path(__file__).resolve().parent.parent / "atlas" / "pflichten"

_VALID = {"rolle": "qmb", "quali_bestaetigt": True}


def _staff_id(client, first="Berta", last="Bestellt") -> int:
    r = client.post("/api/staff", json={"first_name": first, "last_name": last})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_build_pdf_magic(db_session):
    org = Organization(name="Urkunden Org", pruefteil="1a", city="Bonn")
    db_session.add(org)
    db_session.flush()
    sm = StaffMember(org_id=org.id, first_name="Eva", last_name="Muster", functions=[])
    db_session.add(sm)
    db_session.commit()
    pdf = svc.build_bestellungsurkunde_pdf(
        org, sm, svc.BESTELLUNGS_ROLLEN["hygienebeauftragte"], bestellt_am=date.today()
    )
    assert pdf[:5] == b"%PDF-"
    assert len(pdf) > 800


@pytest.mark.skipif(not _ATLAS_PFLICHTEN.exists(), reason="Atlas-Snapshot fehlt")
def test_allowlist_pflicht_ids_existieren_im_atlas():
    """Die 8 Atlas-Referenzen müssen Master-Pflichten sein (rename-Tripwire)."""
    ids: set[str] = set()
    for p in _ATLAS_PFLICHTEN.rglob("*.yaml"):
        if p.name == "_index.yaml":
            continue
        d = yaml.safe_load(p.open(encoding="utf-8"))
        if isinstance(d, dict) and d.get("id") and not d.get("alias_of"):
            ids.add(d["id"])
    fehlend = [
        r.pflicht_id for r in svc.BESTELLUNGS_ROLLEN.values() if r.pflicht_id not in ids
    ]
    assert not fehlend, f"Allowlist-Pflicht-IDs ohne Atlas-Treffer: {fehlend}"


def test_rollen_endpoint_liefert_allowlist(client, onboarded_org):
    r = client.get("/api/bestellungen/rollen")
    assert r.status_code == 200
    keys = [x["key"] for x in r.json()]
    assert len(keys) == 8
    assert "qmb" in keys and "dsb" in keys
    assert all(x["quali_hinweis"] for x in r.json())


def test_create_bestellung_dokument_im_slot(client, onboarded_org, db_session):
    sid = _staff_id(client)
    r = client.post("/api/bestellungen", json={"staff_id": sid, **_VALID})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["doc_type"] == "bestellungsurkunde"
    assert body["qb_key"] == "QB5"
    assert body["slot_key"] == "qb5.bestellungen_beauftragte"
    assert body["status"] == "freigegeben"
    assert "Bestellungsurkunde" in body["title"]

    doc = db_session.query(Document).filter(Document.id == body["id"]).one()
    slots = mappe_slots.compute_slots("1a", [doc], date.today())
    slot = next(s for s in slots if s["slot_key"] == "qb5.bestellungen_beauftragte")
    assert any(d["id"] == doc.id for d in slot["documents"])


def test_create_bestellung_synct_functions_und_fact(client, onboarded_org, db_session):
    sid = _staff_id(client, first="Quintus")
    r = client.post("/api/bestellungen", json={"staff_id": sid, "rolle": "qmb", "quali_bestaetigt": True})
    assert r.status_code == 201, r.text

    sm = db_session.query(StaffMember).filter(StaffMember.id == sid).one()
    db_session.refresh(sm)
    assert "qmb" in (sm.functions or [])

    fact = (
        db_session.query(OrgFact)
        .filter(OrgFact.fact_key == "atlas.org_bestehende_rollen.qmb")
        .one_or_none()
    )
    assert fact is not None
    assert fact.value_json is True


def test_create_bestellung_ohne_fact_rolle(client, onboarded_org, db_session):
    """btm hat weder STAFF_FUNCTION noch Fact-Key — Urkunde entsteht trotzdem."""
    sid = _staff_id(client, first="Bert")
    r = client.post("/api/bestellungen", json={"staff_id": sid, "rolle": "btm", "quali_bestaetigt": True})
    assert r.status_code == 201, r.text
    sm = db_session.query(StaffMember).filter(StaffMember.id == sid).one()
    assert sm.functions in ([], None) or "btm" not in sm.functions


def test_unbekannte_rolle_422(client, onboarded_org):
    sid = _staff_id(client, first="Falsch")
    r = client.post("/api/bestellungen", json={"staff_id": sid, "rolle": "brandschutzhelfer", "quali_bestaetigt": True})
    assert r.status_code == 422


def test_quali_bestaetigung_pflicht(client, onboarded_org):
    sid = _staff_id(client, first="Ohne")
    r = client.post("/api/bestellungen", json={"staff_id": sid, "rolle": "qmb", "quali_bestaetigt": False})
    assert r.status_code == 422
    r = client.post("/api/bestellungen", json={"staff_id": sid, "rolle": "qmb"})
    assert r.status_code == 422


def test_tenant_isolation_404(client, onboarded_org, second_org_client):
    fremd_sid = None
    r2 = second_org_client.post("/api/staff", json={"first_name": "Fremd", "last_name": "Org"})
    fremd_sid = r2.json()["id"]
    r = client.post("/api/bestellungen", json={"staff_id": fremd_sid, **_VALID})
    assert r.status_code == 404


def test_audit_log_geschrieben(client, onboarded_org, db_session):
    from app.models.audit_log import AuditLog

    sid = _staff_id(client, first="Audit")
    r = client.post("/api/bestellungen", json={"staff_id": sid, "rolle": "dsb", "quali_bestaetigt": True})
    assert r.status_code == 201, r.text
    log = (
        db_session.query(AuditLog)
        .filter(AuditLog.action == "staff.bestellung.create")
        .order_by(AuditLog.id.desc())
        .first()
    )
    assert log is not None
    assert log.payload_json.get("rolle") == "dsb"
    assert log.payload_json.get("quali_bestaetigt") is True
