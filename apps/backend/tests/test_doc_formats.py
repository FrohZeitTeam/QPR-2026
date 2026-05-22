"""Tests für Word-Export (DOCX) und Demo-PDF-Restriktionen.

Testet:
- DOCX-Export für generierte Dokumente (bezahlt → 200 + PK-Magic; Demo → 402)
- PDF-Download im Demo-Tarif → inline + watermarkiert (verschlüsselt)
- PDF-Download im bezahlten Tarif → attachment + sauberes PDF
- is_generated im DocumentResponse (generiert True, Upload False)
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


# ─── Hilfsfunktionen ─────────────────────────────────────────────────────────


def _set_org_tier(db_session, org_id: int, tier: str) -> None:
    """Setzt subscription_tier der Org direkt in der DB."""
    from app.models.organization import Organization

    org = db_session.query(Organization).filter(Organization.id == org_id).first()
    assert org is not None, f"Org {org_id} nicht gefunden"
    org.subscription_tier = tier
    db_session.commit()


def _get_org_id(client) -> int:
    """Gibt die Org-ID des eingeloggten Users zurück."""
    r = client.get("/api/org")
    assert r.status_code == 200, r.text
    return r.json()["id"]


# ─── is_generated ────────────────────────────────────────────────────────────


def test_uploaded_doc_is_not_generated(client, onboarded_org):
    """Hochgeladenes Dokument: is_generated = False."""
    r = client.post(
        "/api/documents",
        data={"title": "Test Upload", "doc_type": "sonstiges"},
        files={"file": ("test.pdf", b"%PDF-1.4 fake", "application/pdf")},
    )
    assert r.status_code == 201, r.text
    assert r.json()["is_generated"] is False


@_weasy
def test_generated_doc_is_generated(client, onboarded_org):
    """Generiertes Dokument: is_generated = True."""
    r = client.post(
        "/api/generator/generate",
        json={"template_id": "hygieneplan", "context": {"leitung_name": "Maria Klein"}},
    )
    assert r.status_code == 201, r.text
    assert r.json()["is_generated"] is True


# ─── DOCX-Export ─────────────────────────────────────────────────────────────


@_weasy
def test_docx_paid_returns_200_with_pk_magic(client, onboarded_org, db_session):
    """Bezahlter Tarif → DOCX-Export liefert 200, ZIP-Magic (PK)."""
    # Zuerst ein Dokument generieren
    r = client.post(
        "/api/generator/generate",
        json={"template_id": "hygieneplan", "context": {"leitung_name": "Maria Klein"}},
    )
    assert r.status_code == 201, r.text
    doc_id = r.json()["id"]

    # Org auf bezahlten Tarif setzen
    org_id = _get_org_id(client)
    _set_org_tier(db_session, org_id, "paid")

    # DOCX-Download
    dl = client.get(f"/api/documents/{doc_id}/docx")
    assert dl.status_code == 200, dl.text
    assert dl.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    # DOCX ist ein ZIP → beginnt mit PK-Magic
    assert dl.content[:2] == b"PK", "DOCX-Datei muss mit PK beginnen (ZIP-Magic)"


@_weasy
def test_docx_demo_returns_402(client, onboarded_org, db_session):
    """Demo-Tarif → DOCX-Export liefert 402."""
    r = client.post(
        "/api/generator/generate",
        json={"template_id": "hygieneplan", "context": {"leitung_name": "Maria Klein"}},
    )
    assert r.status_code == 201, r.text
    doc_id = r.json()["id"]

    # Org bleibt auf Demo-Tarif (pilot = Default aus Onboarding)
    dl = client.get(f"/api/documents/{doc_id}/docx")
    assert dl.status_code == 402, dl.text


def test_docx_on_uploaded_doc_returns_400(client, onboarded_org):
    """Nicht-generiertes Dokument → DOCX-Export liefert 400."""
    r = client.post(
        "/api/documents",
        data={"title": "Upload Test", "doc_type": "sonstiges"},
        files={"file": ("test.pdf", b"%PDF-1.4 fake", "application/pdf")},
    )
    assert r.status_code == 201, r.text
    doc_id = r.json()["id"]

    dl = client.get(f"/api/documents/{doc_id}/docx")
    assert dl.status_code == 400, dl.text


# ─── PDF-Download Demo vs. bezahlt ───────────────────────────────────────────


@_weasy
def test_pdf_download_demo_is_inline(client, onboarded_org, db_session):
    """Demo-Tarif → PDF-Download liefert inline Content-Disposition."""
    r = client.post(
        "/api/generator/generate",
        json={"template_id": "hygieneplan", "context": {"leitung_name": "Maria Klein"}},
    )
    assert r.status_code == 201, r.text
    doc_id = r.json()["id"]

    # Demo-Tarif sicherstellen (pilot ist Standard, aber explizit setzen)
    org_id = _get_org_id(client)
    _set_org_tier(db_session, org_id, "demo")

    dl = client.get(f"/api/documents/{doc_id}/download")
    assert dl.status_code == 200, dl.text
    assert dl.content[:5] == b"%PDF-", "Muss ein gültiges PDF sein"
    cd = dl.headers.get("content-disposition", "")
    assert "inline" in cd.lower(), f"Erwartet 'inline' in Content-Disposition, got: {cd}"


@_weasy
def test_pdf_download_demo_is_encrypted(client, onboarded_org, db_session):
    """Demo-Tarif → PDF ist verschlüsselt (Kopierschutz aktiv)."""
    r = client.post(
        "/api/generator/generate",
        json={"template_id": "hygieneplan", "context": {"leitung_name": "Maria Klein"}},
    )
    assert r.status_code == 201, r.text
    doc_id = r.json()["id"]

    org_id = _get_org_id(client)
    _set_org_tier(db_session, org_id, "trial")

    dl = client.get(f"/api/documents/{doc_id}/download")
    assert dl.status_code == 200, dl.text

    # Prüfen ob PDF verschlüsselt ist
    import io
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(dl.content))
    assert reader.is_encrypted, "Demo-PDF sollte verschlüsselt sein (Kopierschutz)"


@_weasy
def test_pdf_download_paid_is_attachment(client, onboarded_org, db_session):
    """Bezahlter Tarif → PDF-Download liefert attachment Content-Disposition."""
    r = client.post(
        "/api/generator/generate",
        json={"template_id": "hygieneplan", "context": {"leitung_name": "Maria Klein"}},
    )
    assert r.status_code == 201, r.text
    doc_id = r.json()["id"]

    # Bezahlter Tarif
    org_id = _get_org_id(client)
    _set_org_tier(db_session, org_id, "paid")

    dl = client.get(f"/api/documents/{doc_id}/download")
    assert dl.status_code == 200, dl.text
    assert dl.content[:5] == b"%PDF-", "Muss ein gültiges PDF sein"
    cd = dl.headers.get("content-disposition", "")
    assert "attachment" in cd.lower(), f"Erwartet 'attachment' in Content-Disposition, got: {cd}"


@_weasy
def test_pdf_download_paid_is_not_encrypted(client, onboarded_org, db_session):
    """Bezahlter Tarif → gespeichertes sauberes PDF (nicht verschlüsselt)."""
    r = client.post(
        "/api/generator/generate",
        json={"template_id": "hygieneplan", "context": {"leitung_name": "Maria Klein"}},
    )
    assert r.status_code == 201, r.text
    doc_id = r.json()["id"]

    org_id = _get_org_id(client)
    _set_org_tier(db_session, org_id, "paid")

    dl = client.get(f"/api/documents/{doc_id}/download")
    assert dl.status_code == 200, dl.text

    import io
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(dl.content))
    assert not reader.is_encrypted, "Bezahltes PDF sollte NICHT verschlüsselt sein"


# ─── DOCX-Inhalt-Validierung ─────────────────────────────────────────────────


@_weasy
def test_docx_contains_draft_hint(client, onboarded_org, db_session):
    """DOCX enthält den Entwurf-Hinweis-Text."""
    r = client.post(
        "/api/generator/generate",
        json={"template_id": "hygieneplan", "context": {"leitung_name": "Maria Klein"}},
    )
    assert r.status_code == 201, r.text
    doc_id = r.json()["id"]

    org_id = _get_org_id(client)
    _set_org_tier(db_session, org_id, "paid")

    dl = client.get(f"/api/documents/{doc_id}/docx")
    assert dl.status_code == 200, dl.text

    import io
    from docx import Document as DocxDocument

    doc = DocxDocument(io.BytesIO(dl.content))
    all_text = "\n".join(p.text for p in doc.paragraphs)
    assert "ENTWURF" in all_text, "DOCX muss den Entwurf-Hinweis enthalten"
    assert "Hygieneplan" in all_text, "DOCX muss den Dokumenttitel enthalten"


# ─── org_is_demo Hilfsfunktion ───────────────────────────────────────────────


def test_org_is_demo_predicate():
    """org_is_demo erkennt Demo-Tarife korrekt."""
    from app.services.document_generator import org_is_demo

    class FakeOrg:
        def __init__(self, tier):
            self.subscription_tier = tier

    assert org_is_demo(FakeOrg("pilot")) is True
    assert org_is_demo(FakeOrg("trial")) is True
    assert org_is_demo(FakeOrg("demo")) is True
    assert org_is_demo(FakeOrg("paid")) is False
    assert org_is_demo(FakeOrg("professional")) is False
    assert org_is_demo(FakeOrg("enterprise")) is False
