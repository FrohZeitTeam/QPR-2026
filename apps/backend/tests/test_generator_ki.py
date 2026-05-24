"""Tests für Dokument-Generierung Phase 2: KI-/HYBRID-Vorlagen.

Alle Tests laufen OHNE echte Anthropic-API-Calls:
- ki_service.generate_section wird via monkeypatch ersetzt.
- is_enabled() wird ebenfalls per monkeypatch gesteuert.
"""

from __future__ import annotations

import html
import pytest


# ── WeasyPrint-Skip (analog test_generator.py) ───────────────────────────────

def _weasyprint_ok() -> bool:
    try:
        import weasyprint  # noqa: F401
        return True
    except Exception:
        return False


_weasy = pytest.mark.skipif(
    not _weasyprint_ok(),
    reason="WeasyPrint-Systembibliotheken nicht verfügbar",
)


# ── Hilfsobjekt ───────────────────────────────────────────────────────────────

class _FakeOrg:
    def __init__(self, pruefteil: str = "1a"):
        self.name = "Test Pflegedienst GmbH"
        self.ik_number = "123456789"
        self.street = "Musterweg 1"
        self.postal_code = "12345"
        self.city = "Musterstadt"
        self.contact_email = "info@test.de"
        self.pruefteil = pruefteil


_CANNED_TEXT = "Dies ist ein Muster-Fließtext.\n\nEin zweiter Absatz."


# ── Unit-Tests: to_paragraphs_html ────────────────────────────────────────────

def test_to_paragraphs_html_basic():
    from app.services.ki_service import to_paragraphs_html

    result = to_paragraphs_html("Erster Absatz.\n\nZweiter Absatz.")
    assert "<p>Erster Absatz.</p>" in result
    assert "<p>Zweiter Absatz.</p>" in result


def test_to_paragraphs_html_escapes_html():
    """Sicherheits-Test: kein ungeprüftes HTML darf durchkommen."""
    from app.services.ki_service import to_paragraphs_html

    dangerous = "<script>alert('xss')</script>"
    result = to_paragraphs_html(dangerous)

    # Das Original-Tag darf nicht im Ergebnis stehen
    assert "<script>" not in result
    # HTML-Entities müssen escaped sein
    assert "&lt;script&gt;" in result or html.escape(dangerous) in result


def test_to_paragraphs_html_empty_input():
    from app.services.ki_service import to_paragraphs_html

    result = to_paragraphs_html("")
    assert result == "<p></p>"

    result_whitespace = to_paragraphs_html("   \n\n   ")
    assert result_whitespace == "<p></p>"


def test_to_paragraphs_html_single_paragraph():
    from app.services.ki_service import to_paragraphs_html

    result = to_paragraphs_html("Nur ein Absatz ohne Leerzeile.")
    assert result == "<p>Nur ein Absatz ohne Leerzeile.</p>"


# ── Unit-Tests: is_enabled ────────────────────────────────────────────────────

def test_is_enabled_false_when_no_key(monkeypatch):
    from app.core import settings as s
    monkeypatch.setattr(s.settings, "anthropic_api_key", "")
    from app.services import ki_service
    assert ki_service.is_enabled() is False


def test_is_enabled_true_when_key_set(monkeypatch):
    from app.core import settings as s
    monkeypatch.setattr(s.settings, "anthropic_api_key", "sk-ant-test-key")
    from app.services import ki_service
    assert ki_service.is_enabled() is True


# ── Unit-Tests: generate_section ─────────────────────────────────────────────

def test_generate_section_raises_503_without_key(monkeypatch):
    from fastapi import HTTPException
    from app.core import settings as s
    monkeypatch.setattr(s.settings, "anthropic_api_key", "")
    from app.services import ki_service
    with pytest.raises(HTTPException) as exc_info:
        ki_service.generate_section(user_prompt="Test")
    assert exc_info.value.status_code == 503


# ── Render-Tests mit Mock: HYBRID (qm_handbuch) ───────────────────────────────

@_weasy
def test_hybrid_qm_handbuch_with_mocked_ki(monkeypatch):
    """HYBRID-Dokument mit gemocktem KI-Service → 201, PDF."""
    from app.services import ki_service
    monkeypatch.setattr(ki_service, "is_enabled", lambda: True)
    monkeypatch.setattr(ki_service, "generate_section", lambda **_: _CANNED_TEXT)

    from app.services import document_generator as dg
    tdef = dg.get_template("qm_handbuch")
    assert tdef is not None

    org = _FakeOrg()
    ctx = dg._build_context(org, tdef, {"leitung_name": "Maria Klein"})

    assert "ki" in ctx
    assert "leitbild" in ctx["ki"]
    assert "organisationsbeschreibung" in ctx["ki"]

    pdf = dg.render_pdf(tdef, ctx)
    assert pdf[:5] == b"%PDF-", "qm_handbuch rendert kein gültiges PDF"


