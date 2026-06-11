"""Prüfungsmappe-Service.

Erzeugt ein ZIP-Archiv mit:
  - 00_Deckblatt_Inhaltsverzeichnis.pdf  (ReportLab)
  - QB1_…/ … QB5_…/ Ordner mit den hochgeladenen Dateien
  - 00_Ohne_Zuordnung/ für Dokumente ohne QB-Schlüssel
"""

from __future__ import annotations

import io
import os
import tempfile
import zipfile
from datetime import date, datetime

from reportlab.lib import colors

from app.services import pdf_design_tokens as design
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.models.document import Document
from app.repositories import document_repository
from app.services import document_storage
from app.services.document_generator import _build_context, get_template, org_is_demo, render_pdf

# Mapping QB-Key → langer Ordnername (QPR-Konvention)
_QB_FOLDER: dict[str, str] = {
    "QB1": "QB1_Allgemeine_und_risikobezogene_Aspekte",
    "QB2": "QB2_Individuell_vereinbarte_Leistungen",
    "QB3": "QB3_Aerztlich_verordnete_Massnahmen",
    "QB4": "QB4_Weitere_personenbezogene_Aspekte",
    "QB5": "QB5_Organisatorische_Aspekte",
}
_NO_QB_FOLDER = "00_Ohne_Zuordnung"

# 1b-Ordnernamen (eigene QB-Gliederung: QB1/QB2 personenbezogen + QB3 einrichtungsbez.)
_QB_FOLDER_1B: dict[str, str] = {
    "QB1": "QB1_Unabhaengig_und_abhaengig_zu_pruefende_Aspekte",
    "QB2": "QB2_Sonstige_personenbezogene_Aspekte",
    "QB3": "QB3_Qualitaetsmanagement_und_Hygiene",
}

# Lesbare QB-Titel (für Deckblatt / Checkliste) — Fallback 1a; 1b via mappe_slots.qb_title
_QB_TITLE: dict[str, str] = {
    "QB1": "Allgemeine und risikobezogene Aspekte",
    "QB2": "Individuell vereinbarte Leistungen",
    "QB3": "Ärztlich verordnete Maßnahmen",
    "QB4": "Weitere personenbezogene Aspekte",
    "QB5": "Organisatorische und einrichtungsbezogene Aspekte",
}


def _qb_folder_for(qb_key: str | None, pruefteil: str) -> str:
    """Ordnername je Dokument-QB, prüfteilabhängig (1b mappt QB4→QB2, QB5→QB3)."""
    from app.services import mappe_slots
    if not qb_key:
        return _NO_QB_FOLDER
    disp = mappe_slots.qb_display(qb_key, pruefteil)
    if pruefteil == "1b":
        return _QB_FOLDER_1B.get(disp, _NO_QB_FOLDER)
    return _QB_FOLDER.get(disp, _NO_QB_FOLDER)


def _qb_title_for(qb_key: str, pruefteil: str) -> str:
    from app.services import mappe_slots
    if pruefteil == "1b":
        return mappe_slots.qb_title(qb_key, "1b")
    return _QB_TITLE.get(qb_key, "")

# doc_type-Rohwert → Klartextbezeichnung (Inhaltsverzeichnis)
# #46: vollständige Mapping-Tabelle; kein Rohwert mehr im TOC sichtbar.
_DOC_TYPE_LABELS: dict[str, str] = {
    "qm_handbuch": "QM-Handbuch",
    "hygieneplan": "Hygiene / Plan",
    "dienstplan": "Dienst-/Tourenplan",
    "fortbildungsnachweis": "Fortbildung / Nachweis",
    "bestellungsurkunde": "Bestellung / Urkunde",
    "pflegevertrag": "Vertrag",
    "pflegekonzept": "Konzept",
    "beschwerdemanagement": "Beschwerdemanagement",
    "risikomanagement": "Risikomanagement",
    "sonstiges": "Dokument",
    # Weitere Typen, die als Rohwert auftauchen können:
    "konzept": "Konzept",
    "nachweis": "Nachweis",
    "formular": "Formular",
    "protokoll": "Protokoll",
    "vertrag": "Vertrag",
    "plan": "Plan",
}

# Prüfteil-Vollbezeichnung
_PRUEFTEIL_LABEL: dict[str, str] = {
    # Persona-Befund ×6 (R4/R6–R12): die §71-Zulassungsnorm neben der Dienst-Art liest
    # sich für MD-Gutachter/QMB als falsche Prüfgrundlage. 1a führt daher die
    # MD-relevante Norm (§ 114 SGB XI), 1b die Leistungsnorm für Betreuungsdienste
    # (§ 36 SGB XI; § 71 Abs. 1a ist nur die Legaldefinition, nicht die Prüfgrundlage).
    "1a": "Teil 1a — Ambulanter Pflegedienst (Qualitätsprüfung § 114 SGB XI)",
    "1b": "Teil 1b — Ambulanter Betreuungsdienst (Leistungen § 36 SGB XI)",
}

# Erwartete (Anzeige-)Qualitätsbereiche je Prüfteil (Feinschliff):
# 1a = QB1-5; 1b = QB1/QB2 personenbezogen + QB3 einrichtungsbezogen.
_EXPECTED_QBS: dict[str, list[str]] = {
    "1a": ["QB1", "QB2", "QB3", "QB4", "QB5"],
    "1b": ["QB1", "QB2", "QB3"],
}

# Selbst zu führende Praxisnachweise je QB (vom Dienst aus dem Echtbetrieb
# beizubringen — werden NICHT generiert). Grundlage für die Lücken-Checkliste.
# #43: getrennte Listen je Prüfteil — 1b zeigt ausschließlich betreuungsrelevante
# Nachweise (kein 1a-Klinisches wie Risikoassessments Dekubitus/Wunde, FEM).
_PRAXISNACHWEISE_1A: dict[str, list[str]] = {
    "QB1": [
        "Pflege-/Betreuungsanamnese inkl. Biographiebogen (ausgefüllt)",
        "Risikoassessments (Sturz, Dekubitus, Ernährung, Schmerz)",
        "Sturz-/Ereignisprotokolle aus dem laufenden Betrieb",
    ],
    "QB2": [
        "Individuelle Pflegeplanung (PESR-Schema) je versorgter Person",
        "Tägliche Leistungsnachweise (abgezeichnet)",
    ],
    "QB3": [
        "Medikamentenplan / Medikationsdokumentation",
        "Wunddokumentation inkl. Verlauf",
        "Schmerz-, Vitalwert- und Behandlungspflegeprotokolle",
        "Aktuelle ärztliche Verordnungen",
    ],
    "QB4": [
        "FEM-Dokumentation inkl. richterlichem Beschluss / Einwilligung",
        "Meldeprotokolle bei Gewalt-/Vernachlässigungsverdacht",
        "Schulungsnachweise Gewaltprävention (Teilnehmerlisten)",
    ],
    "QB5": [
        "Dienst- und Tourenpläne",
        "Personalakten mit Qualifikationsnachweisen",
        "Fortbildungsnachweise / Teilnehmerlisten",
        "Audit-/Qualitätszirkel-Protokolle",
    ],
}

