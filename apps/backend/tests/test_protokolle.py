"""Protokoll-Generator: Team-Protokolle + Schulungs-Flow (Protokoll/Certs/Tracker).

Deckt ab: PDF-Magic beider Builder, Slot-Ablage, Schulungs-Flow erzeugt
Zertifikate über den gehärteten A6-Pfad + training_history + Tracker-Einträge,
Bestätigungs-/Extern-Sperren (422), gueltig_bis-Kopplung an tracker_typ,
Tenant-Isolation über fremde Teilnehmer-IDs und Audit-Logging.
"""
from __future__ import annotations

from datetime import date, timedelta

from app.models.document import Document
from app.models.mitarbeiter_weiterbildung import MitarbeiterWeiterbildung
from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.services import mappe_slots
from app.services import protokoll_service as svc


def _staff(client, first, last="Team") -> int:
    r = client.post("/api/staff", json={"first_name": first, "last_name": last})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _schulung_payload(ids, **over):
    base = {
        "thema": "Hygiene-Unterweisung Frühjahr",
        "datum": date.today().isoformat(),
        "referent": "Hygienebeauftragte H. Beispiel",
        "inhalte": "Händehygiene nach WHO-5, PSA-Nutzung, Flächendesinfektion",
        "ue": 2,
        "teilnehmer_ids": ids,
        "zertifikate_erstellen": True,
        "bestaetigung": True,
    }
    base.update(over)
    return base


def test_build_pdfs_magic(db_session):
    org = Organization(name="Proto Org", pruefteil="1a", city="Essen")
    db_session.add(org)
    db_session.flush()
    sm = StaffMember(org_id=org.id, first_name="Eva", last_name="Muster", functions=["qmb"])
    db_session.add(sm)
    db_session.commit()

    team = svc.build_team_protokoll_pdf(
        org, titel="Teamsitzung Juni", datum=date.today(), leitung="PDL M. Muster",
        teilnehmer=[sm], themen="Dienstplan\nNeue QPR ab 1.7.", beschluesse="Fortbildung planen",
    )
    assert team[:5] == b"%PDF-"

    schulung = svc.build_schulungs_protokoll_pdf(
        org, thema="Hygiene", datum=date.today(), referent="H. Beispiel",
        inhalte="Händehygiene, PSA", ue=2, teilnehmer=[sm] * 30,  # Seitenumbruch
    )
    assert schulung[:5] == b"%PDF-"
    assert len(schulung) > 1500


def test_team_protokoll_landet_im_audit_slot(client, onboarded_org, db_session):
    a, b = _staff(client, "Anna"), _staff(client, "Ben")
    r = client.post("/api/protokolle/team", json={
        "titel": "Teamsitzung Juni",
        "datum": date.today().isoformat(),
        "leitung": "PDL M. Muster",
        "teilnehmer_ids": [a, b],
        "themen": "Dienstplanung, neue QPR ab 1.7., offene Maßnahmen",
        "beschluesse": "Hygiene-Auffrischung im Juli",
    })
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["doc_type"] == "protokoll"
    assert body["slot_key"] == "qb5.audit_protokolle"
    assert body["status"] == "freigegeben"

    doc = db_session.query(Document).filter(Document.id == body["id"]).one()
    slots = mappe_slots.compute_slots("1a", [doc], date.today())
    slot = next(s for s in slots if s["slot_key"] == "qb5.audit_protokolle")
    assert any(d["id"] == doc.id for d in slot["documents"])


def test_schulung_erzeugt_protokoll_zertifikate_und_history(client, onboarded_org, db_session):
    a, b = _staff(client, "Carla"), _staff(client, "Duc")
    r = client.post("/api/protokolle/schulung", json=_schulung_payload([a, b]))
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["protokoll"]["slot_key"] == "qb5.fortbildungsnachweise"
    assert body["protokoll"]["doc_type"] == "protokoll"
    assert len(body["zertifikate"]) == 2
    assert all(z["doc_type"] == "fortbildungsnachweis" for z in body["zertifikate"])
    assert body["tracker_ids"] == []

    sm = db_session.query(StaffMember).filter(StaffMember.id == a).one()
    db_session.refresh(sm)
    assert any(t.get("theme") == "Hygiene-Unterweisung Frühjahr" for t in sm.training_history)


def test_schulung_mit_tracker_eintraegen(client, onboarded_org, db_session):
    a = _staff(client, "Emil")
    gueltig = (date.today() + timedelta(days=365)).isoformat()
    r = client.post("/api/protokolle/schulung", json=_schulung_payload(
        [a], tracker_typ="hygiene", gueltig_bis=gueltig, zertifikate_erstellen=False,
    ))
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["zertifikate"] == []
    assert len(body["tracker_ids"]) == 1

    wb = db_session.query(MitarbeiterWeiterbildung).filter(
        MitarbeiterWeiterbildung.id == body["tracker_ids"][0]
    ).one()
    assert wb.mitarbeiter_id == a
    assert wb.weiterbildungs_typ == "hygiene"
    assert "Interne Schulung" in (wb.notiz or "")


def test_schulung_braucht_bestaetigung(client, onboarded_org):
    a = _staff(client, "Frieda")
    r = client.post("/api/protokolle/schulung", json=_schulung_payload([a], bestaetigung=False))
    assert r.status_code == 422


def test_schulung_blockt_externe_themen_und_typen(client, onboarded_org):
    a = _staff(client, "Gustav")
    r = client.post("/api/protokolle/schulung", json=_schulung_payload(
        [a], thema="Brandschutzhelfer-Auffrischung",
    ))
    assert r.status_code == 422
    assert "extern" in r.json()["detail"].lower()

    r = client.post("/api/protokolle/schulung", json=_schulung_payload(
        [a], tracker_typ="erste-hilfe",
        gueltig_bis=(date.today() + timedelta(days=700)).isoformat(),
    ))
    assert r.status_code == 422


def test_schulung_tracker_braucht_gueltig_bis(client, onboarded_org):
    a = _staff(client, "Hanna")
    r = client.post("/api/protokolle/schulung", json=_schulung_payload(
        [a], tracker_typ="hygiene",
    ))
    assert r.status_code == 422
    assert "gueltig_bis" in r.json()["detail"]


def test_tenant_isolation_fremde_teilnehmer_404(client, onboarded_org, second_org_client):
    fremd = second_org_client.post(
        "/api/staff", json={"first_name": "Fremd", "last_name": "Org"}
    ).json()["id"]
    r = client.post("/api/protokolle/team", json={
        "titel": "Teamsitzung",
        "datum": date.today().isoformat(),
        "leitung": "PDL",
        "teilnehmer_ids": [fremd],
        "themen": "Dienstplanung und Sonstiges",
    })
    assert r.status_code == 404


def test_audit_logs_geschrieben(client, onboarded_org, db_session):
    from app.models.audit_log import AuditLog

    a = _staff(client, "Ines")
    client.post("/api/protokolle/team", json={
        "titel": "Quartalsbesprechung",
        "datum": date.today().isoformat(),
        "leitung": "PDL",
        "teilnehmer_ids": [a],
        "themen": "Rückblick Quartal, Maßnahmenstand",
    })
    client.post("/api/protokolle/schulung", json=_schulung_payload([a]))

    actions = {
        row.action
        for row in db_session.query(AuditLog).filter(
            AuditLog.action.in_(["protokoll.team.create", "protokoll.schulung.create"])
        )
    }
    assert actions == {"protokoll.team.create", "protokoll.schulung.create"}
