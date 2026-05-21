"""Tests für Modul 3: Ereignis-/Risikolog (app/api/events.py)."""

from __future__ import annotations

import pytest


# ─── Hilfsfunktionen ─────────────────────────────────────────────────────────

_VALID_EVENT = {
    "event_type": "sturz",
    "severity": "mittel",
    "occurred_at": "2026-01-15T10:30:00",
    "title": "Sturz im Badezimmer",
    "description": "Person gestürzt beim Waschen; keine sichtbaren Verletzungen.",
    "sample_person_ref": "Person 3",
    "qb_key": "QB2",
}


def _create_event(client, payload=None) -> dict:
    data = payload or _VALID_EVENT
    resp = client.post("/api/events", json=data)
    assert resp.status_code == 201, resp.text
    return resp.json()


# ─── Create ───────────────────────────────────────────────────────────────────


def test_create_event_returns_201(client, onboarded_org):
    ev = _create_event(client)
    assert ev["id"] > 0
    assert ev["event_type"] == "sturz"
    assert ev["severity"] == "mittel"
    assert ev["status"] == "offen"
    assert ev["sample_person_ref"] == "Person 3"
    assert ev["qb_key"] == "QB2"
    assert ev["actions"] == []
    assert ev["closed_at"] is None


def test_create_event_minimal(client, onboarded_org):
    """Ohne optionale Felder."""
    resp = client.post(
        "/api/events",
        json={
            "event_type": "infektion",
            "severity": "hoch",
            "occurred_at": "2026-02-01T08:00:00",
            "title": "COVID-19-Cluster",
            "description": "Mehrere Bewohner positiv getestet.",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["sample_person_ref"] is None
    assert data["qb_key"] is None


# ─── Validation ───────────────────────────────────────────────────────────────


def test_invalid_event_type_returns_422(client, onboarded_org):
    """Ungültiger event_type führt zu 422 (Pydantic-Validator)."""
    payload = {**_VALID_EVENT, "event_type": "ungueltig_xyz"}
    resp = client.post("/api/events", json=payload)
    assert resp.status_code == 422


def test_invalid_severity_returns_422(client, onboarded_org):
    """Ungültige severity führt zu 422 (Pydantic-Validator)."""
    payload = {**_VALID_EVENT, "severity": "extrem"}
    resp = client.post("/api/events", json=payload)
    assert resp.status_code == 422


# ─── List & Filter ────────────────────────────────────────────────────────────


def test_list_events_empty(client, onboarded_org):
    resp = client.get("/api/events")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_events_returns_created(client, onboarded_org):
    _create_event(client)
    resp = client.get("/api/events")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["event_type"] == "sturz"


def test_list_filter_by_status(client, onboarded_org):
    _create_event(client)
    # Filter nach 'offen' — soll das Event zurückgeben
    resp = client.get("/api/events?status=offen")
    assert resp.status_code == 200
    assert len(resp.json()) == 1

    # Filter nach 'erledigt' — soll leer sein
    resp = client.get("/api/events?status=erledigt")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_filter_by_severity(client, onboarded_org):
    _create_event(client)
    # Filter nach 'mittel'
    resp = client.get("/api/events?severity=mittel")
    assert resp.status_code == 200
    assert len(resp.json()) == 1

    # Filter nach 'kritisch' — leer
    resp = client.get("/api/events?severity=kritisch")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_filter_by_event_type(client, onboarded_org):
    _create_event(client)
    resp = client.get("/api/events?event_type=sturz")
    assert resp.status_code == 200
    assert len(resp.json()) == 1

    resp = client.get("/api/events?event_type=beschwerde")
    assert resp.status_code == 200
    assert resp.json() == []


# ─── GET ──────────────────────────────────────────────────────────────────────


def test_get_event_includes_actions(client, onboarded_org):
    ev = _create_event(client)
    event_id = ev["id"]

    # Maßnahme anlegen
    resp = client.post(
        f"/api/events/{event_id}/actions",
        json={"action_text": "Arzt informieren"},
    )
    assert resp.status_code == 201

    # GET Event — muss actions enthalten
    resp = client.get(f"/api/events/{event_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["actions"]) == 1
    assert data["actions"][0]["action_text"] == "Arzt informieren"


def test_get_nonexistent_event_404(client, onboarded_org):
    resp = client.get("/api/events/99999")
    assert resp.status_code == 404


# ─── PATCH Status Transitions ────────────────────────────────────────────────


def test_patch_status_offen_to_in_bearbeitung(client, onboarded_org):
    ev = _create_event(client)
    event_id = ev["id"]

    resp = client.patch(f"/api/events/{event_id}", json={"status": "in_bearbeitung"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "in_bearbeitung"
    assert data["closed_at"] is None


def test_patch_status_to_erledigt_sets_closed_at(client, onboarded_org):
    ev = _create_event(client)
    event_id = ev["id"]

    resp = client.patch(f"/api/events/{event_id}", json={"status": "erledigt"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "erledigt"
    assert data["closed_at"] is not None


def test_patch_status_reaktivierung_clears_closed_at(client, onboarded_org):
    ev = _create_event(client)
    event_id = ev["id"]

    # Erst erledigen
    client.patch(f"/api/events/{event_id}", json={"status": "erledigt"})
    data_after_close = client.get(f"/api/events/{event_id}").json()
    assert data_after_close["closed_at"] is not None

    # Reaktivieren → closed_at muss gelöscht werden
    resp = client.patch(f"/api/events/{event_id}", json={"status": "offen"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "offen"
    assert data["closed_at"] is None


def test_patch_event_fields(client, onboarded_org):
    ev = _create_event(client)
    event_id = ev["id"]

    resp = client.patch(
        f"/api/events/{event_id}",
        json={"title": "Aktualisierter Titel", "severity": "hoch"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["title"] == "Aktualisierter Titel"
    assert data["severity"] == "hoch"


# ─── Actions ─────────────────────────────────────────────────────────────────


def test_create_action_returns_201(client, onboarded_org):
    ev = _create_event(client)
    event_id = ev["id"]

    resp = client.post(
        f"/api/events/{event_id}/actions",
        json={
            "action_text": "Sturzsicherung prüfen",
            "due_date": "2026-02-01",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["action_text"] == "Sturzsicherung prüfen"
    assert data["due_date"] == "2026-02-01"
    assert data["done_at"] is None
    assert data["result_text"] is None
    assert data["event_id"] == event_id


def test_create_action_nonexistent_event_404(client, onboarded_org):
    resp = client.post(
        "/api/events/99999/actions",
        json={"action_text": "Ghostbuster rufen"},
    )
    assert resp.status_code == 404


def test_patch_action_complete(client, onboarded_org):
    ev = _create_event(client)
    event_id = ev["id"]

    # Maßnahme anlegen
    action_resp = client.post(
        f"/api/events/{event_id}/actions",
        json={"action_text": "Boden reinigen"},
    )
    action_id = action_resp.json()["id"]

    # Maßnahme erledigen
    resp = client.patch(
        f"/api/events/{event_id}/actions/{action_id}",
        json={
            "done_at": "2026-01-20T14:00:00",
            "result_text": "Boden wurde gereinigt und ist trocken.",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["done_at"] is not None
    assert data["result_text"] == "Boden wurde gereinigt und ist trocken."


def test_patch_action_nonexistent_404(client, onboarded_org):
    ev = _create_event(client)
    event_id = ev["id"]
    resp = client.patch(
        f"/api/events/{event_id}/actions/99999",
        json={"action_text": "Ghost action"},
    )
    assert resp.status_code == 404


# ─── Tenant Isolation ─────────────────────────────────────────────────────────


def test_tenant_isolation_event_not_visible(client, onboarded_org, second_org_client):
    """Org B sieht Events von Org A nicht."""
    ev = _create_event(client)
    event_id = ev["id"]

    resp = second_org_client.get(f"/api/events/{event_id}")
    assert resp.status_code == 404


def test_tenant_isolation_event_list_empty(client, onboarded_org, second_org_client):
    """Org B sieht nicht die Events von Org A in der Liste."""
    _create_event(client)

    resp = second_org_client.get("/api/events")
    assert resp.status_code == 200
    assert resp.json() == []


def test_tenant_isolation_event_patch_not_allowed(
    client, onboarded_org, second_org_client
):
    """Org B kann Events von Org A nicht ändern."""
    ev = _create_event(client)
    event_id = ev["id"]

    resp = second_org_client.patch(
        f"/api/events/{event_id}", json={"status": "erledigt"}
    )
    assert resp.status_code == 404


def test_tenant_isolation_action_not_accessible(
    client, onboarded_org, second_org_client
):
    """Org B kann Actions von Org A nicht anlegen oder ändern."""
    ev = _create_event(client)
    event_id = ev["id"]

    # Org B versucht, eine Action in einem Event von Org A anzulegen
    resp = second_org_client.post(
        f"/api/events/{event_id}/actions",
        json={"action_text": "Tenant-Verletzung"},
    )
    assert resp.status_code == 404


def test_tenant_isolation_action_patch_not_allowed(
    client, onboarded_org, second_org_client
):
    """Org B kann Actions von Org A nicht patchen."""
    ev = _create_event(client)
    event_id = ev["id"]

    # Org A legt Action an
    action_resp = client.post(
        f"/api/events/{event_id}/actions",
        json={"action_text": "Org A Maßnahme"},
    )
    action_id = action_resp.json()["id"]

    # Org B versucht zu patchen
    resp = second_org_client.patch(
        f"/api/events/{event_id}/actions/{action_id}",
        json={"action_text": "Gehackt"},
    )
    assert resp.status_code == 404
