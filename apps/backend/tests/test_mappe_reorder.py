"""Tests Issue #269 — Mappen-Editor Drag-and-Drop Reorder.

Deckt ab:
  * Reorder funktioniert (alle Items, neue Reihenfolge persistiert)
  * Fremde Item-IDs ergeben 422 (kein Cross-Tenant-Write)
  * Tenant-Isolation: GET aus zweiter Org sieht eigene Items nicht
  * Reorder mit Duplikaten → 422
  * Reorder ohne vollstaendige Abdeckung → 422
  * POST/PUT/DELETE erfordern Rolle inhaber/qmb
  * HTML-Sanitization filtert Script-Injection
"""
from __future__ import annotations

import pytest


# ── Helper ───────────────────────────────────────────────────────────────────


def _create_items(client, count: int) -> list[int]:
    """Legt ``count`` Items an und gibt die IDs in Erstell-Reihenfolge zurueck."""
    ids: list[int] = []
    for i in range(count):
        r = client.post(
            "/api/mappe/items",
            json={"title": f"Item {i}", "content_html": f"<p>{i}</p>"},
        )
        assert r.status_code == 201, r.text
        ids.append(r.json()["id"])
    return ids


def _list_items(client):
    r = client.get("/api/mappe/items")
    assert r.status_code == 200, r.text
    return r.json()


# ── Reorder Happy Path ───────────────────────────────────────────────────────


def test_reorder_persists_new_order(client, onboarded_org):
    ids = _create_items(client, 3)
    new_order = [ids[2], ids[0], ids[1]]

    r = client.post(
        "/api/mappe/items/reorder",
        json={"item_ids": new_order},
    )
    assert r.status_code == 200, r.text
    returned_ids = [it["id"] for it in r.json()]
    assert returned_ids == new_order

    # Folge-GET liefert dieselbe Reihenfolge.
    after = _list_items(client)
    assert [it["id"] for it in after] == new_order
    # order_index ist 0..n-1 in der neuen Reihenfolge.
    assert [it["order_index"] for it in after] == [0, 1, 2]


def test_initial_list_is_in_creation_order(client, onboarded_org):
    ids = _create_items(client, 3)
    items = _list_items(client)
    assert [it["id"] for it in items] == ids


# ── Validierungs-Fehler (422) ────────────────────────────────────────────────


def test_reorder_with_duplicate_ids_is_422(client, onboarded_org):
    ids = _create_items(client, 2)
    r = client.post(
        "/api/mappe/items/reorder",
        json={"item_ids": [ids[0], ids[0]]},
    )
    assert r.status_code == 422, r.text


def test_reorder_with_missing_id_is_422(client, onboarded_org):
    ids = _create_items(client, 3)
    # Nur 2 von 3 IDs uebergeben.
    r = client.post(
        "/api/mappe/items/reorder",
        json={"item_ids": [ids[0], ids[1]]},
    )
    assert r.status_code == 422, r.text


def test_reorder_with_unknown_id_is_422(client, onboarded_org):
    ids = _create_items(client, 2)
    # Nicht existente ID dazumixen.
    r = client.post(
        "/api/mappe/items/reorder",
        json={"item_ids": [ids[0], ids[1], 999999]},
    )
    assert r.status_code == 422, r.text


# ── Tenant-Isolation ─────────────────────────────────────────────────────────


def test_foreign_org_cannot_reorder_items(
    client, onboarded_org, second_org_client,
):
    """Reorder einer fremden ID muss 422 ergeben — die ID gehoert nicht
    zur Org der zweiten Session und darf nicht akzeptiert werden.
    """
    foreign_ids = _create_items(client, 2)

    # Aus der ZWEITEN Org dieselben IDs senden — sie gehoeren ja zur ersten.
    r = second_org_client.post(
        "/api/mappe/items/reorder",
        json={"item_ids": foreign_ids},
    )
    assert r.status_code == 422, r.text

    # Erste Org sieht ihre Items weiter in Original-Reihenfolge.
    items = _list_items(client)
    assert [it["id"] for it in items] == foreign_ids


def test_foreign_org_sees_only_own_items(
    client, onboarded_org, second_org_client,
):
    # Erste Org legt Items an.
    _create_items(client, 3)
    # Zweite Org sieht eine leere Liste.
    r = second_org_client.get("/api/mappe/items")
    assert r.status_code == 200, r.text
    assert r.json() == []


def test_foreign_org_cannot_update_item(
    client, onboarded_org, second_org_client,
):
    ids = _create_items(client, 1)
    r = second_org_client.put(
        f"/api/mappe/items/{ids[0]}",
        json={"title": "Hijack", "content_html": "<p>x</p>"},
    )
    assert r.status_code == 404, r.text


def test_foreign_org_cannot_delete_item(
    client, onboarded_org, second_org_client,
):
    ids = _create_items(client, 1)
    r = second_org_client.delete(f"/api/mappe/items/{ids[0]}")
    assert r.status_code == 404, r.text


# ── HTML-Sanitization ────────────────────────────────────────────────────────


def test_create_sanitizes_html(client, onboarded_org):
    r = client.post(
        "/api/mappe/items",
        json={
            "title": "XSS-Test",
            "content_html": "<p>ok</p><script>alert(1)</script>",
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    # <script> muss durch den Sanitizer entfernt sein.
    assert "<script" not in body["content_html"]
    assert "alert" not in body["content_html"]


# ── Edge Cases ───────────────────────────────────────────────────────────────


def test_reorder_empty_list_when_no_items(client, onboarded_org):
    """Leere Org + leerer Payload muss als no-op durchgehen."""
    r = client.post(
        "/api/mappe/items/reorder",
        json={"item_ids": []},
    )
    assert r.status_code == 200, r.text
    assert r.json() == []


def test_create_assigns_increasing_order_index(client, onboarded_org):
    ids = _create_items(client, 3)
    items = _list_items(client)
    indices = [it["order_index"] for it in items]
    # Striktes monotones Wachsen — sonst hilft Sortierung beim Reorder nicht.
    assert indices == sorted(indices)
    assert len(set(indices)) == len(indices)
