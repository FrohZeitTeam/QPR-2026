"""Tests für den Fristen-Wächter / „Heute"-Überblick (app/api/cockpit.py, #14)."""

from __future__ import annotations


def test_today_all_green_for_fresh_org(client, onboarded_org):
    """Ohne Dokumente/Maßnahmen ist heute alles grün."""
    r = client.get("/api/cockpit/today")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["alles_gruen"] is True
    assert body["total"] == 0
    assert body["dokumente"] == []
    assert body["massnahmen"] == []


def test_overdue_action_shows_up(client, onboarded_org):
    """Eine offene Maßnahme mit Fälligkeit in der Vergangenheit erscheint als überfällig."""
    ev = client.post(
        "/api/events",
        json={
            "title": "Sturz im Bad",
            "event_type": "sturz",
            "severity": "mittel",
            "occurred_at": "2026-01-15T10:30:00",
            "description": "Klient im Bad gestürzt, keine Verletzung.",
        },
    )
    assert ev.status_code == 201, ev.text
    event_id = ev.json()["id"]

    a = client.post(
        f"/api/events/{event_id}/actions",
        json={"action_text": "Sturzsicherung prüfen", "due_date": "2020-01-01"},
    )
    assert a.status_code in (200, 201), a.text

    body = client.get("/api/cockpit/today").json()
    assert body["alles_gruen"] is False
    assert body["total"] >= 1
    m = next((x for x in body["massnahmen"] if x["id"] == a.json()["id"]), None)
    assert m is not None
    assert m["kind"] == "ueberfaellig"
    assert m["tage_bis"] < 0
    assert m["event_title"] == "Sturz im Bad"


def test_done_action_not_listed(client, onboarded_org):
    """Eine erledigte Maßnahme taucht nicht mehr im Fristen-Wächter auf."""
    ev = client.post(
        "/api/events",
        json={
            "title": "Beschwerde Angehörige",
            "event_type": "beschwerde",
            "severity": "niedrig",
            "occurred_at": "2026-01-20T09:00:00",
            "description": "Angehörige beschwert sich über Einsatzzeiten.",
        },
    )
    event_id = ev.json()["id"]
    a = client.post(
        f"/api/events/{event_id}/actions",
        json={"action_text": "Rückruf", "due_date": "2020-01-01"},
    )
    action_id = a.json()["id"]
    # als erledigt markieren (done_at gesetzt)
    client.patch(
        f"/api/events/{event_id}/actions/{action_id}",
        json={"done_at": "2026-05-25T10:00:00", "result_text": "erledigt"},
    )
    body = client.get("/api/cockpit/today").json()
    assert all(x["id"] != action_id for x in body["massnahmen"])


def test_today_zeigt_wb_ablauf_und_pruefungstermin(client, onboarded_org):
    """R15-2: /laufend meldete „alles grün", während Nachweis-Abläufe und
    Prüfungstermin anstanden — today_overview muss beide Quellen kennen."""
    from datetime import date, timedelta

    sid = client.post("/api/staff", json={"first_name": "Heute", "last_name": "Test"}).json()["id"]
    today = date.today()
    client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "hygiene",
        "absolviert_am": (today - timedelta(days=370)).isoformat(),
        "gueltig_bis": (today - timedelta(days=5)).isoformat(),
    })
    client.put("/api/pruefung/termin", json={"termin": (today + timedelta(days=12)).isoformat()})

    body = client.get("/api/cockpit/today").json()
    assert body["alles_gruen"] is False
    assert body["total"] >= 1
    wb = body["weiterbildungen"]
    assert len(wb) == 1 and wb[0]["kind"] == "abgelaufen"
    assert body["pruefung_in_tagen"] == 12

    # Auffrischung dokumentiert → WB-Block leer (neuester Eintrag zählt).
    client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "hygiene",
        "absolviert_am": today.isoformat(),
        "gueltig_bis": (today + timedelta(days=365)).isoformat(),
    })
    body = client.get("/api/cockpit/today").json()
    assert body["weiterbildungen"] == []