# #43: 1b-spezifische Praxisnachweise — keine klinisch-pflegerischen Inhalte
# (kein QB3 ärztl. Maßnahmen, kein FEM, keine Dekubitus-/Wunddoku).
_PRAXISNACHWEISE_1B: dict[str, list[str]] = {
    "QB1": [
        "Betreuungsanamnese inkl. Biographiebogen (ausgefüllt)",
        "Individuelle Betreuungsplanung (§ 36 SGB XI) je betreutem Menschen",
        "Tägliche Leistungsnachweise (abgezeichnet)",
        "Ereignis-/Vorkommnisberichte aus dem laufenden Betrieb",
    ],
    "QB2": [
        "Angehörigen-Kommunikations- und Beratungsnachweise",
        "Meldeprotokolle bei Gewalt-/Vernachlässigungsverdacht",
        "Schulungsnachweise Gewaltprävention / Schutzkonzept (Teilnehmerlisten)",
    ],
    "QB3": [
        "Dienst- und Tourenpläne",
        "Personalakten mit Qualifikationsnachweisen",
        "Fortbildungsnachweise / Teilnehmerlisten",
        "Audit-/Qualitätszirkel-Protokolle",
        "Hygienebegehungs- und Kontrollprotokolle",
    ],
}

# Legacy-Alias — bleibt intern für Altcode, der direkt auf _PRAXISNACHWEISE zugreift.
_PRAXISNACHWEISE = _PRAXISNACHWEISE_1A


def _praxisnachweise_for(disp_qb: str, pruefteil: str) -> list[str]:
    """Praxisnachweise je Anzeige-QB, prüfteilgefiltert.

    #43: 1b erhält ausschließlich betreuungsrelevante Inhalte aus
    _PRAXISNACHWEISE_1B (keine 1a-klinischen Inhalte wie Risikoassessments
    Dekubitus/Wunde, FEM-Dokumentation).  1a nutzt _PRAXISNACHWEISE_1A.
    """
    if pruefteil == "1b":
        return list(_PRAXISNACHWEISE_1B.get(disp_qb, []))
    # 1a: Quell-QB direkt verwenden (1a-Display-QB = interne QB)
    return list(_PRAXISNACHWEISE_1A.get(disp_qb, []))


PAGE_W, PAGE_H = A4
MARGIN_LEFT = 2.5 * cm
MARGIN_RIGHT = 2.5 * cm
CONTENT_WIDTH = PAGE_W - MARGIN_LEFT - MARGIN_RIGHT


def _word_wrap(text: str, max_chars: int = 90) -> list[str]:
    """Einfacher Word-Wrap: liefert Liste von Zeilen."""
    words = text.split()
    lines: list[str] = []
    line: list[str] = []
    for w in words:
        if sum(len(x) for x in line) + len(line) + len(w) > max_chars:
            lines.append(" ".join(line))
            line = [w]
        else:
            line.append(w)
    if line:
        lines.append(" ".join(line))
    return lines or [""]


def _fmt_date(d: date | None) -> str:
    if d is None:
        return ""
    return d.strftime("%d.%m.%Y")


def _fmt_validity(valid_from: date | None, valid_until: date | None) -> str:
    """#46: Gültigkeitsangabe — nur anzeigen wenn mind. ein Datum vorhanden ist.

    Beispiele:
      - beide None       → "" (kein Block)
      - nur valid_from   → "gültig ab: 01.01.2026"
      - nur valid_until  → "gültig bis: 31.12.2026"
      - beide gesetzt    → "gültig: 01.01.2026 – 31.12.2026"
    """
    if valid_from is None and valid_until is None:
        return ""
    if valid_from and valid_until:
        return f"gültig: {_fmt_date(valid_from)} – {_fmt_date(valid_until)}"
    if valid_from:
        return f"gültig ab: {_fmt_date(valid_from)}"
    return f"gültig bis: {_fmt_date(valid_until)}"


def _truncate_label(text: str, max_chars: int = 45) -> str:
    """#45: Kürzt Dokumenttitel/Org-Namen für einzeilige TOC-Darstellung."""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1] + "…"


def _fit_text(text: str, font: str, size: float, max_width: float) -> str:
    """Kürzt `text` pixelgenau auf `max_width` Punkte (mit Ellipse).

    Zeichen-basierte Kürzung ([:N]) reicht nicht: proportionale Fonts laufen
    bei langen Titeln unter die Nachbarspalte (R16-Design: „Aspe0%kte" auf dem
    Mappen-Deckblatt).
    """
    from reportlab.pdfbase.pdfmetrics import stringWidth

    if stringWidth(text, font, size) <= max_width:
        return text
    ell = "…"
    while text and stringWidth(text + ell, font, size) > max_width:
        text = text[:-1]
    return text + ell if text else ell


def _expiry_warning(valid_until: date | None) -> str:
    if valid_until is None:
        return ""
    today = date.today()
    delta = (valid_until - today).days
    if delta < 0:
        return "  [ABGELAUFEN]"
    if delta <= 90:
        return f"  [läuft ab in {delta} Tagen]"
    return ""


