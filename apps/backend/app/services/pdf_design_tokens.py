"""Zentrale Design-Tokens für alle ReportLab-PDFs (Mappe, Readiness, Intake, Zertifikate).

Gegenstück für die WeasyPrint-Dokumente ist app/templates/dokumente/base.css
(:root-Custom-Properties). PRIMARY/PRIMARY_LIGHT/ACCENT/ENTWURF müssen dort
wertgleich definiert sein — tests/test_pdf_design_tokens.py erzwingt das.

Hintergrund (Persona-Befund "Font-/Farb-Bruch", ×mehrfach R9–R12): ReportLab-PDFs
nutzten Navy #1A3A5C, WeasyPrint-Dokumente Petrol #1A6B7A, und die Ampel-Paletten
von Mappe und Readiness wichen voneinander ab. Seit diesem Modul gibt es genau
eine Markenfarbe und eine Ampel-Palette.

Die Ampel-Werte sind die kontrastsicheren Varianten (≥ 4.5:1 auf Weiß, Defektklasse
D9 des QM-Vision-Gates) — sie gelten auch dort, wo Ampel-Farben als Textfarbe
gerendert werden.
"""
from __future__ import annotations

from reportlab.lib import colors

# Markenfarben — MUSS base.css (:root) entsprechen.
PRIMARY_HEX = "#1A6B7A"        # --qpr-primary (Petrol)
PRIMARY_LIGHT_HEX = "#E8F4F6"  # --qpr-primary-light
ACCENT_HEX = "#2E8B9A"         # --qpr-accent
ENTWURF_HEX = "#CC3300"        # --qpr-entwurf

PRIMARY = colors.HexColor(PRIMARY_HEX)
PRIMARY_LIGHT = colors.HexColor(PRIMARY_LIGHT_HEX)
ACCENT = colors.HexColor(ACCENT_HEX)
ENTWURF = colors.HexColor(ENTWURF_HEX)

# Ampel-Palette (D9-kontrastsicher auf Weiß, auch als Textfarbe zugelassen).
AMPEL_GRUEN = colors.HexColor("#1A7A1A")
AMPEL_GELB = colors.HexColor("#996600")
AMPEL_ORANGE = colors.HexColor("#B34700")  # zwischen gelb und rot (Grade C / Priorität 1)
AMPEL_ROT = colors.HexColor("#CC2200")
AMPEL_GRAU = colors.HexColor("#5C5C6B")    # = --qpr-neutral-600 (offen/entfällt)

# Neutrale Textfarben.
TEXT_MUTED = colors.HexColor("#555555")

# Schrift: ReportLab nutzt die Builtin-Familie Helvetica; die WeasyPrint-Dokumente
# rendern über den CSS-font-stack (Calibri/Arial/…) — beides serifenlose
# Brot-Schriften, der sichtbare Bruch war die Farbwelt, nicht die Schriftfamilie.
FONT = "Helvetica"
FONT_BOLD = "Helvetica-Bold"
FONT_OBLIQUE = "Helvetica-Oblique"