@_weasy
def test_hybrid_datenschutzkonzept_with_mocked_ki(monkeypatch):
    """HYBRID-Dokument (datenschutzkonzept) mit gemocktem KI → PDF."""
    from app.services import ki_service
    monkeypatch.setattr(ki_service, "is_enabled", lambda: True)
    monkeypatch.setattr(ki_service, "generate_section", lambda **_: _CANNED_TEXT)

    from app.services import document_generator as dg
    tdef = dg.get_template("datenschutzkonzept")
    assert tdef is not None

    org = _FakeOrg()
    ctx = dg._build_context(org, tdef, {"leitung_name": "Maria Klein"})
    pdf = dg.render_pdf(tdef, ctx)
    assert pdf[:5] == b"%PDF-"


# ── Render-Tests mit Mock: KI-Dokumente ──────────────────────────────────────

@_weasy
def test_ki_gewaltschutzkonzept_with_mocked_ki(monkeypatch):
    """KI-Dokument (gewaltschutzkonzept) mit gemocktem KI-Service → PDF."""
    from app.services import ki_service
    monkeypatch.setattr(ki_service, "is_enabled", lambda: True)
    monkeypatch.setattr(ki_service, "generate_section", lambda **_: _CANNED_TEXT)

    from app.services import document_generator as dg
    tdef = dg.get_template("gewaltschutzkonzept")
    assert tdef is not None

    org = _FakeOrg()
    ctx = dg._build_context(org, tdef, {"leitung_name": "Maria Klein"})
    pdf = dg.render_pdf(tdef, ctx)
    assert pdf[:5] == b"%PDF-"


@_weasy
def test_ki_risikomanagement_konzept_with_mocked_ki(monkeypatch):
    """KI-Dokument (risikomanagement_konzept) mit gemocktem KI → PDF."""
    from app.services import ki_service
    monkeypatch.setattr(ki_service, "is_enabled", lambda: True)
    monkeypatch.setattr(ki_service, "generate_section", lambda **_: _CANNED_TEXT)

    from app.services import document_generator as dg
    tdef = dg.get_template("risikomanagement_konzept")
    assert tdef is not None

    org = _FakeOrg("1a")
    ctx = dg._build_context(org, tdef, {"leitung_name": "Maria Klein"})
    pdf = dg.render_pdf(tdef, ctx)
    assert pdf[:5] == b"%PDF-"


@_weasy
def test_ki_verfahrensanweisung_sop_with_mocked_ki(monkeypatch):
    """KI-Dokument (verfahrensanweisung_sop) mit Thema-Feld → PDF."""
    from app.services import ki_service
    monkeypatch.setattr(ki_service, "is_enabled", lambda: True)
    monkeypatch.setattr(ki_service, "generate_section", lambda **_: _CANNED_TEXT)

    from app.services import document_generator as dg
    tdef = dg.get_template("verfahrensanweisung_sop")
    assert tdef is not None

    org = _FakeOrg()
    ctx = dg._build_context(org, tdef, {"thema": "Medikamentenvergabe", "leitung_name": "Maria Klein"})
    pdf = dg.render_pdf(tdef, ctx)
    assert pdf[:5] == b"%PDF-"


# ── Test: KI-Dokument ohne Key → statischer Fallback (kein 503) ──────────────

def test_ki_doc_without_key_uses_fallback(monkeypatch):
    """KI-Dokument mit is_enabled()=False → vollwertiger statischer Fallback, KEIN 503."""
    from app.services import ki_service
    monkeypatch.setattr(ki_service, "is_enabled", lambda: False)

    from app.services import document_generator as dg
    tdef = dg.get_template("gewaltschutzkonzept")
    assert tdef is not None
    assert tdef.classification == "KI"

    org = _FakeOrg()
    ctx = dg._build_context(org, tdef, {})  # darf NICHT mehr raisen
    assert "ki" in ctx
    for section in tdef.ki_sections:
        val = ctx["ki"][section["key"]]
        # Echter Fallback-Inhalt, nicht der alte leere Platzhalter
        assert "[KI-Abschnitt nicht verfügbar" not in val
        assert len(val) > 40


# ── Test: HYBRID-Dokument ohne Key → statischer Fallback ─────────────────────