def _build_cover_pdf(
    org_name: str,
    pruefteil: str,
    docs: list[Document],
    qb_filter: list[str] | None,
    org=None,
    doc_start_pages: dict[int, int] | None = None,
    coverage: dict | None = None,
    slots: list[dict] | None = None,
) -> bytes:
    """Erzeugt Deckblatt + Vollständigkeits-Dashboard + Inhaltsverzeichnis als PDF-Bytes.

    doc_start_pages: optionales Mapping ``doc.id → 1-basierte Startseite`` im
        zusammengeführten Gesamt-PDF. Wenn gesetzt, wird je Inhaltsverzeichnis-
        Eintrag rechtsbündig die Startseite (".... S. N") ergänzt. Nur für den
        PDF-Gesamtmappen-Export relevant (ZIP/Legacy übergeben None).

    coverage: Ergebnis von compute_coverage(...) — wenn nicht übergeben, wird es
        zur Render-Zeit berechnet (Legacy-Pfad: ZIP-Export ohne DB-Aufruf).
    slots: Ergebnis von compute_slots(...) — für Lückenliste (Slot-Status je Slot).
        Wird aus coverage abgeleitet wenn None.
    """
    # ── P6a: Coverage + Slots berechnen (falls nicht übergeben) ─────────────
    from app.services import mappe_slots as _ms
    if coverage is None:
        coverage = _ms.compute_coverage(pruefteil, docs, date.today())
    if slots is None:
        slots = _ms.compute_slots(pruefteil, docs, date.today())

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)

    # ── Titelbereich ────────────────────────────────────────────────────
    c.setFont("Helvetica-Bold", 20)
    c.setFillColor(design.PRIMARY)
    c.drawString(MARGIN_LEFT, PAGE_H - 2.5 * cm, "QM-Cockpit")

    # Org-Logo oben rechts (Individualisierung, R16) — gemeinsamer Helper aus
    # fortbildung_cert_service (kapselt data-url-Parsing, SVG → None).
    if org is not None:
        from app.services.fortbildung_cert_service import _logo_image

        _img = _logo_image(org)
        if _img is not None:
            try:
                _iw, _ih = _img.getSize()
                _scale = min((4.5 * cm) / _iw, (1.8 * cm) / _ih)
                _w, _h = _iw * _scale, _ih * _scale
                c.drawImage(
                    _img,
                    PAGE_W - MARGIN_RIGHT - _w,
                    PAGE_H - 1.5 * cm - _h,
                    width=_w,
                    height=_h,
                    mask="auto",
                )
            except Exception:
                # Ein kaputtes Logo darf das Deckblatt nie crashen.
                pass

    c.setFont("Helvetica-Bold", 14)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT, PAGE_H - 3.5 * cm, "Prüfungsmappe")

    # Einrichtungs-Stammdaten (IK + Anschrift sind MD-Identifikationsmerkmale)
    ik = (getattr(org, "ik_number", None) or "").strip() if org is not None else ""
    addr_parts = []
    if org is not None:
        if org.street:
            addr_parts.append(org.street)
        plz_ort = f"{(org.postal_code or '').strip()} {(org.city or '').strip()}".strip()
        if plz_ort:
            addr_parts.append(plz_ort)
    address_line = ", ".join(addr_parts)

    c.setFont("Helvetica", 11)
    yy = PAGE_H - 4.2 * cm
    # #45: langen Einrichtungsnamen ggf. kürzen, damit er einzeilig bleibt
    c.drawString(MARGIN_LEFT, yy, f"Einrichtung: {_truncate_label(org_name, 55)}")
    yy -= 0.6 * cm
    c.drawString(MARGIN_LEFT, yy, f"IK-Nummer: {ik or '[bitte im Org-Profil eintragen]'}")
    yy -= 0.6 * cm
    c.drawString(MARGIN_LEFT, yy, f"Anschrift: {address_line or '[bitte im Org-Profil eintragen]'}")
    yy -= 0.6 * cm
    c.drawString(MARGIN_LEFT, yy, f"Prüfteil: {_PRUEFTEIL_LABEL.get(pruefteil, pruefteil)}")
    yy -= 0.6 * cm
    # Prüf-Verfahrensgrundlage (#42): die Qualitätsprüfung selbst beruht auf §§ 114 ff.
    # SGB XI (QPR-Richtlinien) — nicht auf der Dienst-Zulassung § 71.
    c.drawString(MARGIN_LEFT, yy, "Prüfgrundlage: Qualitätsprüfungs-Richtlinien (QPR) gem. §§ 114 ff. SGB XI")
    yy -= 0.6 * cm
    c.drawString(
        MARGIN_LEFT, yy,
        f"Erstellt am: {datetime.now().strftime('%d.%m.%Y %H:%M')} Uhr",
    )
    if qb_filter:
        yy -= 0.6 * cm
        c.drawString(MARGIN_LEFT, yy, f"Filter QB: {', '.join(sorted(qb_filter))}")

    # ── Globaler ENTWURF-Hinweis ─────────────────────────────────────────
    yy -= 0.9 * cm
    c.setFillColor(colors.HexColor("#FBEEE6"))
    c.rect(MARGIN_LEFT, yy - 1.0 * cm, CONTENT_WIDTH, 1.5 * cm, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#A04000"))
    c.setFont("Helvetica-Bold", 9)
    c.drawString(MARGIN_LEFT + 0.3 * cm, yy + 0.1 * cm, "⚠  Hinweis zu generierten Dokumenten")
    c.setFont("Helvetica", 8)
    for i, line in enumerate(_word_wrap(
        "Mit dem QM-Cockpit erzeugte Dokumente sind ENTWÜRFE. Vor Einreichung beim "
        "Medizinischen Dienst sind sie fachlich und rechtlich zu prüfen, zu "
        "ergänzen und durch die Leitung freizugeben.", max_chars=95)):
        c.drawString(MARGIN_LEFT + 0.3 * cm, yy - 0.35 * cm - i * 0.32 * cm, line)

    # Trennlinie
    y = yy - 1.4 * cm
    c.setStrokeColor(design.PRIMARY)
    c.setLineWidth(1.5)
    c.line(MARGIN_LEFT, y, PAGE_W - MARGIN_RIGHT, y)

    # ── P6a: Vollständigkeits-Dashboard ──────────────────────────────────
    # Gate: Selbstvorbereitung — NICHT amtliche Vollständigkeit (Falsch-grün-Schutz)
    y -= 0.5 * cm
    c.setFont("Helvetica-Bold", 12)
    c.setFillColor(design.PRIMARY)
    c.drawString(MARGIN_LEFT, y, "Vollständigkeit — Stand der Selbstvorbereitung")
    y -= 0.35 * cm
    c.setFont("Helvetica-Oblique", 7.5)
    c.setFillColor(design.TEXT_MUTED)
    c.drawString(
        MARGIN_LEFT, y,
        "Selbstvorbereitung gegen Katalog QPR 2026 — KEINE amtliche Vollständigkeitserklärung des MD.",
    )
    y -= 0.45 * cm

    # Gesamt-Coverage (Zeile 1: freigegeben; Zeile 2: inkl. Entwürfe)
    ov = coverage["overall"]
    req = ov["slots_required"]
    ful = ov["slots_fulfilled"]
    pct = ov["coverage_percent"]
    draft_pct = ov["draft_coverage_percent"]
    in_prog = ov["slots_in_progress"]

    # Ampelfarbe für Gesamt-% (nur für freigegebene Slots)
    if pct >= 80:
        _cov_color = design.AMPEL_GRUEN   # grün (Kontrast D9 ≥4.5:1 auf weiß)
    elif pct >= 50:
        _cov_color = design.AMPEL_GELB   # gelb/amber (D9-konform auf weiß)
    else:
        _cov_color = design.AMPEL_ROT   # rot (D9-konform auf weiß)

    c.setFont("Helvetica-Bold", 11)
    c.setFillColor(_cov_color)
    c.drawString(MARGIN_LEFT, y, f"Freigegeben: {ful} / {req} Pflicht-Slots ({pct} %)")
    c.setFillColor(colors.black)
    c.setFont("Helvetica", 9)
    y -= 0.42 * cm
    c.drawString(
        MARGIN_LEFT + 0.5 * cm, y,
        f"Inkl. Entwürfe (noch nicht freigegeben): {ful + in_prog} / {req} ({draft_pct} %)"
        " — Entwürfe zählen NICHT zur grünen Garantie-Zahl.",
    )
    y -= 0.5 * cm

    # QB-Tabelle: Spalten QB | Coverage-% | Erfüllt/Erford.
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(design.PRIMARY)
    col_qb = MARGIN_LEFT
    col_pct = MARGIN_LEFT + 5.8 * cm
    col_ist = MARGIN_LEFT + 9.0 * cm
    c.drawString(col_qb, y, "Qualitätsbereich")
    c.drawString(col_pct, y, "Freig. %")
    c.drawString(col_ist, y, "Erfüllt / Erforderlich")
    y -= 0.05 * cm
    c.setStrokeColor(colors.HexColor("#AAAAAA"))
    c.setLineWidth(0.5)
    c.line(MARGIN_LEFT, y, PAGE_W - MARGIN_RIGHT, y)
    y -= 0.32 * cm

    for b in coverage["by_qb"]:
        if y < 3.5 * cm:
            _draw_footer(c)
            c.showPage()
            y = PAGE_H - 2.5 * cm
        qb_k = b["qb_key"]
        qb_t = _qb_title_for(qb_k, pruefteil)
        b_pct = b["coverage_percent"]
        b_ful = b["slots_fulfilled"]
        b_req = b["slots_required"]
        # Ampel je QB
        if b_pct >= 80:
            _b_col = design.AMPEL_GRUEN
        elif b_pct >= 50:
            _b_col = design.AMPEL_GELB
        else:
            _b_col = design.AMPEL_ROT

        c.setFont("Helvetica", 9)
        c.setFillColor(colors.black)
        # Pixelgenau auf die Spaltenbreite kürzen — lange QB-Titel liefen
        # sonst unter die %-Spalte (R16-Design-Befund).
        c.drawString(
            col_qb, y,
            _fit_text(f"{qb_k} — {qb_t}", "Helvetica", 9, col_pct - col_qb - 8),
        )
        c.setFillColor(_b_col)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(col_pct, y, f"{b_pct} %")
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 9)
        c.drawString(col_ist, y, f"{b_ful} / {b_req}")
        y -= 0.38 * cm

    y -= 0.25 * cm

    # ── Lückenliste (prüfungskritisch) ────────────────────────────────────
    # Rot = leer/abgelaufen, Gelb = läuft ab, Orange = Entwurf/eigendokument
    _gap_slots = [s for s in slots if s["status"] in ("leer", "abgelaufen", "laeuft_ab", "entwurf", "eigendokument")]
    if _gap_slots:
        if y < 3.5 * cm:
            _draw_footer(c)
            c.showPage()
            y = PAGE_H - 2.5 * cm
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(design.PRIMARY)
        c.drawString(MARGIN_LEFT, y, "Prüfungskritische Lücken / Offene Punkte")
        # Voller Zeilenabstand — die Legende stand sonst IN der Überschrift.
        y -= 0.45 * cm
        c.setFont("Helvetica-Oblique", 7.5)
        c.setFillColor(design.TEXT_MUTED)
        c.drawString(MARGIN_LEFT, y,
                     "Rot = fehlt/abgelaufen  |  Orange = Entwurf/nicht freigegeben  |  Gelb = läuft demnächst ab")
        y -= 0.42 * cm
        c.setFont("Helvetica", 9)

        _STATUS_LABELS = {
            "leer":          ("FEHLT",         "#CC2200"),  # rot
            "abgelaufen":    ("ABGELAUFEN",     "#CC2200"),  # rot
            "laeuft_ab":     ("LÄUFT AB",       "#996600"),  # gelb/amber
            "entwurf":       ("ENTWURF",        "#A04000"),  # orange
            "eigendokument": ("NICHT FREIGEG.", "#A04000"),  # orange
        }
        for sg in _gap_slots:
            if y < 3.0 * cm:
                _draw_footer(c)
                c.showPage()
                y = PAGE_H - 2.5 * cm
            st = sg["status"]
            lbl, hex_col = _STATUS_LABELS.get(st, ("?", "#555555"))
            qb_d = sg.get("qb_key", "?")
            title = sg.get("title", "?")
            kind_suffix = " [Praxisnachweis]" if sg.get("kind") == "praxisnachweis" else ""
            # Gültigkeitsinfo wenn vorhanden
            vu_info = ""
            if sg.get("documents"):
                vus = [d.get("valid_until") for d in sg["documents"] if d.get("valid_until")]
                if vus:
                    vu_info = f" (bis {vus[0]})"
            # Status-Badge und Text in getrennten Spalten — der Leerzeichen-
            # Einzug war schmaler als „[NICHT FREIGEG.]" und wurde überdruckt
            # (R16-Design: „[FEHLQB1 …").
            label_col_w = 3.2 * cm
            c.setFillColor(colors.HexColor(hex_col))
            c.drawString(MARGIN_LEFT, y, f"[{lbl}]")
            c.setFillColor(colors.black)
            text_x = MARGIN_LEFT + label_col_w
            c.drawString(
                text_x, y,
                _fit_text(
                    f"{qb_d} · {title}{kind_suffix}{vu_info}",
                    "Helvetica", 9, PAGE_W - MARGIN_RIGHT - text_x,
                ),
            )
            y -= 0.38 * cm
        y -= 0.2 * cm

    # Trennlinie vor TOC
    c.setStrokeColor(design.PRIMARY)
    c.setLineWidth(1.0)
    c.line(MARGIN_LEFT, y, PAGE_W - MARGIN_RIGHT, y)
    y -= 0.4 * cm

    # ── Inhaltsverzeichnis (Soll-Ist) ────────────────────────────────────
    y -= 0.2 * cm
    c.setFont("Helvetica-Bold", 12)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT, y, "Inhaltsverzeichnis — Soll/Ist")
    y -= 0.8 * cm

    # Gruppiere nach QB (dann keine-QB)
    groups: dict[str | None, list[Document]] = {}
    for doc in docs:
        from app.services import mappe_slots
        groups.setdefault(mappe_slots.qb_display(doc.qb_key, pruefteil), []).append(doc)

    # Alle erwarteten QBs anzeigen (auch leere) → fehlende Bereiche sichtbar
    expected = _EXPECTED_QBS.get(pruefteil, ["QB1", "QB2", "QB3", "QB4", "QB5"])
    ordered_keys: list[str | None] = list(expected)
    for k in ["QB1", "QB2", "QB3", "QB4", "QB5"]:
        if k in groups and k not in ordered_keys:
            ordered_keys.append(k)
    if None in groups:
        ordered_keys.append(None)

    for qb in ordered_keys:
        if y < 3.0 * cm:
            _draw_footer(c)
            c.showPage()
            y = PAGE_H - 2.5 * cm

        if qb is None:
            heading = "Ohne Zuordnung"
        else:
            heading = f"{qb} — {_qb_title_for(qb, pruefteil)}"
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(design.PRIMARY)
        c.drawString(MARGIN_LEFT, y, heading)
        y -= 0.5 * cm

        qb_docs = sorted(groups.get(qb, []), key=lambda d: d.created_at or datetime.min)
        if not qb_docs:
            c.setFont("Helvetica-Oblique", 9)
            c.setFillColor(design.ENTWURF)
            c.drawString(MARGIN_LEFT, y, "  • Noch keine Dokumente vorhanden — bitte ergänzen")
            c.setFillColor(colors.black)
            y -= 0.4 * cm
            y -= 0.3 * cm
            continue

        for doc in qb_docs:
            if y < 3.0 * cm:
                _draw_footer(c)
                c.showPage()
                y = PAGE_H - 2.5 * cm

            warning = _expiry_warning(doc.valid_until)
            # #46: type_label aus vollständiger Mapping-Tabelle (kein Rohwert),
            #      Gültigkeitsblock nur wenn mind. ein Datum vorhanden.
            # Bevorzuge doc.type_label (KI-generiert), dann _DOC_TYPE_LABELS, dann Fallback.
            raw_type = getattr(doc, "type_label", None) or doc.doc_type
            type_label = _DOC_TYPE_LABELS.get(raw_type) or _DOC_TYPE_LABELS.get(doc.doc_type, "Dokument")
            # #45: Dokumenttitel kürzen damit TOC-Zeile einzeilig bleibt
            short_title = _truncate_label(doc.title, 48)
            validity = _fmt_validity(doc.valid_from, doc.valid_until)
            if validity:
                line_text = f"  • [{type_label}] {short_title} ({validity}){warning}"
            else:
                line_text = f"  • [{type_label}] {short_title}{warning}"
            wrapped = _word_wrap(line_text, max_chars=88)
            c.setFont("Helvetica", 9)
            c.setFillColor(colors.black)
            # Startseite im Gesamt-PDF (nur PDF-Export). Wird rechtsbündig auf der
            # ERSTEN Zeile des Eintrags ausgegeben.
            start_page = (doc_start_pages or {}).get(doc.id)
            first_line_y = y
            for line in wrapped:
                if warning and line == wrapped[-1]:
                    c.setFillColor(design.ENTWURF)
                c.drawString(MARGIN_LEFT, y, line)
                c.setFillColor(colors.black)
                y -= 0.4 * cm
            if start_page is not None:
                c.setFont("Helvetica", 9)
                c.setFillColor(design.PRIMARY)
                c.drawRightString(PAGE_W - MARGIN_RIGHT, first_line_y, f"S. {start_page}")
                c.setFillColor(colors.black)

        y -= 0.3 * cm

    if y < 4.0 * cm:
        _draw_footer(c)
        c.showPage()

    _draw_footer(c)
    c.save()
    return buf.getvalue()


