"""Prüfmodus v0: Termin-Upsert + Lage-Aggregat (A8-light).

Deckt ab: Termin setzen/ändern/löschen (Upsert, eine Zeile pro Org,
Vergangenheits-422), Lage-Aggregat mit Countdown, Weiterbildungs-Abläufen
im Horizont und Mappen-Stand; Tenant-Isolation der Termin-Zeile.
"""
from __future__ import annotations

from datetime import date, timedelta

from app.models.pruefung_termin import PruefungTermin


def _termin_in(tage: int) -> str:
    return (date.today() + timedelta(days=tage)).isoformat()


def test_lage_ohne_termin(client, onboarded_org):
    r = client.get("/api/pruefung/lage")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["termin"] is None
    assert body["tage_bis"] is None
    assert isinstance(body["faelligkeiten"], list)
    assert isinstance(body["weiterbildungs_ablaeufe"], list)


def test_termin_upsert_und_countdown(client, onboarded_org, db_session):
    r = client.put("/api/pruefung/termin", json={"termin": _termin_in(21), "notiz": "Regelprüfung"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["tage_bis"] == 21
    assert body["notiz"] == "Regelprüfung"

    # Upsert: zweiter PUT ändert dieselbe Zeile statt eine neue anzulegen.
    r = client.put("/api/pruefung/termin", json={"termin": _termin_in(10)})
    assert r.status_code == 200
    assert r.json()["tage_bis"] == 10
    assert db_session.query(PruefungTermin).count() == 1


def test_termin_vergangenheit_422(client, onboarded_org):
    r = client.put("/api/pruefung/termin", json={"termin": _termin_in(-1)})
    assert r.status_code == 422


def test_lage_zeigt_weiterbildungs_ablaeufe(client, onboarded_org):
    sid = client.post("/api/staff", json={"first_name": "Lage", "last_name": "Test"}).json()["id"]
    client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "hygiene",
        "absolviert_am": (date.today() - timedelta(days=300)).isoformat(),
        "gueltig_bis": _termin_in(15),
    })
    client.put("/api/pruefung/termin", json={"termin": _termin_in(40)})

    body = client.get("/api/pruefung/lage").json()
    namen = [w["mitarbeiter_name"] for w in body["weiterbildungs_ablaeufe"]]
    assert "Lage Test" in namen
    eintrag = next(w for w in body["weiterbildungs_ablaeufe"] if w["mitarbeiter_name"] == "Lage Test")
    assert eintrag["tage_verbleibend"] == 15
    assert body["mappe"] is not None
    assert body["mappe"]["slots_required"] > 0


def test_termin_delete(client, onboarded_org, db_session):
    client.put("/api/pruefung/termin", json={"termin": _termin_in(30)})
    r = client.delete("/api/pruefung/termin")
    assert r.status_code == 204
    assert db_session.query(PruefungTermin).count() == 0
    assert client.get("/api/pruefung/lage").json()["termin"] is None


def test_termin_tenant_isolation(client, onboarded_org, second_org_client, db_session):
    client.put("/api/pruefung/termin", json={"termin": _termin_in(30)})
    # Org 2 sieht keinen Termin von Org 1.
    assert second_org_client.get("/api/pruefung/lage").json()["termin"] is None
