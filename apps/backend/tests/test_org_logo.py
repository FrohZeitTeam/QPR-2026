"""Tests für die Logo-Upload-Härtung (Issue be-sec-01).

Fokus:
* SVG mit ``<script>``/``<foreignObject>`` wird abgelehnt oder zumindest
  vollständig herausgefiltert — niemals in der gespeicherten data:-URL landen.
* Client-content_type wird NICHT geglaubt: ein als ``image/png`` deklariertes
  SVG mit Script-Inhalt kommt nicht durch.
* Echtes PNG geht weiterhin durch (Bestandskompatibilität).
* WeasyPrint url_fetcher blockt nicht-erlaubte Schemata (Unit-Test ohne PDF).
"""

from __future__ import annotations

import base64

import pytest


# ── Test-Fixtures: bekannte Magic-Byte-Materialien ──────────────────────────

# Echtes 1x1-PNG (transparent) — hinreichend lang für libmagic.
_PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
)

# Minimales sauberes SVG-Logo.
_CLEAN_SVG = (
    b'<?xml version="1.0" encoding="UTF-8"?>'
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
    b'<rect x="0" y="0" width="10" height="10" fill="#f00"/>'
    b"</svg>"
)

# Bösartiges SVG mit Script.
_EVIL_SVG_SCRIPT = (
    b'<?xml version="1.0" encoding="UTF-8"?>'
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
    b'<script>alert(1)</script>'
    b'<rect x="0" y="0" width="10" height="10" fill="#0f0"/>'
    b"</svg>"
)

# Bösartiges SVG mit foreignObject (HTML-Embedding).
_EVIL_SVG_FOREIGN = (
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
    b'<foreignObject width="10" height="10">'
    b'<body xmlns="http://www.w3.org/1999/xhtml"><iframe src="http://evil.tld"/></body>'
    b'</foreignObject>'
    b'<circle cx="5" cy="5" r="4"/>'
    b'</svg>'
)

# SVG mit externem image-href (SSRF-Vektor).
_EVIL_SVG_EXTERNAL_IMAGE = (
    b'<svg xmlns="http://www.w3.org/2000/svg" '
    b'xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 10 10">'
    b'<image xlink:href="http://internal/secret.png" width="10" height="10"/>'
    b'<rect x="0" y="0" width="10" height="10" fill="#00f"/>'
    b'</svg>'
)

# SVG mit onload-Handler am Root.
_EVIL_SVG_ONLOAD = (
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" onload="alert(1)">'
    b'<rect x="0" y="0" width="10" height="10"/>'
    b'</svg>'
)


# ── Sanitizer-Unit-Tests (ohne FastAPI) ─────────────────────────────────────


def test_detect_mime_png():
    from app.services.logo_sanitizer import detect_mime
    assert detect_mime(_PNG_1X1) == "image/png"


def test_detect_mime_svg():
    from app.services.logo_sanitizer import detect_mime
    assert detect_mime(_CLEAN_SVG) == "image/svg+xml"


def test_detect_mime_jpeg_header():
    from app.services.logo_sanitizer import detect_mime
    jpeg = b"\xff\xd8\xff\xe0" + b"\x00" * 200
    assert detect_mime(jpeg) == "image/jpeg"


def test_detect_mime_unknown_returns_none():
    from app.services.logo_sanitizer import detect_mime
    assert detect_mime(b"PK\x03\x04hello world this is a zip") is None
    assert detect_mime(b"") is None


def test_sanitize_svg_removes_script():
    from app.services.logo_sanitizer import sanitize_svg
    out = sanitize_svg(_EVIL_SVG_SCRIPT)
    assert b"<script" not in out
    assert b"alert" not in out
    # Harmloser Rest bleibt erhalten.
    assert b"rect" in out


def test_sanitize_svg_removes_foreign_object():
    from app.services.logo_sanitizer import sanitize_svg
    out = sanitize_svg(_EVIL_SVG_FOREIGN)
    assert b"foreignObject" not in out
    assert b"iframe" not in out
    assert b"evil.tld" not in out


def test_sanitize_svg_removes_external_image():
    from app.services.logo_sanitizer import sanitize_svg
    out = sanitize_svg(_EVIL_SVG_EXTERNAL_IMAGE)
    # <image>-Element steht NICHT auf der Whitelist → komplett raus.
    assert b"<image" not in out
    assert b"internal/secret" not in out


def test_sanitize_svg_removes_onload():
    from app.services.logo_sanitizer import sanitize_svg
    out = sanitize_svg(_EVIL_SVG_ONLOAD)
    assert b"onload" not in out


def test_sanitize_svg_passes_clean_logo():
    from app.services.logo_sanitizer import sanitize_svg
    out = sanitize_svg(_CLEAN_SVG)
    assert b"<svg" in out
    assert b"rect" in out
    assert b"fill" in out


def test_sanitize_svg_rejects_non_svg_root():
    from app.services.logo_sanitizer import SvgSanitizeError, sanitize_svg
    with pytest.raises(SvgSanitizeError):
        sanitize_svg(b"<html><body>hi</body></html>")