def _qpr_sort_key(item_code: str) -> tuple:
    """Natürlicher QPR-Sort-Key: QB1.1.1 < QB1.2.1 < QB1.10.1 (numerisch je Segment).

    Aufbau: "QB<n>.<m>.<k>" — segmentiert und in int-Tupel gewandelt.
    Unbekannte/fehlerhafte Codes werden ans Ende sortiert.
    """
    import re
    parts = re.split(r"[.\-]", item_code.upper().replace("QB", ""))
    try:
        return tuple(int(p) for p in parts if p)
    except ValueError:
        return (9999,)


def build_item_index(
    pruefteil: str,
    docs,
    today: date,
    doc_start_pages: dict[int, int] | None = None,
) -> list[dict]:
    """P6b: Invertiertes Mapping item_code → Belege (natural-sortiert).

    Liefert eine Liste von Dicts:
      item_code, slot_key, slot_title, documents: [{id, title, start_page, doc_status}]

    Items OHNE Beleg sind explizit als solche enthalten (documents=[]).
    Sortierung: QPR-numerisch (QB1.1.1 < QB1.2.1 < QB1.10.1).
    """
    from app.services import mappe_slots as _ms

    slots = _ms.compute_slots(pruefteil, docs, today)

    # Invertierung: item_code → {slot_key, slot_title, documents}
    index: dict[str, dict] = {}
    for slot in slots:
        for ic in slot.get("item_codes", []):
            if ic not in index:
                index[ic] = {
                    "item_code": ic,
                    "slot_key": slot["slot_key"],
                    "slot_title": slot["title"],
                    "documents": [],
                }
            # Belege aus diesem Slot
            for doc_entry in slot.get("documents", []):
                doc_id = doc_entry["id"]
                sp = (doc_start_pages or {}).get(doc_id)
                index[ic]["documents"].append({
                    "id": doc_id,
                    "title": doc_entry.get("title", ""),
                    "start_page": sp,
                    "doc_status": doc_entry.get("doc_status", ""),
                })

    # Sortieren nach QPR-numerischem Key
    sorted_entries = sorted(index.values(), key=lambda e: _qpr_sort_key(e["item_code"]))
    return sorted_entries


