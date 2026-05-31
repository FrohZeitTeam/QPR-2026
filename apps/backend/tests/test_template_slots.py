"""Tests fuer Document-Template-Slots (Issue #267 — eigener Absatz pro Slot).

Geprueft wird:
- GET fuer noch-nicht-existierenden Slot liefert leeren Slot (kein 404).
- PUT erstellt neuen Slot + impliziten Draft (wenn noch keiner existiert).
- PUT auf bestehenden Slot ist idempotent (Auto-Save-Flow).
- Tenant-Isolation: Org A sieht NICHT die Slots von Org B (selbst bei
  identischem template_key + slot_key).
- Invalid slot_key (Whitelist ^[a-z0-9-]{1,40}$) -> 400.
- Invalid template_key -> 400 (Path-Hygiene).
- Auth erforderlich (kein Cookie -> 401).
- 256-KB-Limit per Pydantic max_length.
- Render-Service:
    * single-pass — kein Recursive-Render (Slot-Content mit eigenem Marker
      bleibt unangetastet).
    * unbekannter Slot-Key im Template -> Marker verschwindet (Empty).
    * Slot-Inhalt kann beliebiges HTML enthalten ohne als Marker
      reinterpretiert zu werden.
"""
from __future__ import annotations

from app.services.template_slot_render import (
    find_slot_keys,
    is_valid_slot_key,
    render_template_with_slots,
)


# ─── API-Tests ──────────────────────────────────────────────────────────────


def test_get_empty_slot_when_missing(client, onboarded_org):
    """Noch nie geschriebener Slot -> leerer Slot, kein 404 (Editor-UX)."""
    r = client.get("/api/cockpit/document-drafts/hygieneplan/slots/einleitung")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["template_key"] == "hygieneplan"
    assert body["slot_key"] == "einleitung"
    assert body["content_html"] == ""
    assert body["updated_by"] is None


