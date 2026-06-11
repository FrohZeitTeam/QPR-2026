"""Tests für Org-Branding (Issue #264).

Deckt ab:
* GET /api/cockpit/branding — Default-Werte, kein Logo, leere Farben.
* PUT /api/cockpit/branding — Hex-Color-Validierung, Header/Footer.
* POST /api/cockpit/branding/logo — Magic-Bytes-Check (PNG/JPG/SVG vs. Trash),
  500-KB-Hard-Cap, Re-Upload räumt alte Datei.
* DELETE /api/cockpit/branding/logo — Datei + DB-Feld weg.
* Tenant-Isolation — Org-A kann Org-B nicht sehen/manipulieren.
* Rollen-Gate — nur Inhaber:innen dürfen schreiben.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.services import branding_service


# ─── kleine Helpers für Magic-Bytes-Fixtures ─────────────────────────────────

_PNG_HEADER = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16  # 1x1 black-PNG-ish prefix
_JPG_HEADER = b"\xff\xd8\xff" + b"\x00" * 16
_SVG_BYTES = (
    b'<?xml version="1.0" encoding="UTF-8"?>\n'
    b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">'
    b'<rect width="10" height="10" fill="#0F62FE"/></svg>'
)
_TRASH_BYTES = b"This is not an image, just some text."


# ─── 1) GET — Default-Zustand ─────────────────────────────────────────────────


def test_get_branding_defaults_after_onboard(client, onboarded_org):
    r = client.get("/api/cockpit/branding")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body == {
        "logo_url": None,
        "primary_color": None,
        "secondary_color": None,
        "header_text": None,
        "footer_text": None,
    }


# ─── 2) PUT — Hex-Color-Validierung & Trim ────────────────────────────────────


def test_put_branding_accepts_valid_hex_and_normalizes(client, onboarded_org):
    r = client.put(
        "/api/cockpit/branding",
        json={
            "primary_color": "#0f62fe",
            "secondary_color": "#ff6b35",
            "header_text": "  Pflegedienst Muster GmbH  ",
            "footer_text": "Impressum: Musterstraße 1",
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    # Hex wird ge-uppercased für Konsistenz im Frontend
    assert body["primary_color"] == "#0F62FE"
    assert body["secondary_color"] == "#FF6B35"
    # Whitespace getrimmt
    assert body["header_text"] == "Pflegedienst Muster GmbH"
    assert body["footer_text"] == "Impressum: Musterstraße 1"


@pytest.mark.parametrize(
    "bad_color",
    [
        "0F62FE",     # ohne '#'
        "#0F62F",     # zu kurz
        "#0F62FEE",   # zu lang
        "#XYZXYZ",    # nicht hex
        "rgb(1,2,3)",
        "",
    ],
)
def test_put_branding_rejects_invalid_hex(client, onboarded_org, bad_color):
    r = client.put(
        "/api/cockpit/branding",
        json={"primary_color": bad_color},
    )
    assert r.status_code == 422, r.text


def test_put_branding_partial_update_keeps_other_fields(client, onboarded_org):
    # Erst voll setzen
    client.put(
        "/api/cockpit/branding",
        json={"primary_color": "#0F62FE", "header_text": "Erste Headline"},
    )
    # Dann nur secondary_color ändern → andere Felder unverändert
    r = client.put(
        "/api/cockpit/branding",
        json={"secondary_color": "#FF0000"},
    )
    body = r.json()
    assert body["primary_color"] == "#0F62FE"
    assert body["secondary_color"] == "#FF0000"
    assert body["header_text"] == "Erste Headline"


# ─── 3) POST /logo — Magic-Bytes + Größen-Cap + Speicherort ───────────────────


@pytest.fixture()
def isolated_static(monkeypatch, tmp_path):
    """Lenkt branding_service.save_logo/delete_logo in ein tmp-Verzeichnis um.

    Wir patchen `branding_dir`, sodass die Default-Basis (app/static) während
    der Tests NICHT mit Müll überschwemmt wird.
    """
    base = tmp_path / "static"

    real_branding_dir = branding_service.branding_dir

    def _fake_dir(org_id, base_dir=None):
        return real_branding_dir(org_id, base_dir=base)

    monkeypatch.setattr(branding_service, "branding_dir", _fake_dir)
    return base


def test_upload_png_logo_succeeds(client, onboarded_org, isolated_static, db_session):
    r = client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("logo.png", _PNG_HEADER, "image/png")},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    # Response liefert seit #264 die DB-persistente data-URL (überlebt
    # Container-Rebuilds); der /static-Dateipfad lebt im Org-Feld weiter.
    assert body["logo_url"].startswith("data:image/png;base64,")
    from app.models.organization import Organization

    org = db_session.query(Organization).first()
    assert org.logo_url.endswith("/logo.png")
    # Datei tatsächlich im tmp-Verzeichnis abgelegt
    files = list(isolated_static.rglob("logo.png"))
    assert len(files) == 1
    assert files[0].read_bytes() == _PNG_HEADER


def test_upload_jpg_logo_succeeds(client, onboarded_org, isolated_static):
    r = client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("logo.jpg", _JPG_HEADER, "image/jpeg")},
    )
    assert r.status_code == 200, r.text
    assert r.json()["logo_url"].startswith("data:image/jpeg;base64,")
    assert len(list(isolated_static.rglob("logo.jpg"))) == 1


def test_upload_svg_logo_succeeds(client, onboarded_org, isolated_static):
    r = client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("logo.svg", _SVG_BYTES, "image/svg+xml")},
    )
    assert r.status_code == 200, r.text
    assert r.json()["logo_url"].startswith("data:image/svg+xml;base64,")
    assert len(list(isolated_static.rglob("logo.svg"))) == 1


def test_upload_rejects_non_image_even_with_image_mime(
    client, onboarded_org, isolated_static
):
    """Magic-Bytes schlägt selbst dann zu, wenn der Client `image/png` lügt."""
    r = client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("evil.png", _TRASH_BYTES, "image/png")},
    )
    assert r.status_code == 400, r.text
    assert "PNG" in r.json()["detail"] or "erlaubt" in r.json()["detail"].lower()


def test_upload_rejects_oversized_logo(client, onboarded_org, isolated_static):
    big = _PNG_HEADER + b"\x00" * (branding_service.MAX_LOGO_BYTES + 1)
    r = client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("big.png", big, "image/png")},
    )
    assert r.status_code == 413, r.text


def test_reupload_replaces_old_logo_file(client, onboarded_org, isolated_static):
    """Nach Re-Upload mit anderem Format bleibt nur die neue Datei stehen."""
    client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("logo.png", _PNG_HEADER, "image/png")},
    )
    client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("logo.svg", _SVG_BYTES, "image/svg+xml")},
    )
    pngs = list(isolated_static.rglob("logo.png"))
    svgs = list(isolated_static.rglob("logo.svg"))
    assert pngs == []
    assert len(svgs) == 1


def test_upload_empty_file_rejected(client, onboarded_org, isolated_static):
    r = client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert r.status_code == 400, r.text


# ─── 4) DELETE /logo ──────────────────────────────────────────────────────────


def test_delete_logo_clears_db_and_file(client, onboarded_org, isolated_static):
    client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("logo.png", _PNG_HEADER, "image/png")},
    )
    # vorher: Datei da
    assert list(isolated_static.rglob("logo.*"))

    r = client.delete("/api/cockpit/branding/logo")
    assert r.status_code == 200, r.text
    assert r.json()["logo_url"] is None
    # nachher: Datei weg
    assert list(isolated_static.rglob("logo.*")) == []


# ─── 5) Tenant-Isolation (Multi-Org) ─────────────────────────────────────────


def test_branding_is_tenant_isolated(
    client, onboarded_org, second_org_client, isolated_static
):
    """Org-A setzt Header-Text, Org-B sieht ihn NICHT."""
    client.put("/api/cockpit/branding", json={"header_text": "Nur A"})
    r2 = second_org_client.get("/api/cockpit/branding")
    assert r2.status_code == 200
    assert r2.json()["header_text"] is None


def test_logo_upload_is_tenant_isolated(
    client, onboarded_org, second_org_client, isolated_static
):
    """Logo-Uploads landen in getrennten Org-Ordnern."""
    client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("a.png", _PNG_HEADER, "image/png")},
    )
    second_org_client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("b.png", _PNG_HEADER, "image/png")},
    )
    # zwei separate Org-Verzeichnisse mit je einem Logo
    org_dirs = [p for p in (isolated_static / "branding").iterdir() if p.is_dir()]
    assert len(org_dirs) == 2
    for d in org_dirs:
        assert (d / "logo.png").exists()


# ─── 6) Rollen-Gate ───────────────────────────────────────────────────────────


def test_pflegekraft_cannot_update_branding(client, onboarded_org, db_session):
    """Pflegekräfte sehen Branding (lesend), dürfen aber nichts ändern."""
    # Pflegekraft per direkter DB-Modifikation einladen wäre zu viel — wir
    # nutzen die invite-API.
    invite = client.post(
        "/api/org/members/invite",
        json={
            "email": "kraft@muster.de",
            "first_name": "Pia",
            "last_name": "Kraft",
            "role": "pflegekraft",
            "password": "verysecret123",
        },
    )
    assert invite.status_code == 201, invite.text

    # Mit Pflegekraft-Account einloggen
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as c2:
        login = c2.post(
            "/auth/login",
            json={"email": "kraft@muster.de", "password": "verysecret123"},
        )
        assert login.status_code == 200, login.text
        # GET ist erlaubt
        r_get = c2.get("/api/cockpit/branding")
        assert r_get.status_code == 200
        # PUT verboten
        r_put = c2.put(
            "/api/cockpit/branding",
            json={"primary_color": "#000000"},
        )
        assert r_put.status_code == 403


# ─── 7) Service-Unit-Tests (Magic-Bytes-Detector direkt) ─────────────────────


def test_detect_logo_mime_recognizes_known_formats():
    assert branding_service.detect_logo_mime(_PNG_HEADER) == "image/png"
    assert branding_service.detect_logo_mime(_JPG_HEADER) == "image/jpeg"
    assert branding_service.detect_logo_mime(_SVG_BYTES) == "image/svg+xml"


def test_detect_logo_mime_rejects_garbage():
    assert branding_service.detect_logo_mime(_TRASH_BYTES) is None
    assert branding_service.detect_logo_mime(b"") is None
    assert branding_service.detect_logo_mime(b"GIF89a") is None  # GIF NICHT erlaubt


def test_detect_logo_mime_rejects_html_pretending_to_be_svg():
    """`<svg>` muss im Prefix-Fenster vorkommen — bloße HTML-Schnipsel reichen nicht."""
    fake = b"<!DOCTYPE html><html><body>not an svg</body></html>"
    assert branding_service.detect_logo_mime(fake) is None


# ─── 8) Welle-2-Review: SVG-Sanitisierung VOR Persistierung ──────────────────


_EVIL_SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">'
    b'<script>alert(document.cookie)</script>'
    b'<rect width="10" height="10" fill="#000" onclick="alert(1)"/>'
    b'<foreignObject><body xmlns="http://www.w3.org/1999/xhtml">'
    b'<script>alert(2)</script></body></foreignObject>'
    b'</svg>'
)


def test_upload_svg_strips_script_and_event_handlers(
    client, onboarded_org, isolated_static
):
    """Welle-2-Review: gespeicherte SVG enthaelt KEINE <script>/<foreignObject>/on*.

    Vor dem Fix landete der SVG-Bytes-Stream ungefiltert unter
    /static/branding/{org_id}/logo.svg — direkter Aufruf der URL waere
    Stored XSS auf der App-Domain gewesen.
    """
    r = client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("evil.svg", _EVIL_SVG, "image/svg+xml")},
    )
    assert r.status_code == 200, r.text
    svgs = list(isolated_static.rglob("logo.svg"))
    assert len(svgs) == 1
    payload = svgs[0].read_bytes()
    assert b"<script" not in payload
    assert b"onclick" not in payload
    assert b"foreignObject" not in payload
    # Erlaubter Rect-Inhalt bleibt
    assert b"<rect" in payload


def test_upload_rejects_svg_that_cannot_be_sanitised(
    client, onboarded_org, isolated_static
):
    """Wenn das SVG nicht parsebar ist, MUSS save_logo 400 liefern."""
    broken = b"<svg xmlns='http://www.w3.org/2000/svg'><rect"  # nicht geschlossen
    r = client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("broken.svg", broken, "image/svg+xml")},
    )
    assert r.status_code == 400, r.text


def test_logo_upload_setzt_auch_pdf_logo(client, onboarded_org, isolated_static, db_session):
    """Konsolidierung #264 (R15/R16): EIN Upload brandet UI UND PDFs.

    Vorher speiste der Branding-Upload nur die /static-Vorschau, während die
    PDFs ein zweites Logo (org.logo_data_url) nutzten.
    """
    import base64

    from app.models.organization import Organization

    r = client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("logo.png", _PNG_HEADER, "image/png")},
    )
    assert r.status_code == 200, r.text

    org = db_session.query(Organization).first()
    assert org.logo_data_url is not None
    assert org.logo_data_url.startswith("data:image/png;base64,")
    assert base64.b64decode(org.logo_data_url.split(",", 1)[1]) == _PNG_HEADER

    # GET liefert die persistente data-URL (überlebt Container-Rebuilds).
    body = client.get("/api/cockpit/branding").json()
    assert body["logo_url"].startswith("data:image/png;base64,")


def test_logo_delete_leert_beide_quellen(client, onboarded_org, isolated_static, db_session):
    from app.models.organization import Organization

    client.post(
        "/api/cockpit/branding/logo",
        files={"file": ("logo.png", _PNG_HEADER, "image/png")},
    )
    r = client.delete("/api/cockpit/branding/logo")
    assert r.status_code == 200, r.text

    org = db_session.query(Organization).first()
    assert org.logo_data_url is None
    assert org.logo_url is None
    assert client.get("/api/cockpit/branding").json()["logo_url"] is None


def test_branding_get_fallback_auf_konto_logo(client, onboarded_org, db_session):
    """Logo aus dem Konto-Upload (org.logo_data_url) erscheint auch im
    Branding-Tab — beide Wege zeigen denselben Stand."""
    from app.models.organization import Organization

    org = db_session.query(Organization).first()
    org.logo_data_url = "data:image/png;base64,AAAA"
    db_session.commit()

    body = client.get("/api/cockpit/branding").json()
    assert body["logo_url"] == "data:image/png;base64,AAAA"
