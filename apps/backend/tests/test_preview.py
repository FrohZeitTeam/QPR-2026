"""Tests für die Demo-Online-Vorschau (PDF → Seiten-Bilder).

Testet:
- GET /{doc_id}/preview  → { "page_count": int } für generierte Dokumente
- GET /{doc_id}/preview/{page} → 200, image/png, PNG-Magic für generierte Dokumente
- GET /{doc_id}/preview/{page} → 404 bei ungültiger Seite
- GET /{doc_id}/preview → 404 für nicht-generierte (hochgeladene) Dokumente
- GET /{doc_id}/download → 403 im Demo für generierte Dokumente
- GET /{doc_id}/download → 200 attachment im bezahlten Tarif
- GET /{doc_id}/download → 200 für hochgeladene Dokumente auch im Demo (unverändert)
"""

from __future__ import annotations

import pytest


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


def _set_org_tier(db_session, org_id: int, tier: str) -> None:
    from app.models.organization import Organization

    org = db_session.query(Organization).filter(Organization.id == org_id).first()
    assert org is not None, f"Org {org_id} nicht gefunden"
    org.subscription_tier = tier
    db_session.commit()


def _get_org_id(client) -> int:
    r = client.get("/api/org")
    assert r.status_code == 200, r.text
    return r.json()["id"]


def _generate_doc(client) -> int:
    """Generiert einen Hygieneplan und gibt die doc_id zurück."""
    r = client.post(
        "/api/generator/generate",
        json={"template_id": "hygieneplan", "context": {"leitung_name": "Maria Klein"}},
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _upload_doc(client) -> int:
    """Lädt ein Fake-PDF hoch und gibt die doc_id zurück."""
    r = client.post(
        "/api/documents",
        data={"title": "Upload Test", "doc_type": "sonstiges"},
        files={"file": ("test.pdf", b"%PDF-1.4 fake", "application/pdf")},
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


# ─── preview info ─────────────────────────────────────────────────────────────


@_weasy
def test_preview_info_generated_doc_returns_page_count(client, onboarded_org):
    """Generiertes Dokument → GET /preview liefert page_count >= 1."""
    doc_id = _generate_doc(client)
    r = client.get(f"/api/documents/{doc_id}/preview")
    assert r.status_code == 200, r.text
    data = r.json()
    assert "page_count" in data, f"Erwarte 'page_count' in Response, got: {data}"
    assert data["page_count"] >= 1, f"Erwarte mindestens 1 Seite, got: {data['page_count']}"


def test_preview_info_uploaded_doc_returns_404(client, onboarded_org):
    """Nicht-generiertes (hochgeladenes) Dokument → GET /preview liefert 404."""
    doc_id = _upload_doc(client)
    r = client.get(f"/api/documents/{doc_id}/preview")
    assert r.status_code == 404, r.text


def test_preview_info_nonexistent_doc_returns_404(client, onboarded_org):
    """Nicht existentes Dokument → GET /preview liefert 404."""
    r = client.get("/api/documents/999999/preview")
    assert r.status_code == 404, r.text


# ─── preview page image ───────────────────────────────────────────────────────


@_weasy
def test_preview_page_0_returns_png(client, onboarded_org):
    """GET /{doc_id}/preview/0 → 200, Content-Type image/png, PNG-Magic."""
    doc_id = _generate_doc(client)
    r = client.get(f"/api/documents/{doc_id}/preview/0")
    assert r.status_code == 200, r.text
    ct = r.headers.get("content-type", "")
    assert "image/png" in ct, f"Erwarte image/png, got: {ct}"
    # PNG-Magic: \x89PNG
    assert r.content[:4] == b"\x89PNG", "Response-Bytes müssen mit PNG-Magic beginnen"


@_weasy
def test_preview_page_has_no_store_cache_header(client, onboarded_org):
    """Preview-Seite → Cache-Control: no-store."""
    doc_id = _generate_doc(client)
    r = client.get(f"/api/documents/{doc_id}/preview/0")
    assert r.status_code == 200, r.text
    cc = r.headers.get("cache-control", "")
    assert "no-store" in cc.lower(), f"Erwarte 'no-store' in Cache-Control, got: {cc}"


@_weasy
def test_preview_invalid_page_returns_404(client, onboarded_org):
    """Ungültige Seite (z. B. 9999) → 404."""
    doc_id = _generate_doc(client)
    r = client.get(f"/api/documents/{doc_id}/preview/9999")
    assert r.status_code == 404, r.text


@_weasy
def test_preview_negative_page_returns_404(client, onboarded_org):
    """Negative Seitenzahl → 404."""
    doc_id = _generate_doc(client)
    # FastAPI gibt -1 als int durch — der Handler muss 404 liefern
    r = client.get(f"/api/documents/{doc_id}/preview/-1")
    assert r.status_code == 404, r.text


def test_preview_page_uploaded_doc_returns_404(client, onboarded_org):
    """Nicht-generiertes Dokument → GET /preview/0 liefert 404."""
    doc_id = _upload_doc(client)
    r = client.get(f"/api/documents/{doc_id}/preview/0")
    assert r.status_code == 404, r.text


# ─── download: Demo-Sperre für generierte Dokumente ──────────────────────────


@_weasy
def test_download_demo_generated_returns_403(client, onboarded_org, db_session):
    """Demo-Tarif → Download generiertes Dokument → 403."""
    doc_id = _generate_doc(client)
    org_id = _get_org_id(client)
    _set_org_tier(db_session, org_id, "demo")

    dl = client.get(f"/api/documents/{doc_id}/download")
    assert dl.status_code == 403, dl.text
    detail = dl.json().get("detail", "")
    assert "Vorschau" in detail, f"Erwarte Hinweis auf Vorschau, got: {detail}"


@_weasy
def test_download_pilot_generated_returns_403(client, onboarded_org):
    """Pilot-Tarif (Default) → Download generiertes Dokument → 403."""
    doc_id = _generate_doc(client)
    # pilot ist Default aus Onboarding — kein explizites Setzen nötig
    dl = client.get(f"/api/documents/{doc_id}/download")
    assert dl.status_code == 403, dl.text


@_weasy
def test_download_paid_generated_returns_200_attachment(client, onboarded_org, db_session):
    """Bezahlter Tarif → Download generiertes Dokument → 200 + attachment."""
    doc_id = _generate_doc(client)
    org_id = _get_org_id(client)
    _set_org_tier(db_session, org_id, "paid")

    dl = client.get(f"/api/documents/{doc_id}/download")
    assert dl.status_code == 200, dl.text
    assert dl.content[:5] == b"%PDF-", "Erwartet gültiges PDF"
    cd = dl.headers.get("content-disposition", "")
    assert "attachment" in cd.lower(), f"Erwartet 'attachment', got: {cd}"


def test_download_demo_uploaded_returns_200(client, onboarded_org, db_session):
    """Demo-Tarif → Download hochgeladenes (nicht-generiertes) Dokument → 200 (unverändert)."""
    doc_id = _upload_doc(client)
    org_id = _get_org_id(client)
    _set_org_tier(db_session, org_id, "demo")

    dl = client.get(f"/api/documents/{doc_id}/download")
    assert dl.status_code == 200, dl.text
