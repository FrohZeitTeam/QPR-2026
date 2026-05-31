"""Tests für die Live-PDF-Vorschau bei Tipp-Pause (Issue #268).

Endpoint: POST /api/cockpit/document-drafts/{template_key}/preview-pdf

Verifiziert:
* Erfolgreicher Render → application/pdf, X-Preview-Cache: MISS, %PDF-Header.
* Wiederholter Aufruf mit identischem Body → Cache-Hit (kein zweiter
  WeasyPrint-Lauf), X-Preview-Cache: HIT.
* Rate-Limit (30 / Std / Org) → 31. Render-Request gibt 429.
* Unbekannter template_key → 404 (auch ohne WeasyPrint).
* 5-MB-Body-Limit → 413.
* Auth: ohne Login → 401.
"""

from __future__ import annotations

import pytest

from app.services import draft_preview_service


def _weasyprint_available() -> bool:
    try:
        import weasyprint  # noqa: F401

        # Importieren reicht nicht — write_pdf() lädt zur Laufzeit C-Libs nach.
        # Wir machen einen Minimal-Render-Versuch.
        weasyprint.HTML(string="<p>x</p>").write_pdf()
        return True
    except Exception:
        return False


_weasy = pytest.mark.skipif(
    not _weasyprint_available(),
    reason="WeasyPrint-Systembibliotheken nicht verfügbar (lokal: DYLD_FALLBACK_LIBRARY_PATH setzen).",
)


@pytest.fixture(autouse=True)
def _reset_state():
    """Isolation: vor und nach jedem Test Cache und Rate-Buckets leeren."""
    draft_preview_service.clear_cache()
    draft_preview_service.reset_rate_limit()
    yield
    draft_preview_service.clear_cache()
    draft_preview_service.reset_rate_limit()


_VALID_TEMPLATE = "hygieneplan"  # liegt in document_generator.REGISTRY
_SAMPLE_HTML = (
    "<!doctype html><html><head><meta charset='utf-8'>"
    "<title>Preview</title></head><body><h1>Hygieneplan</h1>"
    "<p>Live-Vorschau-Test.</p></body></html>"
)


# ─── 404 / 413 / Auth — funktionieren auch ohne WeasyPrint ────────────────────


def test_preview_unknown_template_returns_404(client, onboarded_org):
    r = client.post(
        "/api/cockpit/document-drafts/voellig-erfunden/preview-pdf",
        json={"content_html": _SAMPLE_HTML},
    )
    assert r.status_code == 404, r.text
    assert "template_key" in r.json()["detail"].lower()


def test_preview_body_too_large_returns_413(client, onboarded_org):
    huge = "x" * (draft_preview_service.MAX_CONTENT_BYTES + 1)
    r = client.post(
        f"/api/cockpit/document-drafts/{_VALID_TEMPLATE}/preview-pdf",
        json={"content_html": huge},
    )
    assert r.status_code == 413, r.text


def test_preview_requires_auth(client):
    # Ohne onboarded_org-Fixture → kein Cookie.
    r = client.post(
        f"/api/cockpit/document-drafts/{_VALID_TEMPLATE}/preview-pdf",
        json={"content_html": _SAMPLE_HTML},
    )
    assert r.status_code == 401, r.text


# ─── Render / Cache / Rate-Limit — WeasyPrint nötig ───────────────────────────


@_weasy
def test_preview_post_renders_pdf(client, onboarded_org):
    r = client.post(
        f"/api/cockpit/document-drafts/{_VALID_TEMPLATE}/preview-pdf",
        json={"content_html": _SAMPLE_HTML},
    )
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("application/pdf")
    assert r.headers.get("X-Preview-Cache") == "MISS"
    # PDF-Magic-Byte – minimaler Smoke-Check, dass es wirklich ein PDF ist.
    assert r.content.startswith(b"%PDF"), r.content[:16]


