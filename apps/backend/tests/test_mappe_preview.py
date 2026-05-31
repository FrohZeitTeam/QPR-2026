"""Tests Live-PDF-Vorschau der Mappe (Issue #271).

Deckt:
  * Endpoint liefert PDF-Bytes mit korrektem MIME
  * Cache greift bei unverändertem Zustand (X-Mappe-Preview-Cache=hit)
  * Cache invalidiert nach Upload eines neuen Dokuments
  * Rate-Limit (max 10/h pro Org) auf Cache-Misses
  * Tenant-Isolation: Org B sieht NICHT die Mappe von Org A (eigene Org)
  * Auth: ohne Login → 401
"""

from __future__ import annotations

import io

from app.services import mappe_preview_cache


def _make_pdf_bytes() -> bytes:
    """Echtes mini-PDF (ReportLab) — damit der Mappe-Build den Beleg einbettet."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Helvetica", 12)
    c.drawString(72, 720, "Preview-Test-Dokument")
    c.showPage()
    c.save()
    return buf.getvalue()


def _upload(client, *, title="Beleg", qb_key="QB1"):
    return client.post(
        "/api/documents",
        files={"file": ("preview.pdf", io.BytesIO(_make_pdf_bytes()), "application/pdf")},
        data={"title": title, "doc_type": "sonstiges", "qb_key": qb_key},
    )


# ── Endpoint-Grundverhalten ─────────────────────────────────────────────────


def test_preview_returns_pdf(client, onboarded_org):
    mappe_preview_cache.reset_all()
    assert _upload(client, title="Beleg A").status_code == 201

    resp = client.get("/api/mappe/preview-pdf")
    assert resp.status_code == 200, resp.text
    assert resp.headers["content-type"].startswith("application/pdf")
    # Magic-Bytes: echtes PDF
    assert resp.content[:5] == b"%PDF-"
    # Erster Aufruf = Miss
    assert resp.headers.get("X-Mappe-Preview-Cache") == "miss"


def test_preview_returns_pdf_even_without_uploads(client, onboarded_org):
    """Auch ohne Belege liefert die Vorschau Cover+TOC (leerer Stand)."""
    mappe_preview_cache.reset_all()
    resp = client.get("/api/mappe/preview-pdf")
    assert resp.status_code == 200
    assert resp.content[:5] == b"%PDF-"


# ── Cache ───────────────────────────────────────────────────────────────────


def test_preview_hits_cache_on_second_call(client, onboarded_org):
    mappe_preview_cache.reset_all()
    assert _upload(client, title="Beleg A").status_code == 201

    first = client.get("/api/mappe/preview-pdf")
    assert first.status_code == 200
    assert first.headers["X-Mappe-Preview-Cache"] == "miss"

    second = client.get("/api/mappe/preview-pdf")
    assert second.status_code == 200
    assert second.headers["X-Mappe-Preview-Cache"] == "hit"
    # Cache-Treffer = exakt dieselben Bytes
    assert second.content == first.content


def test_preview_cache_invalidates_after_upload(client, onboarded_org):
    mappe_preview_cache.reset_all()
    assert _upload(client, title="Beleg A").status_code == 201
    first = client.get("/api/mappe/preview-pdf")
    assert first.status_code == 200

    # Neues Dokument → state-Hash ändert sich → nächster Aufruf ist Miss
    assert _upload(client, title="Beleg B", qb_key="QB2").status_code == 201
    second = client.get("/api/mappe/preview-pdf")
    assert second.status_code == 200
    assert second.headers["X-Mappe-Preview-Cache"] == "miss"


# ── Rate-Limit ──────────────────────────────────────────────────────────────


def test_preview_rate_limit_blocks_after_max(client, onboarded_org, monkeypatch):
    mappe_preview_cache.reset_all()
    # Cache deaktivieren wir nicht — wir invalidieren stattdessen pro Schleife,
    # damit jeder Aufruf ein Miss ist und das Rate-Limit greift.
    org_id = onboarded_org["org_id"]

    # Maximales Limit ausschöpfen
    for _ in range(mappe_preview_cache.RATE_LIMIT_MAX_PER_HOUR):
        mappe_preview_cache.invalidate(org_id)
        resp = client.get("/api/mappe/preview-pdf")
        assert resp.status_code == 200

    # Nächster Aufruf nach Cache-Invalidation → 429
    mappe_preview_cache.invalidate(org_id)
    resp = client.get("/api/mappe/preview-pdf")
    assert resp.status_code == 429
    assert "Vorschau" in resp.json()["detail"]


def test_preview_cache_hits_dont_count_against_rate_limit(client, onboarded_org):
    """Cache-Treffer sind kostenlos; sie dürfen das Rate-Limit nicht erschöpfen."""
    mappe_preview_cache.reset_all()
    # Erster Aufruf = Miss → 1 Hit im Bucket
    resp = client.get("/api/mappe/preview-pdf")
    assert resp.status_code == 200
    assert resp.headers["X-Mappe-Preview-Cache"] == "miss"

    # 20× Cache-Treffer → kein Aufschlag aufs Rate-Limit
    for _ in range(20):
        resp = client.get("/api/mappe/preview-pdf")
        assert resp.status_code == 200
        assert resp.headers["X-Mappe-Preview-Cache"] == "hit"


# ── Auth / Tenant-Isolation ─────────────────────────────────────────────────


def test_preview_requires_auth(client):
    """Ohne Login → 401."""
    mappe_preview_cache.reset_all()
    resp = client.get("/api/mappe/preview-pdf")
    assert resp.status_code == 401


def test_preview_isolated_per_org(client, onboarded_org, second_org_client):
    """Org B baut ihre eigene (leere oder eigene) Mappe — sieht NICHT Org A."""
    mappe_preview_cache.reset_all()
    # Org A: Upload + Vorschau
    assert _upload(client, title="GeheimerBelegA").status_code == 201
    a = client.get("/api/mappe/preview-pdf")
    assert a.status_code == 200

    # Org B: separater Client, eigene Cookie-Jar
    b = second_org_client.get("/api/mappe/preview-pdf")
    assert b.status_code == 200
    # Echter Tenant-Test: das PDF von B darf NICHT identisch zum PDF von A sein
    # (A enthält den hochgeladenen Beleg-PDF-Stream, B nicht).
    assert b.content != a.content


# ── State-Hash (Pure-Function-Sanity) ───────────────────────────────────────


def test_state_hash_deterministic_and_change_sensitive():
    """Identische Inputs → identischer Hash; Änderung an einem Feld → neuer Hash."""
    from types import SimpleNamespace
    from datetime import date, datetime

    def _doc(**kw):
        base = dict(
            id=1, qb_key="QB1", doc_type="sonstiges", title="A", slot_key=None,
            sha256="abc", valid_from=None, valid_until=None,
            updated_at=datetime(2026, 1, 1, 12, 0, 0), status="aktiv",
        )
        base.update(kw)
        return SimpleNamespace(**base)

    h1 = mappe_preview_cache.compute_items_state_hash([_doc(), _doc(id=2, title="B")])
    h2 = mappe_preview_cache.compute_items_state_hash([_doc(id=2, title="B"), _doc()])
    # Reihenfolge im Input egal — wir sortieren intern
    assert h1 == h2

    h3 = mappe_preview_cache.compute_items_state_hash([_doc(title="A!"), _doc(id=2, title="B")])
    assert h3 != h1, "Titel-Änderung muss Hash invalidieren"

    h4 = mappe_preview_cache.compute_items_state_hash(
        [_doc(updated_at=datetime(2026, 2, 1)), _doc(id=2, title="B")]
    )
    assert h4 != h1, "updated_at-Änderung muss Hash invalidieren"
