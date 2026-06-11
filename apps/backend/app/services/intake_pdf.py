"""Maßnahmenplan-PDF (Bestandsaufnahme → priorisierte nächste Schritte).

Erzeugt einen ReportLab-PDF des aus der geführten Bestandsaufnahme abgeleiteten
Maßnahmenplans: Stärken + nach Dringlichkeit priorisierte Maßnahmen mit den
auslösbaren Aktionen (Vorlage/Prozess/Nachweis). Schwester von readiness_pdf.py
(gleiche Optik), aber speist sich aus intake_service.build_plan.
"""

from __future__ import annotations

import io
import textwrap
from datetime import date, datetime

from reportlab.lib import colors

from app.services import pdf_design_tokens as design
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.repositories import checklist_repository, readiness_repository
from app.repositories.organization_repository import get_organization_by_id
from app.services import intake_service

PAGE_W, PAGE_H = A4
MARGIN_LEFT = 2.5 * cm
MARGIN_RIGHT = 2.5 * cm
CONTENT_WIDTH = PAGE_W - MARGIN_LEFT - MARGIN_RIGHT
BOTTOM_LIMIT = 2.5 * cm

_AMPEL_COLORS = {
    "gruen": design.AMPEL_GRUEN,
    "gelb": design.AMPEL_GELB,
    "rot": design.AMPEL_ROT,
    "grau": design.AMPEL_GRAU,
}
_AMPEL_LABELS = {"gruen": "bereit", "gelb": "in Arbeit", "rot": "Handlungsbedarf", "grau": "offen"}

# Priorität (engine): 0 = eingetretene Gefährdung (D/severe), 1 = offene Lücke, 2 = im Aufbau.
_PRIO_META = {
    0: ("Dringend – eingetretene Gefährdung", design.AMPEL_ROT),
    1: ("Offene Lücke", design.AMPEL_ORANGE),
    2: ("Im Aufbau", design.AMPEL_GELB),
}

_ACTION_LABELS = {
    "dokument": "Vorlage erstellen",
    "prozess": "Prozess festlegen",
    "nachweis": "Nachweis ablegen",
}

DISCLAIMER = (
    "Dieser Maßnahmenplan beruht auf Ihren Angaben in der Bestandsaufnahme und zeigt "
    "die empfohlenen nächsten Schritte. Er ist keine MD-Bewertung — die verbindliche "
    "A/B/C/D-Bewertung trifft der Medizinische Dienst vor Ort."
)


def _footer(c: canvas.Canvas, page_num: int) -> None:
    c.setFont("Helvetica", 7)
    c.setFillColor(colors.grey)
    c.drawString(MARGIN_LEFT, 1.5 * cm, "QM-Cockpit Maßnahmenplan — vertraulich")
    c.drawRightString(
        PAGE_W - MARGIN_RIGHT, 1.5 * cm,
        f"Seite {page_num} | {date.today().strftime('%d.%m.%Y')}",
    )