def test_hybrid_doc_without_key_uses_fallback(monkeypatch):
    """HYBRID-Dokument mit is_enabled()=False → statischer Fallback-Inhalt."""
    from app.services import ki_service
    monkeypatch.setattr(ki_service, "is_enabled", lambda: False)

    from app.services import document_generator as dg
    tdef = dg.get_template("qm_handbuch")
    assert tdef is not None
    assert tdef.classification == "HYBRID"

    org = _FakeOrg()
    ctx = dg._build_context(org, tdef, {})
    assert "ki" in ctx
    for section in tdef.ki_sections:
        val = ctx["ki"][section["key"]]
        assert section["key"] in ctx["ki"]
        assert "[KI-Abschnitt nicht verfügbar" not in val
        assert len(val) > 40


# ── Test: Canned-Text landet im Kontext ──────────────────────────────────────

def test_ki_context_contains_canned_text(monkeypatch):
    """Canned-Text aus generate_section erscheint (HTML-escaped) im ki-Kontext."""
    from app.services import ki_service

    monkeypatch.setattr(ki_service, "is_enabled", lambda: True)
    monkeypatch.setattr(ki_service, "generate_section", lambda **_: _CANNED_TEXT)

    from app.services import document_generator as dg
    tdef = dg.get_template("qm_handbuch")
    assert tdef is not None

    org = _FakeOrg()
    ctx = dg._build_context(org, tdef, {})

    # Der Fließtext-Inhalt des ersten Absatzes muss im HTML erscheinen
    first_paragraph_text = _CANNED_TEXT.split("\n\n")[0]
    assert html.escape(first_paragraph_text) in ctx["ki"]["leitbild"]


# ── Integration-Test via API (mit gemocktem ki_service) ──────────────────────

@_weasy
def test_api_generate_qm_handbuch_with_mocked_ki(client, onboarded_org, monkeypatch):
    """POST /api/generator/generate mit qm_handbuch → 201, PDF via gemocktem KI."""
    from app.services import ki_service
    monkeypatch.setattr(ki_service, "is_enabled", lambda: True)
    monkeypatch.setattr(ki_service, "generate_section", lambda **_: _CANNED_TEXT)

    r = client.post(
        "/api/generator/generate",
        json={"template_id": "qm_handbuch", "context": {"leitung_name": "Maria Klein"}},
    )
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["content_type"] == "application/pdf"

    # Im Demo-Tarif (pilot = Default) → Download gesperrt (403); Vorschau nutzbar
    dl = client.get(f"/api/documents/{doc['id']}/download")
    assert dl.status_code == 403

    preview = client.get(f"/api/documents/{doc['id']}/preview")
    assert preview.status_code == 200
    assert preview.json()["page_count"] >= 1


@_weasy
def test_api_generate_gewaltschutz_ki_disabled_uses_fallback(client, onboarded_org, monkeypatch):
    """POST generate für KI-Dokument ohne API-Key → 201 mit statischem Fallback (kein 503)."""
    from app.services import ki_service
    monkeypatch.setattr(ki_service, "is_enabled", lambda: False)

    r = client.post(
        "/api/generator/generate",
        json={"template_id": "gewaltschutzkonzept"},
    )
    assert r.status_code == 201, r.text


# ── Test: REGISTRY enthält alle neuen Dokumente ──────────────────────────────

def test_registry_contains_new_ki_templates():
    from app.services.document_generator import REGISTRY

    ids = {t.id for t in REGISTRY}
    expected = {
        "gewaltschutzkonzept",
        "verfahrensanweisung_sop",
        "datenschutzkonzept",
        "qm_handbuch",
        "risikomanagement_konzept",
    }
    assert expected <= ids, f"Fehlende Einträge: {expected - ids}"


def test_registry_ki_classifications():
    """Neue KI-Dokumente haben korrekte Klassifikation."""
    from app.services.document_generator import _REGISTRY_BY_ID

    assert _REGISTRY_BY_ID["gewaltschutzkonzept"].classification == "KI"
    assert _REGISTRY_BY_ID["verfahrensanweisung_sop"].classification == "KI"
    assert _REGISTRY_BY_ID["risikomanagement_konzept"].classification == "KI"
    assert _REGISTRY_BY_ID["datenschutzkonzept"].classification == "HYBRID"
    assert _REGISTRY_BY_ID["qm_handbuch"].classification == "HYBRID"


def test_get_templates_api_includes_hybrid_ki(client, onboarded_org):
    """GET /api/generator/templates enthält auch HYBRID- und KI-Dokumente."""
    r = client.get("/api/generator/templates")
    assert r.status_code == 200, r.text
    templates = r.json()
    classifications = {t["classification"] for t in templates}
    assert "KI" in classifications
    assert "HYBRID" in classifications