@_weasy
def test_preview_second_call_hits_cache(client, onboarded_org, monkeypatch):
    """Identischer Body → zweiter Aufruf rendert NICHT erneut (HIT)."""
    counter = {"n": 0}
    real_render = draft_preview_service.render_html_to_pdf

    def _counting(html: str) -> bytes:
        counter["n"] += 1
        return real_render(html)

    monkeypatch.setattr(draft_preview_service, "render_html_to_pdf", _counting)
    # Auch im API-Modul ersetzen (es importiert das ganze Modul, also reicht
    # der setattr oben – der Lookup geht über ``draft_preview_service.render_html_to_pdf``).

    url = f"/api/cockpit/document-drafts/{_VALID_TEMPLATE}/preview-pdf"

    r1 = client.post(url, json={"content_html": _SAMPLE_HTML})
    assert r1.status_code == 200, r1.text
    assert r1.headers.get("X-Preview-Cache") == "MISS"
    assert counter["n"] == 1

    r2 = client.post(url, json={"content_html": _SAMPLE_HTML})
    assert r2.status_code == 200, r2.text
    assert r2.headers.get("X-Preview-Cache") == "HIT"
    assert counter["n"] == 1, f"WeasyPrint wurde erneut gerufen (n={counter['n']})"
    assert r1.content == r2.content


@_weasy
def test_preview_rate_limit_hits_after_30_renders(client, onboarded_org, monkeypatch):
    """31. echter Render in einer Stunde → 429.

    Cache umgehen wir, indem wir bei jedem Request einen anderen HTML-Body
    senden – sonst zählt der Counter wegen Cache-Hits gar nicht hoch.
    Außerdem stubben wir den Renderer, damit der Test schnell bleibt.
    """
    monkeypatch.setattr(
        draft_preview_service, "render_html_to_pdf", lambda html: b"%PDF-stub"
    )

    url = f"/api/cockpit/document-drafts/{_VALID_TEMPLATE}/preview-pdf"

    # 30 erlaubte Renders
    for i in range(draft_preview_service.RATE_LIMIT_PER_HOUR):
        r = client.post(url, json={"content_html": f"<p>variant {i}</p>"})
        assert r.status_code == 200, (i, r.text)

    # 31. → 429
    r_over = client.post(url, json={"content_html": "<p>one too many</p>"})
    assert r_over.status_code == 429, r_over.text
    assert "limit" in r_over.json()["detail"].lower()


@_weasy
def test_preview_cache_hit_does_not_consume_rate_budget(
    client, onboarded_org, monkeypatch
):
    """Cache-Hits zählen NICHT gegen das Rate-Limit – sonst dreht jeder
    Tipp-Pause-Doppelklick den Counter unnötig hoch."""
    monkeypatch.setattr(
        draft_preview_service, "render_html_to_pdf", lambda html: b"%PDF-stub"
    )

    url = f"/api/cockpit/document-drafts/{_VALID_TEMPLATE}/preview-pdf"

    # Erster Call: MISS, zählt
    r1 = client.post(url, json={"content_html": _SAMPLE_HTML})
    assert r1.status_code == 200
    assert r1.headers.get("X-Preview-Cache") == "MISS"

    # 200 weitere Calls mit identischem Body → alle HIT, zählen NICHT.
    for _ in range(200):
        r = client.post(url, json={"content_html": _SAMPLE_HTML})
        assert r.status_code == 200
        assert r.headers.get("X-Preview-Cache") == "HIT"


# ─── Welle-2-Review: Cache ist org-gescoped ────────────────────────────────


def test_cache_is_org_scoped(client, onboarded_org, second_org_client, monkeypatch):
    """Org A und Org B mit identischem HTML teilen den Cache NICHT.

    Vor dem Fix nutzte ``_cache_key`` nur ``template_key + sha256(html)`` —
    zwei Orgs mit demselben Inhalt landeten im selben Cache-Eintrag.
    Jetzt ist ``org_id`` Pflicht-Bestandteil des Keys.
    """
    monkeypatch.setattr(
        draft_preview_service, "render_html_to_pdf", lambda html: b"%PDF-stub"
    )

    url = f"/api/cockpit/document-drafts/{_VALID_TEMPLATE}/preview-pdf"
    body = {"content_html": _SAMPLE_HTML}

    # Org A: MISS (Renderer wird gerufen)
    r_a = client.post(url, json=body)
    assert r_a.status_code == 200
    assert r_a.headers.get("X-Preview-Cache") == "MISS"

    # Org B mit *identischem* Body: MUSS ebenfalls MISS sein — sonst teilt sie
    # sich den Eintrag mit Org A.
    r_b = second_org_client.post(url, json=body)
    assert r_b.status_code == 200, r_b.text
    assert r_b.headers.get("X-Preview-Cache") == "MISS"

    # Erst der ZWEITE Aufruf der gleichen Org liefert HIT.
    r_a2 = client.post(url, json=body)
    assert r_a2.headers.get("X-Preview-Cache") == "HIT"
