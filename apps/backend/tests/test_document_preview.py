"""Tests für den Preview-PNG-Cache (Issue #238).

Verifiziert:
- Wiederholter Aufruf derselben Seite → 2. Mal aus Cache (Render-Counter zeigt
  nur einen echten WeasyPrint-Lauf).
- Cache-Status-Header (X-Preview-Cache: HIT/MISS) korrekt gesetzt.
- Release des Dokuments invalidiert den Cache (nächster Aufruf → MISS).
- Cache-Keys sind je (doc_id, page, render_hash) getrennt — andere Seite ⇒ MISS.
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


def _generate_doc(client) -> int:
    r = client.post(
        "/api/generator/generate",
        json={"template_id": "hygieneplan", "context": {"leitung_name": "Maria Klein"}},
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


# ─── Cache-Verhalten ──────────────────────────────────────────────────────────


@_weasy
def test_preview_page_second_call_hits_cache(client, onboarded_org, monkeypatch):
    """2. Aufruf derselben Seite → WeasyPrint wird NICHT erneut aufgerufen."""
    doc_id = _generate_doc(client)

    # Counter-Stub: zählt, wie oft render_preview_page_png aufgerufen wird.
    from app.api import documents as docs_api

    real_render = docs_api.render_preview_page_png
    counter = {"n": 0}

    def _counting(tdef, ctx, page, **kw):
        counter["n"] += 1
        return real_render(tdef, ctx, page, **kw)

    monkeypatch.setattr(docs_api, "render_preview_page_png", _counting)

    # Erster Aufruf → MISS, Render-Counter +1
    r1 = client.get(f"/api/documents/{doc_id}/preview/0")
    assert r1.status_code == 200, r1.text
    assert r1.headers.get("X-Preview-Cache") == "MISS"
    assert counter["n"] == 1

    # Zweiter Aufruf identische Seite → HIT, KEIN weiterer Render
    r2 = client.get(f"/api/documents/{doc_id}/preview/0")
    assert r2.status_code == 200, r2.text
    assert r2.headers.get("X-Preview-Cache") == "HIT"
    assert counter["n"] == 1, f"WeasyPrint wurde erneut gerufen (n={counter['n']})"

    # Bytes müssen identisch sein
    assert r1.content == r2.content


@_weasy
def test_preview_different_pages_each_render_once(client, onboarded_org, monkeypatch):
    """Cache-Key enthält 'page' — andere Seite ⇒ MISS, eigener Render."""
    doc_id = _generate_doc(client)

    from app.api import documents as docs_api

    real_render = docs_api.render_preview_page_png
    counter = {"n": 0}

    def _counting(tdef, ctx, page, **kw):
        counter["n"] += 1
        return real_render(tdef, ctx, page, **kw)

    monkeypatch.setattr(docs_api, "render_preview_page_png", _counting)

    # page 0 — MISS
    r0 = client.get(f"/api/documents/{doc_id}/preview/0")
    assert r0.status_code == 200, r0.text
    assert r0.headers.get("X-Preview-Cache") == "MISS"

    # page 0 erneut — HIT (kein zusätzlicher Render)
    r0b = client.get(f"/api/documents/{doc_id}/preview/0")
    assert r0b.headers.get("X-Preview-Cache") == "HIT"

    # Wir können nicht garantieren, dass das Dokument >1 Seiten hat —
    # daher nur weiter, wenn page 1 existiert.
    meta = client.get(f"/api/documents/{doc_id}/preview").json()
    if meta["page_count"] >= 2:
        before = counter["n"]
        r1 = client.get(f"/api/documents/{doc_id}/preview/1")
        assert r1.status_code == 200, r1.text
        assert r1.headers.get("X-Preview-Cache") == "MISS"
        assert counter["n"] == before + 1


def test_preview_cache_invalidate_helper():
    """Unit-Test ohne HTTP/WeasyPrint — invalidate() entfernt alle Einträge eines Docs."""
    preview_cache.put(42, 0, "h1", b"\x89PNGfoo")
    preview_cache.put(42, 1, "h1", b"\x89PNGbar")
    preview_cache.put(43, 0, "h2", b"\x89PNGbaz")

    assert preview_cache.size() == 3
    assert preview_cache.get(42, 0, "h1") == b"\x89PNGfoo"

    removed = preview_cache.invalidate(42)
    assert removed == 2
    assert preview_cache.get(42, 0, "h1") is None
    assert preview_cache.get(42, 1, "h1") is None
    # Anderes Doc bleibt unangetastet
    assert preview_cache.get(43, 0, "h2") == b"\x89PNGbaz"


def test_preview_cache_hash_changes_on_doc_mutation(db_session):
    """compute_render_hash() reagiert auf Version/Status — verhindert Stale-Reads."""

    class _DocStub:
        def __init__(self, **kw):
            self.__dict__.update(kw)

    base = dict(
        generator_template_id="hygieneplan",
        version=1,
        status="entwurf",
        updated_at="2026-01-01T00:00:00",
    )
    ctx = {"leitung_name": "Maria"}

    h1 = preview_cache.compute_render_hash(_DocStub(**base), ctx)
    h2 = preview_cache.compute_render_hash(_DocStub(**base), ctx)
    assert h1 == h2, "Identisches Input → identischer Hash (Determinismus)"

    bumped_version = dict(base, version=2)
    h_v2 = preview_cache.compute_render_hash(_DocStub(**bumped_version), ctx)
    assert h_v2 != h1, "Neue Version → neuer Hash"

    released = dict(base, status="freigegeben")
    h_rel = preview_cache.compute_render_hash(_DocStub(**released), ctx)
    assert h_rel != h1, "Status-Wechsel → neuer Hash (Watermark-Sicht ändert sich)"

    other_ctx = preview_cache.compute_render_hash(_DocStub(**base), {"leitung_name": "Klaus"})
    assert other_ctx != h1, "Anderer Render-Kontext → anderer Hash"
