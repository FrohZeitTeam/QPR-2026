"""Tests Pflicht-Delegation (/api/delegations) — Issue #260.

Abgedeckte Faelle
-----------------
* Happy-Path: QMB legt Delegation an, MA laedt per Token hoch, QMB bestaetigt.
* Public-GET liefert Meta-Daten OHNE Auth.
* Token-Expiry: Delegation aelter als 14 Tage -> 404 auf public Endpoints.
* Token-Format-Validierung (ungueltige Hex-Zeichen, falsche Laenge) -> 404.
* Tenant-Isolation: Org A sieht/bestaetigt nichts von Org B; Token von Org A
  laedt aber im Storage von Org A (nicht von der requestenden Org).
* Rolle: Pflegekraft darf NICHT delegieren (403).
* MIME/Groessen-Allowlist auf Upload-Endpoint.
"""

from __future__ import annotations

import io
from datetime import datetime, timedelta

import pytest

from app.models.pflicht_delegation import PflichtDelegation
from app.models.staff_member import StaffMember
from app.models.user import User


# ─── Helpers ─────────────────────────────────────────────────────────────────


def _create_staff(client, email: str = "ma1@muster.de") -> int:
    r = client.post(
        "/api/staff",
        json={
            "first_name": "Anna",
            "last_name": "Beispiel",
            "email": email,
            "functions": ["pflegefachkraft"],
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _login_as_pflegekraft(client, db_session) -> None:
    from app.core.security import hash_password
    from app.models.user_org_membership import UserOrgMembership

    org_user = db_session.query(User).filter(
        User.email == "inhaber@muster.de"
    ).one()
    org_id = org_user.org_id

    u = User(
        email="pflege@muster.de",
        password_hash=hash_password("verysecret123"),
        first_name="Petra",
        last_name="Pflege",
        org_id=org_id,
        role="pflegekraft",
        is_active=True,
        verified_email_at=datetime.utcnow(),
    )
    db_session.add(u)
    db_session.flush()
    db_session.add(
        UserOrgMembership(user_id=u.id, org_id=org_id, role="pflegekraft")
    )
    db_session.commit()

    client.cookies.clear()
    r = client.post(
        "/auth/login",
        json={"email": "pflege@muster.de", "password": "verysecret123"},
    )
    assert r.status_code == 200, r.text


# ─── Happy-Path ──────────────────────────────────────────────────────────────


def test_delegation_happy_path(client, onboarded_org, db_session):
    """QMB legt Delegation an, MA laedt per Token hoch, QMB bestaetigt."""
    ma_id = _create_staff(client)

    # 1) Delegation anlegen
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    delegation_id = body["delegation_id"]
    upload_link = body["upload_link"]
    assert "/upload/" in upload_link
    token = upload_link.rsplit("/", 1)[-1]
    assert len(token) == 32

    # 2) Liste mit Filter status=offen
    r = client.get("/api/delegations?status=offen")
    assert r.status_code == 200
    rows = r.json()
    assert any(d["id"] == delegation_id for d in rows)
    me = [d for d in rows if d["id"] == delegation_id][0]
    assert me["status"] == "offen"
    assert me["mitarbeiter_id"] == ma_id

    # 3) PUBLIC GET (kein Auth — Cookies temporaer wegnehmen)
    saved_cookies = dict(client.cookies)
    client.cookies.clear()
    r = client.get(f"/api/delegations/upload/{token}")
    assert r.status_code == 200, r.text
    meta = r.json()
    assert meta["mitarbeiter_name"].startswith("Anna")
    # pflicht_titel ist Fallback auf ID, wenn Atlas nicht greifbar
    assert meta["pflicht_titel"]

    # 4) PUBLIC POST file (kein Auth)
    files = {
        "file": ("nachweis.pdf", b"%PDF-1.4 fake content", "application/pdf"),
    }
    r = client.post(f"/api/delegations/upload/{token}/file", files=files)
    assert r.status_code == 201, r.text
    up = r.json()
    assert up["delegation_id"] == delegation_id
    assert up["status"] == "hochgeladen"
    dokument_id = up["dokument_id"]

    # Cookies wiederherstellen → wieder als QMB unterwegs
    for k, v in saved_cookies.items():
        client.cookies.set(k, v)

    # 5) Status in DB pruefen
    row = db_session.query(PflichtDelegation).filter(
        PflichtDelegation.id == delegation_id
    ).one()
    assert row.status == "hochgeladen"
    assert row.dokument_id == dokument_id
    assert row.hochgeladen_am is not None

    # 6) Bestaetigen
    r = client.put(
        f"/api/delegations/{delegation_id}/bestaetigen",
        json={"dokument_id": dokument_id},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "bestaetigt"

    db_session.expire_all()
    row = db_session.query(PflichtDelegation).filter(
        PflichtDelegation.id == delegation_id
    ).one()
    assert row.status == "bestaetigt"
    assert row.bestaetigt_am is not None


# ─── Token-Expiry (14 Tage) ──────────────────────────────────────────────────


def test_token_expiry_after_14_days(client, onboarded_org, db_session):
    """Delegation aelter als 14 Tage -> Public GET/POST liefern 404."""
    ma_id = _create_staff(client)
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id},
    )
    assert r.status_code == 201
    token = r.json()["upload_link"].rsplit("/", 1)[-1]
    delegation_id = r.json()["delegation_id"]

    # erstellt_am ueber 14 Tage in die Vergangenheit ruecken
    row = db_session.query(PflichtDelegation).filter(
        PflichtDelegation.id == delegation_id
    ).one()
    row.erstellt_am = datetime.utcnow() - timedelta(days=15)
    db_session.commit()

    client.cookies.clear()
    r = client.get(f"/api/delegations/upload/{token}")
    assert r.status_code == 404, r.text

    files = {
        "file": ("x.pdf", b"%PDF-1.4 fake", "application/pdf"),
    }
    r = client.post(f"/api/delegations/upload/{token}/file", files=files)
    assert r.status_code == 404, r.text


def test_token_format_invalid(client, onboarded_org):
    """Token muss 32 hex chars sein — sonst 404 (kein 500/400)."""
    client.cookies.clear()
    r = client.get("/api/delegations/upload/nicht-hex-und-zu-kurz")
    assert r.status_code == 404
    r = client.get("/api/delegations/upload/" + "Z" * 32)  # nicht hex
    assert r.status_code == 404
    r = client.get("/api/delegations/upload/" + "a" * 31)  # zu kurz
    assert r.status_code == 404


# ─── Tenant-Isolation ────────────────────────────────────────────────────────


def test_tenant_isolation_list_and_confirm(
    client, onboarded_org, second_org_client, db_session,
):
    """Org B sieht/bestaetigt keine Delegation von Org A."""
    ma_id = _create_staff(client)  # in Org A
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id},
    )
    assert r.status_code == 201
    delegation_id = r.json()["delegation_id"]
    token = r.json()["upload_link"].rsplit("/", 1)[-1]

    # Org B liste -> nicht enthalten
    r = second_org_client.get("/api/delegations")
    assert r.status_code == 200
    assert not any(d["id"] == delegation_id for d in r.json())

    # Token funktioniert oeffentlich (Token = Tenant-Anchor), aber Dokument
    # wird in Org A abgelegt.
    second_org_client.cookies.clear()
    files = {"file": ("x.pdf", b"%PDF-1.4 abc", "application/pdf")}
    r = second_org_client.post(
        f"/api/delegations/upload/{token}/file", files=files,
    )
    assert r.status_code == 201
    dokument_id = r.json()["dokument_id"]

    # Document liegt in Org A (Org von ma_id), NICHT in Org B.
    from app.models.document import Document
    from app.models.staff_member import StaffMember as SM

    sm = db_session.query(SM).filter(SM.id == ma_id).one()
    org_a_id = sm.org_id
    doc = db_session.query(Document).filter(Document.id == dokument_id).one()
    assert doc.org_id == org_a_id