def build_plan_pdf(db: Session, org_id: int, assessment_id: int) -> bytes:
    """Erzeugt den Maßnahmenplan als PDF-Bytes. Raises ValueError wenn Assessment fehlt."""
    assessment = readiness_repository.get_assessment(db, org_id, assessment_id)
    if assessment is None:
        raise ValueError(f"Assessment {assessment_id} nicht gefunden")

    org = get_organization_by_id(db, org_id)
    org_name = org.name if org else str(org_id)
    pruefteil = org.pruefteil if org else "?"

    plan = intake_service.build_plan(db, org_id, assessment)

    # QB-Titel für die Anzeige (aus dem Katalogbaum des Assessments).
    qb_titles: dict[str, str] = {}
    for asp in checklist_repository.get_tree(db, assessment.version_id):
        qb_titles.setdefault(asp.qb_key, asp.qb_title)

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    state = {"page": 1}

    def new_page() -> float:
        _footer(c, state["page"])
        c.showPage()
        state["page"] += 1
        return PAGE_H - 2.5 * cm

    def ensure(y: float, needed: float) -> float:
        return new_page() if y - needed < BOTTOM_LIMIT else y

    # ── Kopf ───────────────────────────────────────────────────────────────────
    c.setFont("Helvetica-Bold", 20)
    c.setFillColor(design.PRIMARY)
    c.drawString(MARGIN_LEFT, PAGE_H - 2.5 * cm, "QM-Cockpit")

    # Org-Logo oben rechts (Individualisierung, R16 — „Logo auf allen
    # generierten Dokumenten").
    if org is not None:
        from app.services.fortbildung_cert_service import _logo_image

        _img = _logo_image(org)
        if _img is not None:
            try:
                _iw, _ih = _img.getSize()
                _scale = min((4.5 * cm) / _iw, (1.8 * cm) / _ih)
                _w, _h = _iw * _scale, _ih * _scale
                c.drawImage(
                    _img, PAGE_W - MARGIN_RIGHT - _w, PAGE_H - 1.5 * cm - _h,
                    width=_w, height=_h, mask="auto",
                )
            except Exception:
                pass

    c.setFont("Helvetica-Bold", 14)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT, PAGE_H - 3.4 * cm, "Maßnahmenplan")

    c.setFont("Helvetica", 11)
    c.drawString(MARGIN_LEFT, PAGE_H - 4.2 * cm, f"Einrichtung: {org_name}")
    c.drawString(MARGIN_LEFT, PAGE_H - 4.8 * cm, f"Prüfteil: {pruefteil}")
    c.drawString(
        MARGIN_LEFT, PAGE_H - 5.4 * cm,
        f"Erstellt am: {datetime.utcnow().strftime('%d.%m.%Y %H:%M')} UTC",
    )

    answered = plan.get("answered_questions", 0)
    total = plan.get("total_questions", 0)
    c.setFont("Helvetica", 10)
    c.setFillColor(colors.HexColor("#6B7280"))
    c.drawString(MARGIN_LEFT, PAGE_H - 6.0 * cm, f"Beantwortete Fragen: {answered} von {total}")

    # Gesamt-Ampel-Badge
    overall = plan.get("overall_ampel", "grau")
    c.setFillColor(_AMPEL_COLORS.get(overall, _AMPEL_COLORS["grau"]))
    c.roundRect(MARGIN_LEFT, PAGE_H - 6.95 * cm, 5.2 * cm, 0.7 * cm, 4, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(MARGIN_LEFT + 0.3 * cm, PAGE_H - 6.78 * cm,
                 f"Gesamt: {_AMPEL_LABELS.get(overall, 'offen')}")

    # Disclaimer-Box
    box_y = PAGE_H - 9.1 * cm
    c.setFillColor(colors.HexColor("#FFF8E1"))
    c.setStrokeColor(design.AMPEL_GELB)
    c.setLineWidth(0.8)
    c.roundRect(MARGIN_LEFT, box_y, CONTENT_WIDTH, 1.9 * cm, 4, stroke=1, fill=1)
    c.setFillColor(colors.HexColor("#8D6E00"))
    c.setFont("Helvetica-Bold", 9)
    c.drawString(MARGIN_LEFT + 0.4 * cm, box_y + 1.45 * cm, "Hinweis")
    c.setFont("Helvetica", 8)
    t = c.beginText(MARGIN_LEFT + 0.4 * cm, box_y + 1.05 * cm)
    t.setLeading(11)
    for line in textwrap.wrap(DISCLAIMER, width=105):
        t.textLine(line)
    c.drawText(t)

    y = box_y - 1.0 * cm

    # ── Stärken (#37: mit lesbarem Item-Text) ────────────────────────────────────
    staerken = plan.get("staerken") or []
    if staerken:
        y = ensure(y, 1.2 * cm)
        c.setFont("Helvetica-Bold", 12)
        c.setFillColor(design.AMPEL_GRUEN)
        c.drawString(MARGIN_LEFT, y, "Ihre Stärken")
        y -= 0.6 * cm
        for s in staerken:
            # staerken-Einträge sind dicts mit item_code, qb_key, text
            if isinstance(s, dict):
                item_code = s.get("item_code", "")
                qb_key = s.get("qb_key", "")
                text = s.get("text", "") or item_code
            else:
                # Rückwärtskompatibilität: altes Format war ein reiner String (item_code)
                item_code = str(s)
                qb_key = ""
                text = item_code
            head = f"{qb_key} · {item_code}" if qb_key else item_code
            y = ensure(y, 0.9 * cm)
            c.setFont("Helvetica-Bold", 9.5)
            c.setFillColor(design.AMPEL_GRUEN)
            c.drawString(MARGIN_LEFT + 0.2 * cm, y, head)
            y -= 0.42 * cm
            c.setFont("Helvetica", 9)
            c.setFillColor(colors.HexColor("#1B5E20"))
            for line in textwrap.wrap(text, width=98):
                y = ensure(y, 0.42 * cm)
                c.drawString(MARGIN_LEFT + 0.4 * cm, y, line)
                y -= 0.42 * cm
            y -= 0.15 * cm
        y -= 0.3 * cm

    # ── Maßnahmen ──────────────────────────────────────────────────────────────
    massnahmen = plan.get("massnahmen") or []
    y = ensure(y, 1.2 * cm)
    c.setFont("Helvetica-Bold", 12)
    c.setFillColor(design.PRIMARY)
    c.drawString(MARGIN_LEFT, y, "Empfohlene Maßnahmen")
    y -= 0.2 * cm
    c.setStrokeColor(design.PRIMARY)
    c.setLineWidth(1.0)
    c.line(MARGIN_LEFT, y, PAGE_W - MARGIN_RIGHT, y)
    y -= 0.7 * cm

    if not massnahmen:
        c.setFont("Helvetica", 10)
        c.setFillColor(design.AMPEL_GRUEN)
        c.drawString(MARGIN_LEFT, y, "Keine offenen Maßnahmen – alle beantworteten Punkte sind bereit. ✓")
        y -= 0.6 * cm

    last_prio = None
    for m in massnahmen:
        prio = m.get("prioritaet", 1)
        if prio != last_prio:
            label, color = _PRIO_META.get(prio, _PRIO_META[1])
            y = ensure(y, 1.0 * cm)
            y -= 0.2 * cm
            c.setFont("Helvetica-Bold", 10.5)
            c.setFillColor(color)
            c.drawString(MARGIN_LEFT, y, label)
            y -= 0.55 * cm
            last_prio = prio

        qb = m.get("qb_key", "")
        code = m.get("item_code", "")
        text = m.get("text", "") or ""
        head = f"{qb} · {code}"
        y = ensure(y, 0.9 * cm)
        c.setFont("Helvetica-Bold", 9.5)
        c.setFillColor(colors.black)
        c.drawString(MARGIN_LEFT + 0.2 * cm, y, head)
        y -= 0.45 * cm
        c.setFont("Helvetica", 9)
        c.setFillColor(colors.HexColor("#374151"))
        for line in textwrap.wrap(text, width=98):
            y = ensure(y, 0.45 * cm)
            c.drawString(MARGIN_LEFT + 0.2 * cm, y, line)
            y -= 0.42 * cm

        for a in m.get("actions") or []:
            kind = _ACTION_LABELS.get(a.get("action_kind", ""), a.get("action_kind", ""))
            target = a.get("target", "") or ""
            y = ensure(y, 0.45 * cm)
            c.setFont("Helvetica-Oblique", 8.5)
            c.setFillColor(colors.HexColor("#1A5276"))
            c.drawString(MARGIN_LEFT + 0.6 * cm, y, f"→ {kind}: {target}")
            y -= 0.42 * cm
        y -= 0.25 * cm

    _footer(c, state["page"])
    c.showPage()
    c.save()
    return buf.getvalue()