# ── End-to-End-Tests via FastAPI-TestClient ─────────────────────────────────


def _upload(client, content: bytes, filename: str, declared_mime: str):
    return client.post(
        "/api/org/logo",
        files={"file": (filename, content, declared_mime)},
    )


def test_upload_clean_png(client, onboarded_org):
    r = _upload(client, _PNG_1X1, "logo.png", "image/png")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["has_logo"] is True


def test_upload_clean_svg_strips_nothing(client, onboarded_org):
    r = _upload(client, _CLEAN_SVG, "logo.svg", "image/svg+xml")
    assert r.status_code == 200, r.text
    # data-URL holen und Inhalt dekodieren
    r2 = client.get("/api/org/logo")
    assert r2.status_code == 200
    data_url = r2.json()["logo_data_url"]
    assert data_url.startswith("data:image/svg+xml;base64,")
    payload = base64.b64decode(data_url.split(",", 1)[1])
    assert b"<svg" in payload
    assert b"rect" in payload


def test_upload_svg_with_script_strips_script(client, onboarded_org):
    """Sicherheits-Kern: ein SVG mit ``<script>`` darf nach Sanitisierung
    KEINE Script-Tags mehr enthalten (oder die Annahme wird verweigert)."""
    r = _upload(client, _EVIL_SVG_SCRIPT, "evil.svg", "image/svg+xml")
    # Entweder 400 (verweigert) ODER 200 und Payload ist gefiltert.
    if r.status_code == 200:
        r2 = client.get("/api/org/logo")
        payload = base64.b64decode(r2.json()["logo_data_url"].split(",", 1)[1])
        assert b"<script" not in payload
        assert b"alert" not in payload
    else:
        assert r.status_code == 400, r.text


def test_upload_svg_with_foreign_object_strips_it(client, onboarded_org):
    r = _upload(client, _EVIL_SVG_FOREIGN, "evil.svg", "image/svg+xml")
    assert r.status_code == 200, r.text
    r2 = client.get("/api/org/logo")
    payload = base64.b64decode(r2.json()["logo_data_url"].split(",", 1)[1])
    assert b"foreignObject" not in payload
    assert b"iframe" not in payload
    assert b"evil.tld" not in payload


def test_upload_svg_disguised_as_png_via_content_type(client, onboarded_org):
    """Client kann nicht durch ``Content-Type: image/png`` einen XSS-SVG
    einschmuggeln — Magic-Bytes entscheiden, nicht der Client-Header."""
    r = _upload(client, _EVIL_SVG_SCRIPT, "innocent.png", "image/png")
    # Akzeptiert → muss als SVG erkannt und gefiltert sein.
    # Oder direkt abgelehnt (auch ok, defense-in-depth).
    if r.status_code == 200:
        r2 = client.get("/api/org/logo")
        data_url = r2.json()["logo_data_url"]
        assert data_url.startswith("data:image/svg+xml;base64,"), data_url[:40]
        payload = base64.b64decode(data_url.split(",", 1)[1])
        assert b"<script" not in payload
    else:
        assert r.status_code == 400, r.text


def test_upload_garbage_is_rejected(client, onboarded_org):
    """Etwas das weder PNG noch JPEG noch SVG ist → 400."""
    r = _upload(client, b"PK\x03\x04not-a-zip-but-not-an-image-either" * 5,
                "x.bin", "image/png")
    assert r.status_code == 400, r.text


def test_upload_oversized_is_rejected(client, onboarded_org):
    """Über 1,5 MB → 413 (Bestands-Limit bleibt erhalten)."""
    big = b"\xff\xd8\xff\xe0" + b"\x00" * (2 * 1024 * 1024)
    r = _upload(client, big, "huge.jpg", "image/jpeg")
    assert r.status_code == 413, r.text


# ── url_fetcher-Hardening ───────────────────────────────────────────────────


def test_url_fetcher_blocks_http():
    from app.services.document_generator import _safe_url_fetcher
    with pytest.raises(PermissionError):
        _safe_url_fetcher("http://internal/secret")


def test_url_fetcher_blocks_https():
    from app.services.document_generator import _safe_url_fetcher
    with pytest.raises(PermissionError):
        _safe_url_fetcher("https://evil.tld/x")


def test_url_fetcher_blocks_file_outside_templates(tmp_path):
    from app.services.document_generator import _safe_url_fetcher
    outside = tmp_path / "etc-passwd-imitator.txt"
    outside.write_text("secret")
    with pytest.raises(PermissionError):
        _safe_url_fetcher(f"file://{outside}")


def test_url_fetcher_allows_data_url():
    """``data:``-URLs müssen durchgehen (z. B. das eingebettete Org-Logo)."""
    from app.services.document_generator import _safe_url_fetcher
    # 1x1-PNG als data-URL
    data_url = "data:image/png;base64," + base64.b64encode(_PNG_1X1).decode("ascii")
    # Wirft KEINE PermissionError → das ist der eigentliche Vertrag.
    result = _safe_url_fetcher(data_url)
    assert result is not None