def test_tenant_isolation_confirm_with_foreign_document(
    client, onboarded_org, second_org_client, db_session,
):
    """QMB Org A kann nicht ein Dokument der Org B referenzieren."""
    ma_id = _create_staff(client)
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id},
    )
    delegation_id = r.json()["delegation_id"]

    # Document in Org B per direkt-Insert (Test-Shortcut)
    from app.models.document import Document
    from app.models.user import User

    org_b_user = db_session.query(User).filter(
        User.email == "inhaber@zweiter.de"
    ).one()
    doc_b = Document(
        org_id=org_b_user.org_id,
        doc_type="sonstiges",
        title="Org-B-Doc",
        original_filename="b.pdf",
        storage_key=f"{org_b_user.org_id}/dummy",
        content_type="application/pdf",
        size_bytes=10,
        sha256="0" * 64,
    )
    db_session.add(doc_b)
    db_session.commit()

    r = client.put(
        f"/api/delegations/{delegation_id}/bestaetigen",
        json={"dokument_id": doc_b.id},
    )
    assert r.status_code == 404, r.text  # Tenant-Isolation greift


# ─── Rolle: Pflegekraft darf NICHT delegieren ────────────────────────────────


def test_pflegekraft_cannot_delegate(client, onboarded_org, db_session):
    """403 wenn Rolle != inhaber|qmb."""
    ma_id = _create_staff(client)
    _login_as_pflegekraft(client, db_session)
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id},
    )
    assert r.status_code == 403, r.text


