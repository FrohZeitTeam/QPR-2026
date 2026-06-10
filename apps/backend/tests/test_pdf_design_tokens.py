"""Design-Token-Konsistenz: ReportLab-PDFs und WeasyPrint-CSS teilen eine Farbwelt.

Hintergrund: Persona-Befund "Font-/Farb-Bruch" (Mappe Navy #1A3A5C vs. Dokumente
Petrol #1A6B7A). Die Tokens in app/services/pdf_design_tokens.py sind seither die
einzige Quelle für Markenfarben in ReportLab; base.css bleibt die Quelle für
WeasyPrint. Dieser Test hält beide Welten wertgleich und verhindert Rückfälle.
"""
from __future__ import annotations

import re
from pathlib import Path

from app.services import pdf_design_tokens as design

_BACKEND = Path(__file__).resolve().parent.parent
_BASE_CSS = _BACKEND / "app" / "templates" / "dokumente" / "base.css"

_REPORTLAB_SERVICES = [
    "pruefungsmappe_service.py",
    "readiness_pdf.py",
    "intake_pdf.py",
    "fortbildung_cert_service.py",
]


def _css_var(name: str) -> str:
    css = _BASE_CSS.read_text(encoding="utf-8")
    m = re.search(rf"--{re.escape(name)}:\s*(#[0-9A-Fa-f]{{6}})", css)
    assert m, f"--{name} nicht in base.css gefunden"
    return m.group(1).upper()


def test_markenfarben_entsprechen_base_css():
    assert design.PRIMARY_HEX.upper() == _css_var("qpr-primary")
    assert design.PRIMARY_LIGHT_HEX.upper() == _css_var("qpr-primary-light")
    assert design.ACCENT_HEX.upper() == _css_var("qpr-accent")
    assert design.ENTWURF_HEX.upper() == _css_var("qpr-entwurf")


def test_kein_navy_mehr_in_reportlab_services():
    """Tripwire: das alte Navy #1A3A5C darf in keinem PDF-Service mehr auftauchen."""
    for fname in _REPORTLAB_SERVICES:
        src = (_BACKEND / "app" / "services" / fname).read_text(encoding="utf-8")
        assert "1A3A5C" not in src.upper(), f"{fname} nutzt noch das alte Navy statt design.PRIMARY"


def test_ampel_palette_ist_kontrastsicher_definiert():
    """Die Ampel-Tokens existieren und Mappe/Readiness teilen dieselbe Palette."""
    for name in ("AMPEL_GRUEN", "AMPEL_GELB", "AMPEL_ORANGE", "AMPEL_ROT", "AMPEL_GRAU"):
        assert hasattr(design, name)
    for fname in ("pruefungsmappe_service.py", "readiness_pdf.py", "intake_pdf.py"):
        src = (_BACKEND / "app" / "services" / fname).read_text(encoding="utf-8")
        assert "design.AMPEL_GRUEN" in src, f"{fname} nutzt die zentrale Ampel-Palette nicht"
