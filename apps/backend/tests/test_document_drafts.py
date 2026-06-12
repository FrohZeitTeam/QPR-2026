"""Tests fuer Document-Template-Drafts (Issue #263, Tiptap-Foundation).

Geprueft wird:
- GET fuer noch-nicht-existierenden Key liefert leeren Draft (kein 404).
- PUT erstellt neuen Draft.
- PUT auf bestehenden Key aktualisiert ihn (Idempotenz / Auto-Save-Flow).
- Tenant-Isolation: Org A sieht NICHT die Drafts von Org B (selbst bei
  identischem template_key).
- Invalid template_key -> 400 (Path-Hygiene).
- 5-MB-Limit: zu grosser Body -> 413 (BodySizeLimitMiddleware) bzw. 422
  (Pydantic max_length, falls Content-Length umgangen wird).
- Auth erforderlich (kein Cookie -> 401).
"""
from __future__ import annotations


def test_get_returns_empty_draft_when_missing(client, onboarded_org):
    """Noch nie geschriebener Key -> leerer Draft, kein 404 (Editor-UX)."""
    r = client.get("/api/cockpit/document-drafts/hygieneplan")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["template_key"] == "hygieneplan"
    assert body["content_html"] == ""
    assert body["updated_by"] is None


def test_put_creates_draft(client, onboarded_org):
    """Erstes PUT legt einen Draft an und liefert ihn zurueck."""
    html = "<h1>Hygieneplan</h1><p>Inhalt v1.</p>"
    r = client.put(
        "/api/cockpit/document-drafts/hygieneplan",
        json={"content_html": html},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["template_key"] == "hygieneplan"
    assert body["content_html"] == html
    assert body["updated_by"] is not None
    first_updated = body["updated_at"]

    # GET nach PUT liefert denselben Inhalt
    r2 = client.get("/api/cockpit/document-drafts/hygieneplan")
    assert r2.status_code == 200
    assert r2.json()["content_html"] == html
    assert r2.json()["updated_at"] == first_updated


def test_put_updates_existing_draft_idempotent(client, onboarded_org):
    """Wiederholtes PUT (Auto-Save) ueberschreibt den Inhalt, bleibt 1 Eintrag."""
    client.put(
        "/api/cockpit/document-drafts/qm-handbuch",
        json={"content_html": "<p>v1</p>"},
    )
    r2 = client.put(
        "/api/cockpit/document-drafts/qm-handbuch",
        json={"content_html": "<p>v2</p>"},
    )
    assert r2.status_code == 200
    assert r2.json()["content_html"] == "<p>v2</p>"

    # GET zeigt v2 — Auto-Save hat das Vorgaenger-Update ueberschrieben.
    r = client.get("/api/cockpit/document-drafts/qm-handbuch")
    assert r.json()["content_html"] == "<p>v2</p>"


def test_tenant_isolation_strict(client, second_org_client, onboarded_org):
    """Org A sieht NICHT die Drafts von Org B — selbst bei gleichem Key."""
    # Org A schreibt Hygieneplan
    client.put(
        "/api/cockpit/document-drafts/hygieneplan",
        json={"content_html": "<p>Org A geheim</p>"},
    )

    # Org B (separate Cookies) sieht den eigenen — leeren — Draft.
    r_b = second_org_client.get("/api/cockpit/document-drafts/hygieneplan")
    assert r_b.status_code == 200
    assert r_b.json()["content_html"] == ""

    # Org B schreibt eigenen Draft
    second_org_client.put(
        "/api/cockpit/document-drafts/hygieneplan",
        json={"content_html": "<p>Org B Daten</p>"},
    )

    # Beide sehen ihre eigenen Inhalte
    assert client.get(
        "/api/cockpit/document-drafts/hygieneplan"
    ).json()["content_html"] == "<p>Org A geheim</p>"
    assert second_org_client.get(
        "/api/cockpit/document-drafts/hygieneplan"
    ).json()["content_html"] == "<p>Org B Daten</p>"


def test_invalid_template_key_rejected(client, onboarded_org):
    """Ungueltige Keys (Grossbuchstaben, Sonderzeichen) werden mit 400 abgelehnt."""
    r = client.put(
        "/api/cockpit/document-drafts/Invalid%20Key",
        json={"content_html": "<p>x</p>"},
    )
    assert r.status_code in (400, 404)  # 404 falls bereits durch Pfad-Mapping abgelehnt

    r2 = client.put(
        "/api/cockpit/document-drafts/UPPER",
        json={"content_html": "<p>x</p>"},
    )
    assert r2.status_code == 400


def test_auth_required(client):
    """Ohne Cookie -> 401."""
    r = client.get("/api/cockpit/document-drafts/hygieneplan")
    assert r.status_code == 401


def test_body_size_limit_5mb(client, onboarded_org):
    """Bodies ueber 5 MB werden von der BodySizeLimitMiddleware geblockt."""
    huge = "x" * (5 * 1024 * 1024 + 1024)  # > 5 MB
    r = client.put(
        "/api/cockpit/document-drafts/hygieneplan",
        json={"content_html": huge},
    )
    # Entweder 413 (Middleware via Content-Length) oder 422 (Pydantic max_length).
    assert r.status_code in (413, 422), r.text


def test_org_id_not_taken_from_body(client, second_org_client, onboarded_org):
    """Auch wenn das Frontend org_id im Body mitschickt, wird ctx.org_id genutzt."""
    # Org B schreibt mit zusaetzlichem org_id-Feld (was die API ignorieren MUSS).
    second_org_client.put(
        "/api/cockpit/document-drafts/test-key",
        json={"content_html": "<p>Org B</p>", "org_id": 99999},
    )
    # Org A sieht KEINEN Draft (waere das Body-org_id genutzt worden, koennte
    # ein boeswilliger Client auf fremde Orgs schreiben).
    r_a = client.get("/api/cockpit/document-drafts/test-key")
    assert r_a.json()["content_html"] == ""


# ── Welle-2-Review: HTML-Sanitisierung + Rollen-Gate ─────────────────────────


def test_put_strips_script_and_event_handlers(client, onboarded_org):
    """``<script>``/``on*``-Handler werden serverseitig entfernt (Stored-XSS)."""
    evil = (
        "<p>OK</p>"
        "<script>alert(1)</script>"
        "<p onclick=\"alert(1)\">Klick</p>"
        "<iframe src=\"https://evil.example.com\"></iframe>"
    )
    r = client.put(
        "/api/cockpit/document-drafts/hygieneplan",
        json={"content_html": evil},
    )
    assert r.status_code == 200, r.text
    stored = r.json()["content_html"]
    assert "<script" not in stored
    assert "onclick" not in stored
    assert "<iframe" not in stored
    # Erlaubter Inhalt bleibt erhalten
    assert "<p>OK</p>" in stored
    assert "Klick" in stored


def test_put_rejects_javascript_href(client, onboarded_org):
    """``href=\"javascript:…\"`` darf nicht persistiert werden."""
    payload = '<p><a href="javascript:alert(1)">x</a></p>'
    r = client.put(
        "/api/cockpit/document-drafts/hygieneplan",
        json={"content_html": payload},
    )
    assert r.status_code == 200, r.text
    stored = r.json()["content_html"]
    assert "javascript:" not in stored


def test_pflegekraft_cannot_write_draft(client, onboarded_org):
    """Welle-2-Review: Pflegekraefte duerfen Drafts NICHT mehr ueberschreiben."""
    invite = client.post(
        "/api/org/members/invite",
        json={
            "email": "draftkraft@muster.de",
            "first_name": "Pia",
            "last_name": "Kraft",
            "role": "pflegekraft",
            "password": "verysecret123",
        },
    )
    assert invite.status_code == 201, invite.text

    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as c2:
        login = c2.post(
            "/auth/login",
            json={"email": "draftkraft@muster.de", "password": "verysecret123"},
        )
        assert login.status_code == 200, login.text
        # GET ist erlaubt
        r_get = c2.get("/api/cockpit/document-drafts/hygieneplan")
        assert r_get.status_code == 200
        # PUT verboten
        r_put = c2.put(
            "/api/cockpit/document-drafts/hygieneplan",
            json={"content_html": "<p>geklaut</p>"},
        )
        assert r_put.status_code == 403


def test_start_html_liefert_befuellte_vorlage(client, onboarded_org):
    """R17: Drawer-CTA → Editor startet mit der befüllten Vorlage, nicht leer."""
    r = client.get("/api/cockpit/document-drafts/hygieneplan/start-html")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["template_key"] == "hygieneplan"
    assert body["titel"]
    html = body["content_html"]
    assert len(html) > 500
    # Reines Inhalts-Fragment: kein Voll-Dokument, kein Briefkopf-Chrome —
    # der Editor zeigt den Quelltext, Render-Chrome kommt vom Preview-Pfad.
    assert "<body" not in html.lower()
    # Sanitizer (Tiptap-Allowlist) flacht section/div — Struktur bleibt als h1/h2
    assert "<h2" in html.lower()
    assert "version-string" not in html
    assert "doc-header" not in html


def test_preview_wrap_haengt_dokument_look_an_fragmente():
    """Editor-Fragmente bekommen base.css + doc-content; Voll-Dokumente nicht."""
    from app.services.draft_preview_service import _wrap_fragment

    wrapped = _wrap_fragment("<section><h2>1. Zweck</h2></section>")
    assert wrapped.startswith("<!DOCTYPE html>")
    assert 'class="doc-content"' in wrapped
    assert "<style>" in wrapped and len(wrapped) > 2000  # base.css eingebettet

    full = "<html><body><p>Altbestand</p></body></html>"
    assert _wrap_fragment(full) == full


def test_start_html_unbekanntes_template_404(client, onboarded_org):
    r = client.get("/api/cockpit/document-drafts/gibt-es-nicht/start-html")
    assert r.status_code == 404