def test_pflegekraft_cannot_confirm(client, onboarded_org, db_session):
    """Bestaetigen ist QMB-only (Pflegekraft -> 403)."""
    ma_id = _create_staff(client)
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id},
    )
    delegation_id = r.json()["delegation_id"]

    _login_as_pflegekraft(client, db_session)
    r = client.put(
        f"/api/delegations/{delegation_id}/bestaetigen",
        json={"dokument_id": 999999},
    )
    assert r.status_code == 403, r.text


# ─── Upload-Validierungen ────────────────────────────────────────────────────


def test_upload_rejects_wrong_mime(client, onboarded_org):
    """text/plain -> 415."""
    ma_id = _create_staff(client)
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id},
    )
    token = r.json()["upload_link"].rsplit("/", 1)[-1]

    client.cookies.clear()
    files = {"file": ("readme.txt", b"hello", "text/plain")}
    r = client.post(f"/api/delegations/upload/{token}/file", files=files)
    assert r.status_code == 415, r.text


def test_upload_rejects_wrong_extension(client, onboarded_org):
    """application/pdf mit .exe-Endung -> 415."""
    ma_id = _create_staff(client)
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id},
    )
    token = r.json()["upload_link"].rsplit("/", 1)[-1]

    client.cookies.clear()
    files = {"file": ("trojan.exe", b"MZ...", "application/pdf")}
    r = client.post(f"/api/delegations/upload/{token}/file", files=files)
    assert r.status_code == 415, r.text


def test_upload_rejects_too_large(client, onboarded_org, monkeypatch):
    """>20 MB -> 413."""
    ma_id = _create_staff(client)
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id},
    )
    token = r.json()["upload_link"].rsplit("/", 1)[-1]

    # Limit kuenstlich auf 1 KB senken, damit der Test schnell bleibt und
    # nicht an der globalen BodySizeLimitMiddleware (25 MB) haengen bleibt.
    from app.api import delegations as deleg_api

    monkeypatch.setattr(deleg_api, "_MAX_UPLOAD_BYTES", 1024)

    client.cookies.clear()
    files = {
        "file": ("big.pdf", b"X" * 2048, "application/pdf"),
    }
    r = client.post(f"/api/delegations/upload/{token}/file", files=files)
    assert r.status_code == 413, r.text