def build_item_index_csv(
    pruefteil: str,
    docs,
    today: date,
    doc_start_pages: dict[int, int] | None = None,
) -> bytes:
    """P6b: item_index.csv als Bytes (UTF-8 mit BOM für Excel-Kompatibilität)."""
    import csv

    index = build_item_index(pruefteil, docs, today, doc_start_pages)
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(["Item-Code", "Slot", "Dokumenttitel", "Startseite", "Status"])
    for entry in index:
        if entry["documents"]:
            for d in entry["documents"]:
                sp = f"S. {d['start_page']}" if d.get("start_page") else "—"
                writer.writerow([
                    entry["item_code"],
                    entry["slot_title"],
                    d.get("title", ""),
                    sp,
                    d.get("doc_status", ""),
                ])
        else:
            writer.writerow([entry["item_code"], entry["slot_title"], "— kein Beleg hinterlegt", "—", "leer"])
    csv_text = buf.getvalue()
    return ("﻿" + csv_text).encode("utf-8")  # BOM für Excel


def _build_item_index_pdf(
    pruefteil: str,
    docs,
    today: date,
    doc_start_pages: dict[int, int] | None = None,
) -> bytes:
    """P6b: Item-Index-PDF (zweite Soll-Ist-Sektion im Deckblatt-PDF).

    Zweite TOC-Sektion „Nach Prüf-Item":
      - Alle item_codes des Prüfteils in QPR-Sortierung
      - je item_code: Belege mit Startseite (wenn doc_start_pages übergeben)
      - Items ohne Beleg explizit als „— kein Beleg hinterlegt"
    """
    index = build_item_index(pruefteil, docs, today, doc_start_pages)

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)

    # ── Titel ───────────────────────────────────────────────────────────
    c.setFont("Helvetica-Bold", 14)
    c.setFillColor(design.PRIMARY)
    c.drawString(MARGIN_LEFT, PAGE_H - 2.5 * cm, "Prüfer-Index — Nach Prüf-Item")
    c.setFont("Helvetica", 9)
    c.setFillColor(design.TEXT_MUTED)
    c.drawString(
        MARGIN_LEFT, PAGE_H - 3.1 * cm,
        "Alle QPR-Prüfpunkte des Prüfteils mit zugeordnetem Beleg (Startseite im Gesamt-PDF). "
        "Prüfteil: " + _PRUEFTEIL_LABEL.get(pruefteil, pruefteil),
    )
    y = PAGE_H - 3.8 * cm

    # Trennlinie
    c.setStrokeColor(design.PRIMARY)
    c.setLineWidth(1.0)
    c.line(MARGIN_LEFT, y, PAGE_W - MARGIN_RIGHT, y)
    y -= 0.45 * cm

    # ── Spalten-Header ───────────────────────────────────────────────────
    col_code = MARGIN_LEFT
    col_slot = MARGIN_LEFT + 2.8 * cm
    col_doc = MARGIN_LEFT + 8.5 * cm
    col_page = PAGE_W - MARGIN_RIGHT - 1.5 * cm

    c.setFont("Helvetica-Bold", 8.5)
    c.setFillColor(design.PRIMARY)
    c.drawString(col_code, y, "Item-Code")
    c.drawString(col_slot, y, "Slot / Prüfbereich")
    c.drawString(col_doc, y, "Beleg (Dokument)")
    c.drawString(col_page, y, "Seite")
    y -= 0.08 * cm
    c.setStrokeColor(colors.HexColor("#AAAAAA"))
    c.setLineWidth(0.5)
    c.line(MARGIN_LEFT, y, PAGE_W - MARGIN_RIGHT, y)
    y -= 0.35 * cm

    # Gruppenheader: wir zeigen je QB-Gruppe einen Header
    _last_qb = None
    for entry in index:
        # QB-Gruppe aus item_code (QB1.x.y → "QB1")
        ic = entry["item_code"]
        parts = ic.split(".")
        this_qb = parts[0] if parts else ""

        if this_qb != _last_qb:
            if y < 3.5 * cm:
                _draw_footer(c)
                c.showPage()
                y = PAGE_H - 2.5 * cm
            c.setFont("Helvetica-Bold", 9)
            c.setFillColor(design.PRIMARY)
            c.drawString(MARGIN_LEFT, y, f"{this_qb} — {_qb_title_for(this_qb, pruefteil)}")
            y -= 0.38 * cm
            _last_qb = this_qb

        if y < 3.0 * cm:
            _draw_footer(c)
            c.showPage()
            y = PAGE_H - 2.5 * cm

        slot_title_short = _truncate_label(entry["slot_title"], 28)

        if not entry["documents"]:
            # Kein Beleg — prüfungsrelevante Information
            c.setFont("Helvetica", 8.5)
            c.setFillColor(design.AMPEL_ROT)
            c.drawString(col_code, y, ic)
            c.setFillColor(design.TEXT_MUTED)
            c.drawString(col_slot, y, slot_title_short)
            c.drawString(col_doc, y, "— kein Beleg hinterlegt")
            c.drawString(col_page, y, "—")
            c.setFillColor(colors.black)
            y -= 0.36 * cm
        else:
            for i, d in enumerate(entry["documents"]):
                if y < 3.0 * cm:
                    _draw_footer(c)
                    c.showPage()
                    y = PAGE_H - 2.5 * cm
                doc_title_short = _truncate_label(d.get("title", ""), 22)
                sp_str = f"S. {d['start_page']}" if d.get("start_page") else "—"
                c.setFont("Helvetica", 8.5)
                c.setFillColor(colors.black)
                # Item-Code und Slot nur bei erster Zeile
                if i == 0:
                    c.drawString(col_code, y, ic)
                    c.drawString(col_slot, y, slot_title_short)
                c.drawString(col_doc, y, doc_title_short)
                c.setFillColor(design.PRIMARY)
                c.drawString(col_page, y, sp_str)
                c.setFillColor(colors.black)
                y -= 0.36 * cm

    _draw_footer(c)
    c.save()
    return buf.getvalue()