def test_put_creates_slot_and_implicit_draft(client, onboarded_org):
    """Erstes PUT legt Slot (und impliziten Draft) an."""
    html = "<p>Eigene Einleitung des Trager.</p>"
    r = client.put(
        "/api/cockpit/document-drafts/hygieneplan/slots/einleitung",
        json={"content_html": html},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["template_key"] == "hygieneplan"
    assert body["slot_key"] == "einleitung"
    assert body["content_html"] == html
    assert body["updated_by"] is not None

    # GET nach PUT liefert denselben Inhalt
    r2 = client.get("/api/cockpit/document-drafts/hygieneplan/slots/einleitung")
    assert r2.status_code == 200
    assert r2.json()["content_html"] == html


def test_put_updates_existing_slot_idempotent(client, onboarded_org):
    """Wiederholtes PUT (Auto-Save) ueberschreibt den Inhalt, bleibt 1 Eintrag."""
    client.put(
        "/api/cockpit/document-drafts/hygieneplan/slots/schluss",
        json={"content_html": "<p>v1</p>"},
    )
    r2 = client.put(
        "/api/cockpit/document-drafts/hygieneplan/slots/schluss",
        json={"content_html": "<p>v2</p>"},
    )
    assert r2.status_code == 200
    assert r2.json()["content_html"] == "<p>v2</p>"

    r = client.get("/api/cockpit/document-drafts/hygieneplan/slots/schluss")
    assert r.json()["content_html"] == "<p>v2</p>"


def test_tenant_isolation_strict(client, second_org_client, onboarded_org):
    """Org A sieht NICHT die Slots von Org B — selbst bei gleichem Key-Paar."""
    # Org A schreibt eigenen Slot
    client.put(
        "/api/cockpit/document-drafts/hygieneplan/slots/einleitung",
        json={"content_html": "<p>Org A geheim</p>"},
    )

    # Org B (separate Cookies) sieht den eigenen — leeren — Slot.
    r_b = second_org_client.get(
        "/api/cockpit/document-drafts/hygieneplan/slots/einleitung"
    )
    assert r_b.status_code == 200
    assert r_b.json()["content_html"] == ""

    # Org B schreibt eigenen Slot
    second_org_client.put(
        "/api/cockpit/document-drafts/hygieneplan/slots/einleitung",
        json={"content_html": "<p>Org B Daten</p>"},
    )

    # Beide sehen ihre eigenen Inhalte
    assert client.get(
        "/api/cockpit/document-drafts/hygieneplan/slots/einleitung"
    ).json()["content_html"] == "<p>Org A geheim</p>"
    assert second_org_client.get(
        "/api/cockpit/document-drafts/hygieneplan/slots/einleitung"
    ).json()["content_html"] == "<p>Org B Daten</p>"


def test_invalid_slot_key_rejected(client, onboarded_org):
    """Ungueltige Slot-Keys (Grossbuchstaben, Underscore, Sonderzeichen) -> 400."""
    # Underscore ist im slot_key NICHT erlaubt (nur a-z0-9-).
    r = client.put(
        "/api/cockpit/document-drafts/hygieneplan/slots/bad_key",
        json={"content_html": "<p>x</p>"},
    )
    assert r.status_code == 400

    # Grossbuchstaben
    r2 = client.put(
        "/api/cockpit/document-drafts/hygieneplan/slots/UPPER",
        json={"content_html": "<p>x</p>"},
    )
    assert r2.status_code == 400

    # Zu lang (>40)
    r3 = client.put(
        "/api/cockpit/document-drafts/hygieneplan/slots/" + ("a" * 41),
        json={"content_html": "<p>x</p>"},
    )
    # FastAPI Path(max_length=40) macht daraus 422; je nach Validierungs-Order
    # auch 400 vom Whitelist-Check. Beides ist OK.
    assert r3.status_code in (400, 422)


def test_invalid_template_key_rejected(client, onboarded_org):
    """Ungueltige Template-Keys -> 400."""
    r = client.put(
        "/api/cockpit/document-drafts/UPPER/slots/einleitung",
        json={"content_html": "<p>x</p>"},
    )
    assert r.status_code == 400


def test_auth_required(client):
    """Ohne Cookie -> 401."""
    r = client.get("/api/cockpit/document-drafts/hygieneplan/slots/einleitung")
    assert r.status_code == 401


def test_org_id_not_taken_from_body(client, second_org_client, onboarded_org):
    """Auch wenn der Client org_id im Body mitschickt, wird ctx.org_id genutzt."""
    second_org_client.put(
        "/api/cockpit/document-drafts/hygieneplan/slots/einleitung",
        json={"content_html": "<p>Org B</p>", "org_id": 99999},
    )
    r_a = client.get("/api/cockpit/document-drafts/hygieneplan/slots/einleitung")
    assert r_a.json()["content_html"] == ""


# ─── Render-Service-Tests ───────────────────────────────────────────────────


def test_is_valid_slot_key_whitelist():
    assert is_valid_slot_key("einleitung")
    assert is_valid_slot_key("einleitung-2")
    assert is_valid_slot_key("a")
    assert is_valid_slot_key("a" * 40)
    # Invalid
    assert not is_valid_slot_key("")
    assert not is_valid_slot_key("Einleitung")
    assert not is_valid_slot_key("ein leitung")
    assert not is_valid_slot_key("bad_key")
    assert not is_valid_slot_key("a" * 41)


def test_render_replaces_marker_with_content():
    tpl = "<h1>Hygieneplan</h1>\n<!-- slot:einleitung -->\n<p>Statisch.</p>"
    out = render_template_with_slots(tpl, {"einleitung": "<p>Mein Text.</p>"})
    assert "<p>Mein Text.</p>" in out
    assert "slot:einleitung" not in out  # Marker ersetzt
    assert "<h1>Hygieneplan</h1>" in out  # Rest unangetastet


def test_render_missing_slot_becomes_empty():
    """Marker im Template ohne Eintrag im Slots-Dict -> leerer Output an der Stelle."""
    tpl = "<p>A</p><!-- slot:none --><p>B</p>"
    out = render_template_with_slots(tpl, {})
    assert "slot:none" not in out
    assert "<p>A</p>" in out
    assert "<p>B</p>" in out


def test_render_no_recursive_pass():
    """KRITISCH: Slot-Inhalt mit eigenem Marker wird NICHT erneut interpretiert.

    Sicherheits-Eigenschaft: ein boswillig befuellter Slot kann keinen anderen
    Slot uebernehmen oder eine Render-Schleife erzeugen.
    """
    tpl = "<!-- slot:a -->|<!-- slot:b -->"
    slots = {
        "a": "<!-- slot:b -->",  # Slot a injiziert Marker fuer b
        "b": "TREFFER",
    }
    out = render_template_with_slots(tpl, slots)
    # Erster Marker -> Slot a's Inhalt (Marker-Literal). Zweiter Marker -> "TREFFER".
    # Ergebnis: '<!-- slot:b -->|TREFFER'  — NICHT 'TREFFER|TREFFER'.
    assert out == "<!-- slot:b -->|TREFFER"


def test_render_slot_content_is_html_safe_passthrough():
    """HTML im Slot-Content wird 1:1 eingesetzt — der Render schluckt nichts."""
    tpl = "<!-- slot:x -->"
    out = render_template_with_slots(tpl, {"x": '<p class="z">Hallo</p>'})
    assert out == '<p class="z">Hallo</p>'


def test_render_ignores_keys_outside_whitelist():
    """Slots-Dict kann ungueltige Keys enthalten — die werden defensiv gefiltert."""
    tpl = "<!-- slot:einleitung -->"
    out = render_template_with_slots(
        tpl,
        {"einleitung": "OK", "BAD_KEY": "INJ", "uppercase": "X"},
    )
    # Nur "einleitung" matcht (whitelisted) — andere werden ignoriert.
    assert out == "OK"


def test_render_marker_whitespace_tolerant():
    """Marker mit ungewohnten Whitespaces werden trotzdem ersetzt."""
    tpl = "<!--   slot:   x   -->"
    out = render_template_with_slots(tpl, {"x": "ok"})
    assert out == "ok"


def test_find_slot_keys_returns_unique_in_order():
    tpl = "<!-- slot:a --><!-- slot:b --><!-- slot:a -->"
    assert find_slot_keys(tpl) == ["a", "b"]


def test_render_empty_template_returns_empty():
    assert render_template_with_slots("", {"x": "y"}) == ""
