"""Defekt-Katalog, deterministischer Kontrast-Check (D9) und Vision-Prompt-Bausteine.

Die Defektklassen sind aus den dokumentierten QM-Befunden (docs/persona-tests/) abgeleitet.
"""

from __future__ import annotations

# id → (Titel, Severity, worauf der Vision-Agent achtet)
DEFECT_CATALOG: dict[str, tuple[str, str, str]] = {
    "D1": ("Header-Zeichenüberlappung", "CRITICAL",
           "Übereinanderliegende/ineinander laufende Zeichen, v. a. im Kopf-/Logobereich (WeasyPrint-flex)."),
    "D2": ("Leeres Heading ohne Wert", "CRITICAL",
           "Überschrift wie 'Bearbeitungsstand:'/'Fortschritt %' ohne nachfolgende Zahl/Wert."),
    "D6": ("Leeres / fast leeres PDF", "CRITICAL",
           "Seite praktisch ohne Inhalt, nur Kopf/Fuß, oder erwarteter Hauptteil fehlt."),
    "D3": ("Redaktions-Platzhalter [?]", "HIGH",
           "Sichtbares '[?]' oder offensichtliche Redaktionsmarken im Fließtext."),
    "D4": ("Leere/fehlende KI-Vorlage", "HIGH",
           "'[KI-Abschnitt nicht verfügbar]', '[Bitte hier ergänzen]' oder leerer Konzept-Abschnitt."),
    "D5": ("Wasserzeichen streut in Tabelle", "HIGH",
           "DEMO-Wasserzeichen zerschneidet/überlagert Tabellenzellen so, dass Buchstaben einstreuen."),
    "D7": ("Abgeschnittener Content", "HIGH",
           "Text/Tabelle wird am Seitenrand oder -ende abgeschnitten (Clipping/Overflow)."),
    "D8": ("Unaufgelöster Stammdaten-Platzhalter", "MEDIUM",
           "'[bitte eintragen]', 'IK: —', leere Adress-/Kontaktzeile auf Deckblatt/Kopf."),
    "D9": ("Kontrast < 4.5:1", "MEDIUM",
           "Text/Statusfarbe mit zu geringem Kontrast zum Hintergrund (WCAG AA)."),
    "D10": ("Deckblatt/TOC-Inkonsistenz", "MEDIUM",
            "Inhaltsverzeichnis-Eintrag/Seitenzahl passt nicht zum tatsächlichen Inhalt."),
    "D11": ("Fehlendes Artefakt", "WARN",
            "Erwartetes PDF konnte nicht erzeugt werden (Endpunkt fehlt / 404)."),
}

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "WARN": 3}


# ── Deterministischer D9-Kontrast-Check ──────────────────────────────────────
def _luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))

    def _lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast_ratio(fg_hex: str, bg_hex: str = "#FFFFFF") -> float:
    l1, l2 = _luminance(fg_hex), _luminance(bg_hex)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def check_status_color_contrast(threshold: float = 4.5) -> list[dict]:
    """Prüft die im Readiness-Report verwendeten Statusfarben gegen Weiß (WCAG AA)."""
    from app.services.readiness_pdf import _STATUS_COLORS  # lazy: braucht Backend-Pfad

    findings: list[dict] = []
    for label, color in _STATUS_COLORS.items():
        hex_color = color.hexval()[2:] if hasattr(color, "hexval") else str(color)
        hex_color = "#" + hex_color[-6:]
        ratio = contrast_ratio(hex_color)
        if ratio < threshold:
            findings.append({
                "defect_id": "D9",
                "severity": "MEDIUM",
                "artifact": "readiness_report (Statusfarben)",
                "evidence_text": f"Status '{label}' {hex_color} → Kontrast {ratio}:1 gegen Weiß (< {threshold}:1)",
                "confidence": 1.0,
                "source": "deterministisch",
            })
    return findings


# ── Vision-Prompt ─────────────────────────────────────────────────────────────
def vision_prompt(artifact_name: str, png_paths: list[str], watermark: bool) -> str:
    classes = "\n".join(
        f"- {did} [{sev}] {title}: {hint}" for did, (title, sev, hint) in DEFECT_CATALOG.items()
        if did != "D11"
    )
    wm_note = (
        "\nDieses Artefakt trägt absichtlich ein DEMO-Wasserzeichen — werte das Wasserzeichen "
        "selbst NICHT als Defekt; achte aber auf D5 (Wasserzeichen zerschneidet Tabellenzellen)."
        if watermark else
        "\nDieses Artefakt sollte KEIN Wasserzeichen tragen."
    )
    pages = "\n".join(f"  {p}" for p in png_paths)
    return (
        f"Du bist ein QM/UX-Prüfer für generierte PDFs (deutsche Pflege-Qualitätsprüfung). "
        f"Prüfe das Artefakt '{artifact_name}' visuell Seite für Seite auf diese Defektklassen:\n"
        f"{classes}\n{wm_note}\n\nSeitenbilder:\n{pages}\n\n"
        "Antworte AUSSCHLIESSLICH als JSON-Array von Befunden: "
        '[{"defect_id","severity","page","evidence_text","confidence"}]. '
        "Leeres Array [] wenn keine Defekte. severity aus dem Katalog übernehmen, "
        "page = 1-basierte Seitenzahl, confidence 0..1."
    )