def _build_checklist_pdf(pruefteil: str, docs: list[Document]) -> bytes:
    """Checkliste „Was fehlt noch?" — listet je QB die selbst beizubringenden
    Praxisnachweise sowie alle noch nicht freigegebenen Entwürfe.
    """
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)

    c.setFont("Helvetica-Bold", 16)
    c.setFillColor(design.PRIMARY)
    c.drawString(MARGIN_LEFT, PAGE_H - 2.5 * cm, "Checkliste — Offene Punkte")
    c.setFont("Helvetica", 10)
    c.setFillColor(colors.black)
    y = PAGE_H - 3.4 * cm
    for line in _word_wrap(
        "Diese Mappe enthält generierte Dokument-Entwürfe. Für eine vollständige "
        "MD-Prüfung müssen zusätzlich die folgenden Nachweise aus dem laufenden "
        "Betrieb beigebracht und alle Entwürfe geprüft/freigegeben werden.",
        max_chars=95):
        c.drawString(MARGIN_LEFT, y, line)
        y -= 0.42 * cm
    y -= 0.3 * cm

    expected = _EXPECTED_QBS.get(pruefteil, ["QB1", "QB2", "QB3", "QB4", "QB5"])
    for qb in expected:
        if y < 3.5 * cm:
            _draw_footer(c)
            c.showPage()
            y = PAGE_H - 2.5 * cm
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(design.PRIMARY)
        c.drawString(MARGIN_LEFT, y, f"{qb} — {_qb_title_for(qb, pruefteil)}")
        y -= 0.55 * cm
        c.setFont("Helvetica", 9)
        c.setFillColor(colors.black)
        for item in _praxisnachweise_for(qb, pruefteil):
            if y < 3.0 * cm:
                _draw_footer(c)
                c.showPage()
                y = PAGE_H - 2.5 * cm
            for j, line in enumerate(_word_wrap(item, max_chars=88)):
                prefix = "  ☐ " if j == 0 else "      "
                c.drawString(MARGIN_LEFT, y, prefix + line)
                y -= 0.4 * cm
        y -= 0.3 * cm

    # Freizugebende Dokumente: Kriterium ist "nicht freigegeben" (Status),
    # NICHT mehr "generiert" — sonst gelten hochgeladene, ungeprüfte Dokumente
    # fälschlich als fertig (prüfungsrelevanter Bug, Phase 2).
    drafts = [d for d in docs if getattr(d, "status", "freigegeben") != "freigegeben"]
    if drafts:
        if y < 4.0 * cm:
            _draw_footer(c)
            c.showPage()
            y = PAGE_H - 2.5 * cm
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(colors.HexColor("#A04000"))
        c.drawString(MARGIN_LEFT, y, "Entwürfe — vor Einreichung zu prüfen & freizugeben")
        y -= 0.55 * cm
        c.setFont("Helvetica", 9)
        c.setFillColor(colors.black)
        for d in drafts:
            if y < 3.0 * cm:
                _draw_footer(c)
                c.showPage()
                y = PAGE_H - 2.5 * cm
            title = d.title.replace("[ENTWURF] ", "")
            for j, line in enumerate(_word_wrap(title, max_chars=88)):
                prefix = "  ☐ " if j == 0 else "      "
                c.drawString(MARGIN_LEFT, y, prefix + line)
                y -= 0.4 * cm

    _draw_footer(c)
    c.save()
    return buf.getvalue()


def _draw_footer(c: canvas.Canvas) -> None:
    c.setFont("Helvetica", 7)
    c.setFillColor(colors.grey)
    c.drawString(MARGIN_LEFT, 1.5 * cm, "Generiert vom QM-Cockpit — vertraulich")
    c.drawRightString(
        PAGE_W - MARGIN_RIGHT,
        1.5 * cm,
        f"Datum: {date.today().strftime('%d.%m.%Y')}",
    )


