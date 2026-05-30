"""Tests für die Vorab-Vorschau einer Generator-Vorlage (Issue #233).

Verifiziert:
- Endpoint liefert 200 + Content-Type image/png.
- Cache-Status-Header (X-Preview-Cache: HIT/MISS) wird gesetzt; 2. Aufruf HIT.
- Unbekannte Template-ID → 404.
- 1a-only-Vorlage für 1b-Org → 404 (Prüfteil-Gate).
- Render-Fehler im document_generator → 503 + freundliche Detail-Message
  (Best-effort-Fallback, das Frontend-Modal zeigt darauf den Hinweis-Text).
"""

from __future__ import annotations

import pytest

from app.services import preview_cache


def _weasyprint_ok() -> bool:
    try:
        import weasyprint  # noqa: F401
        return True
    except Exception:
        return False


_weasy = pytest.mark.skipif(
    not _weasyprint_ok(),
    reason="WeasyPrint-Systembibliotheken nicht verfügbar (lokal: DYLD_FALLBACK_LIBRARY_PATH setzen)",
)


@pytest.fixture(autouse=True)
def _clear_preview_cache():
    """Cache vor und nach jedem Test leeren — Isolation gegenüber anderen Suiten."""
    preview_cache.clear()
    yield
    preview_cache.clear()


# ─── Smoke ────────────────────────────────────────────────────────────────────


@_weasy
def test_template_preview_smoke_returns_png(client, onboarded_org):
    """200 + image/png + nicht-leerer Body + MISS beim ersten Aufruf."""
    r = client.get("/api/generator/templates/hygieneplan/preview")
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("image/png")
    assert r.headers.get("X-Preview-Cache") == "MISS"
    # PNG-Magic-Bytes
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n"
    assert int(r.headers["content-length"]) == len(r.content)


@_weasy
def test_template_preview_second_call_hits_cache(client, onboarded_org):
    """Zweiter Aufruf derselben Vorlage durch dieselbe Org → HIT."""
    r1 = client.get("/api/generator/templates/hygieneplan/preview")
    assert r1.status_code == 200, r1.text
    assert r1.headers.get("X-Preview-Cache") == "MISS"

    r2 = client.get("/api/generator/templates/hygieneplan/preview")
    assert r2.status_code == 200, r2.text
    assert r2.headers.get("X-Preview-Cache") == "HIT"
    assert r2.content == r1.content


# ─── Fehlerfälle ──────────────────────────────────────────────────────────────


def test_template_preview_unknown_template_404(client, onboarded_org):
    """Unbekannte Template-ID → 404 (kein Render-Versuch)."""
    r = client.get("/api/generator/templates/gibtsnicht/preview")
    assert r.status_code == 404, r.text


def test_template_preview_1a_only_blocked_for_1b(second_org_client):
    """1b-Org darf 1a-spezifische Vorlage nicht vorab anschauen → 404."""
    r = second_org_client.get("/api/generator/templates/pflegeplanung/preview")
    assert r.status_code == 404, r.text


def test_template_preview_render_failure_returns_503(client, onboarded_org, monkeypatch):
    """Schlägt der Render fehl, antwortet der Endpoint mit 503 + Detail —
    Modal zeigt darauf den freundlichen Hinweis 'Vorschau gerade nicht verfügbar'."""
    from app.api import generator as gen_api

    def _boom(*_a, **_kw):
        raise RuntimeError("weasyprint kaputt")

    monkeypatch.setattr(gen_api.document_generator, "render_preview_page_png", _boom)

    r = client.get("/api/generator/templates/hygieneplan/preview")
    assert r.status_code == 503, r.text
    assert "nicht verfügbar" in r.json()["detail"].lower()


def test_template_preview_requires_auth(client):
    """Ohne Onboarding/Session → 401/403 (auf jeden Fall NICHT 200/500)."""
    r = client.get("/api/generator/templates/hygieneplan/preview")
    assert r.status_code in (401, 403), r.text