def test_upload_rejects_empty(client, onboarded_org):
    """Leerer Upload -> 400."""
    ma_id = _create_staff(client)
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id},
    )
    token = r.json()["upload_link"].rsplit("/", 1)[-1]

    client.cookies.clear()
    files = {"file": ("empty.pdf", b"", "application/pdf")}
    r = client.post(f"/api/delegations/upload/{token}/file", files=files)
    assert r.status_code == 400, r.text


def test_upload_rejects_spoofed_magic_bytes(client, onboarded_org):
    """Datei ist als application/pdf deklariert, Inhalt ist aber HTML/JS —
    der Magic-Byte-Cross-Check MUSS das ablehnen (Defense-in-Depth gegen
    Stored-XSS, falls QMB die Datei spaeter im Browser oeffnet).
    """
    ma_id = _create_staff(client)
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id},
    )
    token = r.json()["upload_link"].rsplit("/", 1)[-1]

    client.cookies.clear()
    # Sieht wie HTML aus, aber deklariert als PDF mit .pdf-Endung
    spoofed = b"<html><script>alert(1)</script></html>"
    files = {"file": ("nachweis.pdf", spoofed, "application/pdf")}
    r = client.post(f"/api/delegations/upload/{token}/file", files=files)
    assert r.status_code == 415, r.text


def test_upload_rejects_mismatched_signature(client, onboarded_org):
    """PNG-Magic-Bytes aber als application/pdf deklariert -> 415."""
    ma_id = _create_staff(client)
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id},
    )
    token = r.json()["upload_link"].rsplit("/", 1)[-1]

    client.cookies.clear()
    # Echte PNG-Magic-Bytes, aber als PDF deklariert
    png_payload = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
    files = {"file": ("nachweis.pdf", png_payload, "application/pdf")}
    r = client.post(f"/api/delegations/upload/{token}/file", files=files)
    assert r.status_code == 415, r.text


def test_upload_accepts_real_png(client, onboarded_org):
    """Echte PNG-Magic-Bytes + image/png-MIME + .png-Endung -> 201."""
    ma_id = _create_staff(client)
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id},
    )
    token = r.json()["upload_link"].rsplit("/", 1)[-1]

    client.cookies.clear()
    png_payload = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
    files = {"file": ("nachweis.png", png_payload, "image/png")}
    r = client.post(f"/api/delegations/upload/{token}/file", files=files)
    assert r.status_code == 201, r.text


def test_invite_email_escapes_html_fields(monkeypatch):
    """``mitarbeiter_name``, ``org_name``, ``pflicht_titel`` koennen aus QMB-
    Eingabe kommen — der HTML-Body MUSS sie escapen, damit kein Markup-Vektor
    durchsickert (Defense-in-Depth gegen Mail-Client-XSS).
    """
    from app.services import pflicht_delegation as svc

    captured = {}

    def _fake_send(*, to, subject, html):
        captured["html"] = html
        return True

    monkeypatch.setattr(
        "app.services.email_service.send_email", _fake_send,
    )

    svc.send_invite_email(
        to="ma@example.test",
        mitarbeiter_name="Anna <script>alert(1)</script> Test",
        org_name="Org &amp; <img src=x>",
        pflicht_titel="Pflicht 'XSS' & friends",
        upload_link="https://example.test/upload/abc",
    )
    html = captured.get("html", "")
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html
    # Echter ampersand muss escaped sein (doppel-escape ist akzeptabel)
    assert "<img src=x>" not in html


# ─── Foreign MA ──────────────────────────────────────────────────────────────


def test_create_with_foreign_mitarbeiter_404(
    client, onboarded_org, second_org_client, db_session,
):
    """MA aus Org B kann nicht an Org-A-Pflicht delegiert werden."""
    ma_id_b = _create_staff(second_org_client, email="ma-b@zweiter.de")
    r = client.post(
        "/api/delegations",
        json={"pflicht_id": "PF.HYG.001", "mitarbeiter_id": ma_id_b},
    )
    assert r.status_code == 404, r.text