def _page_number_overlay(page_no: int, total: int, width: float, height: float) -> object:
    """Erzeugt eine transparente ReportLab-Seite mit „Seite X von N" zentriert
    am unteren Rand und gibt das pypdf-PageObject zurück (zum Überlagern via
    merge_page). Die Größe wird je Seite übergeben, damit das Overlay auch bei
    abweichenden Formaten (z. B. Querformat-Uploads) korrekt unten sitzt.

    Bewusst dezent (8 pt, grau, sehr tief am Rand) — zerstört bestehende
    Dokument-Footer nicht und kollidiert nicht mit dem Deckblatt-Footer
    (dieser steht links/rechts, das Overlay mittig).
    """
    from pypdf import PdfReader

    buf = io.BytesIO()
    oc = canvas.Canvas(buf, pagesize=(width, height))
    oc.setFont("Helvetica", 8)
    oc.setFillColor(colors.grey)
    oc.drawCentredString(width / 2.0, 0.85 * cm, f"Seite {page_no} von {total}")
    oc.save()
    buf.seek(0)
    return PdfReader(buf).pages[0]


def _outline_qb_label(qb: str | None, pruefteil: str) -> str:
    """Lesbarer QB-Gruppentitel für das PDF-Lesezeichen (Outline)."""
    if qb is None:
        return "Ohne Zuordnung"
    title = _qb_title_for(qb, pruefteil)
    return f"{qb} — {title}" if title else qb


def _collect_docs(
    db: Session,
    org_id: int,
    qb_filter: list[str] | None,
) -> list[Document]:
    """Lädt die relevanten Dokumente für die Mappe."""
    if qb_filter:
        docs: list[Document] = []
        for qb in qb_filter:
            docs.extend(document_repository.list_docs(db, org_id, qb_key=qb))
        # Dokumente ohne QB-Key immer einbeziehen (00_Ohne_Zuordnung)
        docs.extend(document_repository.list_docs(db, org_id, qb_key=None))
        return docs
    # Kein Filter → alle Dokumente (Sentinel = nicht übergeben)
    return document_repository.list_docs(db, org_id)


def _get_doc_bytes_for_mappe(doc: Document, org) -> bytes:
    """Liefert die Bytes für ein Dokument in der Mappe.

    Generierte Dokumente im Demo-Tarif → watermarkiertes PDF on-the-fly.
    Bezahlte/nicht-generierte Dokumente → gespeicherte Bytes.
    """
    is_generated = doc.generator_template_id is not None
    is_demo = org_is_demo(org) if org is not None else False

    if is_generated and is_demo:
        tdef = get_template(doc.generator_template_id)
        if tdef is not None:
            try:
                extra = doc.generator_context or {}
                context = _build_context(org, tdef, extra, doc=doc)
                return render_pdf(tdef, context, watermark=True)
            except Exception:
                pass  # Fallback auf gespeicherte Bytes

    with document_storage.open_stream(doc.storage_key) as f:
        return f.read()


def build_mappe_zip_to_file(
    db: Session,
    org_id: int,
    *,
    qb_filter: list[str] | None = None,
    org_name: str = "",
    pruefteil: str = "",
    org=None,
) -> str:
    """Erzeugt die vollständige Prüfungsmappe als temporäre ZIP-Datei.

    Schreibt das ZIP direkt auf Disk (nicht als bytes im RAM).
    Der Aufrufer ist für das Löschen der Datei verantwortlich.

    org: Org-Objekt für Demo-Wasserzeichen-Logik (optional).

    Returns:
        Absoluter Pfad zur temporären ZIP-Datei.
    """
    from app.services import mappe_slots as _ms_zip
    docs = _collect_docs(db, org_id, qb_filter)
    today = date.today()
    cov = _ms_zip.compute_coverage(pruefteil, docs, today)
    slots_data = _ms_zip.compute_slots(pruefteil, docs, today)
    cover_pdf = _build_cover_pdf(
        org_name, pruefteil, docs, qb_filter, org=org,
        coverage=cov, slots=slots_data,
    )
    checklist_pdf = _build_checklist_pdf(pruefteil, docs)
    # P6b: Item-Index (keine Startseiten im ZIP — doc_start_pages=None)
    item_index_pdf = _build_item_index_pdf(pruefteil, docs, today, doc_start_pages=None)
    item_index_csv = build_item_index_csv(pruefteil, docs, today, doc_start_pages=None)

    # Temporäre Datei anlegen (delete=False — Aufrufer löscht nach dem Senden)
    tmp = tempfile.NamedTemporaryFile(
        suffix=".zip", prefix="pruefungsmappe_", delete=False
    )
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("00_Deckblatt_Inhaltsverzeichnis.pdf", cover_pdf)
            zf.writestr("00_Checkliste_Offene_Punkte.pdf", checklist_pdf)
            zf.writestr("00_Pruefer_Item_Index.pdf", item_index_pdf)
            zf.writestr("00_item_index.csv", item_index_csv)

            for doc in docs:
                folder = _qb_folder_for(doc.qb_key, pruefteil)
                # Slash/Backslash im Titel würden beim Entpacken einen
                # Phantom-Unterordner erzeugen → defensiv ersetzen.
                clean_fn = doc.original_filename.replace("/", "-").replace("\\", "-")
                safe_name = f"{doc.id:06d}_{clean_fn}"
                zip_path = f"{folder}/{safe_name}"

                try:
                    doc_bytes = _get_doc_bytes_for_mappe(doc, org)
                    zf.writestr(zip_path, doc_bytes)
                except FileNotFoundError:
                    zf.writestr(
                        zip_path + ".missing.txt",
                        f"Datei nicht gefunden: {doc.storage_key}\n",
                    )
    except Exception:
        # Bei Fehler: tempfile aufräumen
        tmp.close()
        try:
            os.unlink(tmp.name)
        except OSError:
            pass
        raise

    tmp.close()
    return tmp.name


