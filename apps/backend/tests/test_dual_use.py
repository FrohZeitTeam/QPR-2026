"""Tests Phase 3: Dual-Use-Ausgabevarianten (Aushang/Karte/Formular)."""

import io

import pytest

from app.services import document_generator as dg


def _weasy_available():
    try:
        import weasyprint  # noqa: F401
        return True
    except Exception:
        return False


weasy = pytest.mark.skipif(not _weasy_available(), reason="WeasyPrint nicht verfügbar")


# ── Engine / REGISTRY ───────────────────────────────────────────────────────

def test_default_variant_is_mappe():
    t = dg.get_template("hygieneplan")
    assert t.variant(None).key == "mappe"
    assert t.variant("mappe").key == "mappe"
    assert t.variant("gibtsnicht") is None


def test_candidate_variants_declared():
    assert {v.key for v in dg.get_template("stammblatt").variants} == {"karte"}
    assert {v.key for v in dg.get_template("notfallplan").variants} == {"aushang", "karte"}
    assert {v.key for v in dg.get_template("hygieneplan").variants} == {"aushang"}
    assert {v.key for v in dg.get_template("leistungsnachweis").variants} == {"formular"}


def test_variant_shows_subset():
    v = dg.get_template("notfallplan").variant("aushang")
    assert v.shows("notfallnummern") is True
    assert v.shows("zweck") is False           # nicht im Aushang
    assert v.chrome is False                    # ohne Lenkungsblock
    # mappe zeigt alles
    assert dg.get_template("notfallplan").variant("mappe").shows("zweck") is True


def test_watermark_scales():
    big = dg._watermark_css(2.0)
    small = dg._watermark_css(0.4)
    assert "96px" in big
    assert "DEMO" in small and "NICHT ZUR VERWENDUNG" not in small  # Kurzform auf Karte


# ── API: /render ────────────────────────────────────────────────────────────

@weasy
def test_render_variant_demo_inline(client, onboarded_org):
    doc = client.post("/api/generator/generate", json={"template_id": "notfallplan"}).json()
    r = client.get(f"/api/documents/{doc['id']}/render?variant=aushang")
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/pdf"
    assert r.headers.get("content-disposition") == "inline"  # Demo: nur online
    assert r.content[:4] == b"%PDF"


@weasy
def test_render_default_mappe(client, onboarded_org):
    doc = client.post("/api/generator/generate", json={"template_id": "hygieneplan"}).json()
    r = client.get(f"/api/documents/{doc['id']}/render")  # default mappe
    assert r.status_code == 200
    assert r.content[:4] == b"%PDF"


def test_render_invalid_variant_422(client, onboarded_org):
    doc = client.post("/api/generator/generate", json={"template_id": "hygieneplan"}).json()
    # hygieneplan kennt nur 'aushang', nicht 'karte'
    r = client.get(f"/api/documents/{doc['id']}/render?variant=karte")
    assert r.status_code == 422


def test_render_non_generated_422(client, onboarded_org):
    up = client.post(
        "/api/documents",
        files={"file": ("x.pdf", io.BytesIO(b"%PDF-1.4\n%%EOF\n"), "application/pdf")},
        data={"title": "Eigen", "doc_type": "sonstiges"},
    ).json()
    r = client.get(f"/api/documents/{up['id']}/render?variant=aushang")
    assert r.status_code == 422


def test_templates_list_exposes_variants(client, onboarded_org):
    templates = client.get("/api/generator/templates").json()
    nfp = next(t for t in templates if t["id"] == "notfallplan")
    assert {v["key"] for v in nfp["variants"]} == {"aushang", "karte"}
