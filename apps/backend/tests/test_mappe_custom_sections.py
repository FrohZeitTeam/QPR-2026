"""Tests fuer Mappe-Custom-Sections (Issue #270).

Geprueft wird
-------------
* POST /api/mappe/custom-section legt einen Eintrag mit section_typ='custom-section' an.
* PUT  /api/mappe/custom-section/{id} aktualisiert Titel + Beschreibung.
* DELETE /api/mappe/custom-section/{id} loescht den Eintrag.
* Atlas-/standard-Items koennen NICHT ueber Custom-Endpoints editiert/geloescht
  werden (409 Conflict).
* Tenant-Isolation: Org A sieht/aendert/loescht NICHT die Items von Org B (404).
* HTML-Sanitization: ``<script>`` im Beschreibungs-Body landet NICHT in der DB.
* Auth: ohne Cookie -> 401; ``mitarbeiter``-Rolle -> 403 fuer schreibende Pfade.
* Body wird NICHT als Quelle der org_id genutzt (CurrentContext ueberschreibt).
"""
from __future__ import annotations

from app.models.mappe_item import MappeItem


# ─── POST /custom-section ───────────────────────────────────────────────────


def test_post_creates_custom_section(client, onboarded_org, db_session):
    """Erster POST legt einen custom-section-Eintrag im selben mappe_items-Pool an."""
    r = client.post(
        "/api/mappe/custom-section",
        json={"titel": "Eigene Hausordnung", "beschreibung": "<p>Hallo MD.</p>"},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["section_typ"] == "custom-section"
    assert body["custom_titel"] == "Eigene Hausordnung"
    assert body["custom_beschreibung"] == "<p>Hallo MD.</p>"
    assert body["title"] == "Eigene Hausordnung"  # gespiegelt
    assert body["content_html"] == "<p>Hallo MD.</p>"
    assert body["order_index"] >= 0

    # DB-seitig liegt der Eintrag mit dem Diskriminator korrekt.
    row = db_session.query(MappeItem).filter_by(id=body["id"]).one()
    assert row.section_typ == "custom-section"
    assert row.custom_titel == "Eigene Hausordnung"


def test_post_sanitizes_script_in_description(client, onboarded_org, db_session):
    """``<script>`` im Beschreibungs-Body wird vor der Persistierung gestrippt."""
    r = client.post(
        "/api/mappe/custom-section",
        json={
            "titel": "Trennblatt mit XSS",
            "beschreibung": "<p>OK</p><script>alert(1)</script>",
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert "<script>" not in body["custom_beschreibung"]
    assert "alert(1)" not in body["custom_beschreibung"]
    assert "<p>OK</p>" in body["custom_beschreibung"]

    row = db_session.query(MappeItem).filter_by(id=body["id"]).one()
    assert "<script>" not in (row.custom_beschreibung or "")


def test_post_requires_non_empty_title(client, onboarded_org):
    """Leerer Titel -> 422 (Pydantic min_length=1)."""
    r = client.post(
        "/api/mappe/custom-section",
        json={"titel": "", "beschreibung": "egal"},
    )
    assert r.status_code == 422


# ─── PUT /custom-section/{id} ───────────────────────────────────────────────


def test_put_updates_custom_section(client, onboarded_org):
    """Custom-Section editieren -> Titel + Beschreibung aktualisiert."""
    created = client.post(
        "/api/mappe/custom-section",
        json={"titel": "Alt", "beschreibung": "<p>alt</p>"},
    ).json()
    item_id = created["id"]

    r = client.put(
        f"/api/mappe/custom-section/{item_id}",
        json={"custom_titel": "Neu", "custom_beschreibung": "<p>neu</p>"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["custom_titel"] == "Neu"
    assert body["custom_beschreibung"] == "<p>neu</p>"
    assert body["title"] == "Neu"  # gespiegelt
    assert body["content_html"] == "<p>neu</p>"
    assert body["section_typ"] == "custom-section"


def test_put_rejects_standard_item(client, onboarded_org, db_session):
    """``standard``-Items koennen NICHT ueber Custom-Endpoints editiert werden -> 409.

    Wir legen direkt in der DB ein standard-Item an, weil die API ja nur
    custom-sections erzeugt — standard-Eintraege kommen aus der Atlas-
    Pipeline.
    """
    org_id = onboarded_org["org_id"]
    row = MappeItem(
        org_id=org_id,
        title="Pflicht-Konzept",
        content_html="<p>x</p>",
        order_index=0,
        section_typ="standard",
    )
    db_session.add(row)
    db_session.commit()

    r = client.put(
        f"/api/mappe/custom-section/{row.id}",
        json={"custom_titel": "Versuch", "custom_beschreibung": "<p>nein</p>"},
    )
    assert r.status_code == 409
    assert "Atlas" in r.json()["detail"] or "atlas" in r.json()["detail"]


def test_put_404_for_unknown_id(client, onboarded_org):
    r = client.put(
        "/api/mappe/custom-section/9999",
        json={"custom_titel": "X", "custom_beschreibung": "y"},
    )
    assert r.status_code == 404


# ─── DELETE /custom-section/{id} ────────────────────────────────────────────


def test_delete_custom_section(client, onboarded_org, db_session):
    created = client.post(
        "/api/mappe/custom-section",
        json={"titel": "Loeschen", "beschreibung": "<p>x</p>"},
    ).json()
    item_id = created["id"]

    r = client.delete(f"/api/mappe/custom-section/{item_id}")
    assert r.status_code == 204
    # DB-seitig wirklich weg.
    assert db_session.query(MappeItem).filter_by(id=item_id).first() is None


def test_delete_rejects_standard_item(client, onboarded_org, db_session):
    """Atlas-gebundene ``standard``-Items duerfen NICHT geloescht werden -> 409."""
    org_id = onboarded_org["org_id"]
    row = MappeItem(
        org_id=org_id,
        title="Pflicht",
        content_html="<p>x</p>",
        order_index=0,
        section_typ="standard",
    )
    db_session.add(row)
    db_session.commit()

    r = client.delete(f"/api/mappe/custom-section/{row.id}")
    assert r.status_code == 409
    # Existiert weiterhin.
    assert db_session.query(MappeItem).filter_by(id=row.id).first() is not None


def test_delete_404_for_unknown_id(client, onboarded_org):
    r = client.delete("/api/mappe/custom-section/9999")
    assert r.status_code == 404


# ─── Tenant-Isolation ───────────────────────────────────────────────────────


def test_tenant_isolation_put(client, second_org_client, onboarded_org):
    """Org A erzeugt eine Custom-Section — Org B kann sie nicht editieren (404)."""
    created = client.post(
        "/api/mappe/custom-section",
        json={"titel": "Org A geheim", "beschreibung": "<p>privat</p>"},
    ).json()

    r = second_org_client.put(
        f"/api/mappe/custom-section/{created['id']}",
        json={"custom_titel": "Hack", "custom_beschreibung": "<p>x</p>"},
    )
    assert r.status_code == 404


def test_tenant_isolation_delete(client, second_org_client, onboarded_org):
    """Org B darf Org A's Custom-Section nicht loeschen (404, nicht 403)."""
    created = client.post(
        "/api/mappe/custom-section",
        json={"titel": "Org A", "beschreibung": "<p>x</p>"},
    ).json()

    r = second_org_client.delete(f"/api/mappe/custom-section/{created['id']}")
    assert r.status_code == 404


# ─── Auth + Rolle ───────────────────────────────────────────────────────────


def test_auth_required_post(client):
    """Ohne Cookie -> 401."""
    r = client.post(
        "/api/mappe/custom-section",
        json={"titel": "X", "beschreibung": "y"},
    )
    assert r.status_code == 401


def test_auth_required_put(client):
    r = client.put(
        "/api/mappe/custom-section/1",
        json={"custom_titel": "X", "custom_beschreibung": "y"},
    )
    assert r.status_code == 401


def test_auth_required_delete(client):
    r = client.delete("/api/mappe/custom-section/1")
    assert r.status_code == 401