def build_mappe_pdf_to_file(
    db: Session,
    org_id: int,
    *,
    qb_filter: list[str] | None = None,
    org_name: str = "",
    pruefteil: str = "",
    org=None,
) -> str:
    """Erzeugt die Gesamtmappe als EIN zusammengefügtes, druckbares PDF.

    Reihenfolge: Deckblatt → Checkliste → alle Dokumente (nach QB sortiert).
    Es werden nur PDF-Dokumente zusammengeführt; Nicht-PDF-Uploads (Bilder/Word)
    sind in der Checkliste gelistet und liegen nur im ZIP-Export vor.
    Der Aufrufer löscht die temporäre Datei.

    Navigierbarkeit (P1-Fix): Die Mappe erhält PDF-Lesezeichen (Outline) je
    eingebettetem Dokument — gruppiert nach Qualitätsbereich —, eine durchlaufende
    Seitennummerierung („Seite X von N") als Overlay auf jeder Seite sowie
    Startseiten-Angaben je Inhaltsverzeichnis-Eintrag (zwei-Pass: erst Dokumente
    sammeln + Seitenoffsets berechnen, dann Deckblatt mit Seitenzahlen rendern).
    """
    import io
    from pypdf import PdfReader, PdfWriter

    from app.services import mappe_slots

    docs = _collect_docs(db, org_id, qb_filter)
    docs_sorted = sorted(docs, key=lambda d: _qb_folder_for(d.qb_key, pruefteil))
    today = date.today()

    # ── Pass 1: einbettbare PDF-Dokumente sammeln + Seitenanzahl ermitteln ──────
    # (doc, reader, page_count); nur gültige, lesbare PDFs landen hier.
    embedded: list[tuple[Document, PdfReader, int]] = []
    for doc in docs_sorted:
        try:
            doc_bytes = _get_doc_bytes_for_mappe(doc, org)
        except FileNotFoundError:
            continue
        if not doc_bytes or doc_bytes[:5] != b"%PDF-":
            continue  # Nicht-PDF (Bild/Word) → nur im ZIP, hier überspringen
        try:
            reader = PdfReader(io.BytesIO(doc_bytes))
            n = len(reader.pages)
        except Exception:
            continue  # z. B. verschlüsseltes/defektes PDF → überspringen
        if n <= 0:
            continue
        embedded.append((doc, reader, n))

    # Checkliste hängt nicht von Seitenoffsets ab → einmal bauen, Seiten zählen.
    checklist_bytes = _build_checklist_pdf(pruefteil, docs)
    checklist_pages = len(PdfReader(io.BytesIO(checklist_bytes)).pages)

    # Deckblatt-Seitenzahl ist stabil ggü. den Startseiten-Angaben (diese werden
    # rechtsbündig auf eine bereits existierende Zeile gezeichnet → kein Umbruch).
    # Daher: einmal ohne Offsets bauen, Seiten zählen → Offsets sind bekannt.
    # P6a: Coverage/Slots einmal berechnen und wiederverwenden (keine doppelte DB-Query).
    cov_pdf = mappe_slots.compute_coverage(pruefteil, docs, today)
    slots_pdf = mappe_slots.compute_slots(pruefteil, docs, today)

    cover_probe = _build_cover_pdf(
        org_name, pruefteil, docs, qb_filter, org=org,
        coverage=cov_pdf, slots=slots_pdf,
    )
    cover_pages = len(PdfReader(io.BytesIO(cover_probe)).pages)

    # P6b: Item-Index-PDF (ohne Seitenzahlen im ersten Pass)
    item_index_probe = _build_item_index_pdf(pruefteil, docs, today, doc_start_pages=None)
    item_index_pages = len(PdfReader(io.BytesIO(item_index_probe)).pages)

    # Startseite (1-basiert) je Dokument im Gesamt-PDF.
    # Reihenfolge: Deckblatt + Checkliste + Item-Index → dann Belege
    base = cover_pages + checklist_pages + item_index_pages
    doc_start_pages: dict[int, int] = {}
    running = base
    for doc, _reader, n in embedded:
        doc_start_pages[doc.id] = running + 1
        running += n

    # ── Pass 2: zusammenführen (Deckblatt mit Seitenzahlen + Item-Index + Outline) ─
    writer = PdfWriter()
    cover_bytes = _build_cover_pdf(
        org_name, pruefteil, docs, qb_filter, org=org,
        doc_start_pages=doc_start_pages,
        coverage=cov_pdf, slots=slots_pdf,
    )
    # P6b: Item-Index mit finalen Startseiten
    item_index_bytes = _build_item_index_pdf(pruefteil, docs, today, doc_start_pages=doc_start_pages)

    writer.append(PdfReader(io.BytesIO(cover_bytes)))
    writer.append(PdfReader(io.BytesIO(checklist_bytes)))
    writer.append(PdfReader(io.BytesIO(item_index_bytes)))

    # Dokumente anhängen und je QB-Gruppe einen Outline-Parent + je Dokument einen
    # Outline-Kind-Eintrag auf dessen erste Seite (0-basierter Writer-Index) setzen.
    qb_parents: dict[str | None, object] = {}
    for doc, reader, n in embedded:
        first_index = len(writer.pages)  # 0-basiert: erste Seite dieses Dokuments
        writer.append(reader)

        disp_qb = mappe_slots.qb_display(doc.qb_key, pruefteil) if doc.qb_key else None
        if disp_qb not in qb_parents:
            qb_parents[disp_qb] = writer.add_outline_item(
                _outline_qb_label(disp_qb, pruefteil), first_index
            )
        title = (doc.title or doc.original_filename or "Dokument").replace("[ENTWURF] ", "")
        writer.add_outline_item(title, first_index, parent=qb_parents[disp_qb])

    # ── Durchlaufende Seitenzahlen als dezentes Overlay über jede Seite ─────────
    total = len(writer.pages)
    for i, page in enumerate(writer.pages):
        try:
            w = float(page.mediabox.width)
            h = float(page.mediabox.height)
        except Exception:
            w, h = float(PAGE_W), float(PAGE_H)
        overlay = _page_number_overlay(i + 1, total, w, h)
        try:
            page.merge_page(overlay, over=True)
        except Exception:
            continue  # defensiv: einzelne Seite ohne Overlay ist akzeptabel

    # Lesezeichen-Leiste in PDF-Viewern standardmäßig aufklappen.
    if total and qb_parents:
        try:
            writer.page_mode = "/UseOutlines"
        except Exception:
            pass

    tmp = tempfile.NamedTemporaryFile(
        suffix=".pdf", prefix="gesamtmappe_", delete=False
    )
    try:
        writer.write(tmp)
    except Exception:
        tmp.close()
        try:
            os.unlink(tmp.name)
        except OSError:
            pass
        raise
    tmp.close()
    return tmp.name


def build_mappe_zip(
    db: Session,
    org_id: int,
    *,
    qb_filter: list[str] | None = None,
    org_name: str = "",
    pruefteil: str = "",
    org=None,
) -> bytes:
    """Erzeugt die vollständige Prüfungsmappe als ZIP-Bytes (Legacy-API).

    Wird intern von Tests genutzt. Für die API bitte build_mappe_zip_to_file
    verwenden.

    org: Org-Objekt für Demo-Wasserzeichen-Logik (optional).
    """
    from app.services import mappe_slots as _ms_legacy
    docs = _collect_docs(db, org_id, qb_filter)
    today = date.today()
    cov = _ms_legacy.compute_coverage(pruefteil, docs, today)
    slots_data = _ms_legacy.compute_slots(pruefteil, docs, today)
    cover_pdf = _build_cover_pdf(
        org_name, pruefteil, docs, qb_filter, org=org,
        coverage=cov, slots=slots_data,
    )
    checklist_pdf = _build_checklist_pdf(pruefteil, docs)
    item_index_pdf = _build_item_index_pdf(pruefteil, docs, today, doc_start_pages=None)
    item_index_csv = build_item_index_csv(pruefteil, docs, today, doc_start_pages=None)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("00_Deckblatt_Inhaltsverzeichnis.pdf", cover_pdf)
        zf.writestr("00_Checkliste_Offene_Punkte.pdf", checklist_pdf)
        zf.writestr("00_Pruefer_Item_Index.pdf", item_index_pdf)
        zf.writestr("00_item_index.csv", item_index_csv)

        for doc in docs:
            folder = _qb_folder_for(doc.qb_key, pruefteil)
            safe_name = f"{doc.id:06d}_{doc.original_filename}"
            zip_path = f"{folder}/{safe_name}"

            try:
                doc_bytes = _get_doc_bytes_for_mappe(doc, org)
                zf.writestr(zip_path, doc_bytes)
            except FileNotFoundError:
                zf.writestr(
                    zip_path + ".missing.txt",
                    f"Datei nicht gefunden: {doc.storage_key}\n",
                )

    return buf.getvalue()
