"""Readiness-PDF-Report.

Erzeugt einen ReportLab-PDF-Report für einen QPR-Readiness-Check:
- Deckblatt (Org, Datum, Prüfteil, Gesamt-Readiness + Ampel)
- Je QB: Ampel + Score + Item-Tabelle (Code, Frage gekürzt, Status)
- Abschließende Lückenliste

Vorlage: pruefungsmappe_service.py
"""

from __future__ import annotations

import io
from datetime import date, datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.repositories import checklist_repository, readiness_repository
from app.repositories.organization_repository import get_organization_by_id
from app.services import readiness_service

PAGE_W, PAGE_H = A4
MARGIN_LEFT = 2.5 * cm
MARGIN_RIGHT = 2.5 * cm
CONTENT_WIDTH = PAGE_W - MARGIN_LEFT - MARGIN_RIGHT

_AMPEL_COLORS = {
    "gruen": colors.HexColor("#2E7D32"),
    "gelb": colors.HexColor("#F9A825"),
    "rot": colors.HexColor("#C62828"),
    "n/a": colors.grey,
}

_STATUS_LABELS = {
    "erfuellt": "erfüllt",
    "teilweise": "teilweise",
    "offen": "offen",
    "nicht_zutreffend": "n. zutr.",
}


def _draw_footer(c: canvas.Canvas, page_num: int) -> None:
    c.setFont("Helvetica", 7)
    c.setFillColor(colors.grey)
    c.drawString(MARGIN_LEFT, 1.5 * cm, "QPR-2026 Readiness-Report — vertraulich")
    c.drawRightString(
        PAGE_W - MARGIN_RIGHT,
        1.5 * cm,
        f"Seite {page_num} | {date.today().strftime('%d.%m.%Y')}",
    )


def _truncate(text: str, max_len: int = 65) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


def _ampel_label(ampel: str, score: float | None) -> str:
    if ampel == "n/a":
        return "n/a (alle nicht zutreffend)"
    pct = f"{score * 100:.1f}%" if score is not None else "–"
    labels = {"gruen": "Grün", "gelb": "Gelb", "rot": "Rot"}
    return f"{labels.get(ampel, ampel)} ({pct})"


def build_report_pdf(
    db: Session,
    org_id: int,
    assessment_id: int,
) -> bytes:
    """Erzeugt Readiness-Report als PDF-Bytes.

    Raises ValueError wenn Assessment nicht gefunden.
    """
    assessment = readiness_repository.get_assessment(db, org_id, assessment_id)
    if assessment is None:
        raise ValueError(f"Assessment {assessment_id} nicht gefunden")

    org = get_organization_by_id(db, org_id)
    org_name = org.name if org else str(org_id)
    pruefteil = org.pruefteil if org else "?"

    catalog_tree = checklist_repository.get_tree(db, assessment.version_id)
    answers = readiness_repository.list_answers(db, org_id, assessment_id)
    answers_by_item_id = {a.item_id: a.status for a in answers}
    answers_map = {a.item_id: a for a in answers}

    scores = readiness_service.compute_scores(catalog_tree, answers_by_item_id)

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    page_num = 1

    # ── Deckblatt ────────────────────────────────────────────────────────────
    c.setFont("Helvetica-Bold", 20)
    c.setFillColor(colors.HexColor("#1A3A5C"))
    c.drawString(MARGIN_LEFT, PAGE_H - 2.5 * cm, "QPR-2026")

    c.setFont("Helvetica-Bold", 14)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT, PAGE_H - 3.4 * cm, "Readiness-Report")

    c.setFont("Helvetica", 11)
    c.drawString(MARGIN_LEFT, PAGE_H - 4.2 * cm, f"Einrichtung: {org_name}")
    c.drawString(MARGIN_LEFT, PAGE_H - 4.8 * cm, f"Prüfteil: {pruefteil}")
    title_text = assessment.title or "–"
    c.drawString(MARGIN_LEFT, PAGE_H - 5.4 * cm, f"Assessment: {title_text}")
    c.drawString(
        MARGIN_LEFT,
        PAGE_H - 6.0 * cm,
        f"Erstellt am: {datetime.utcnow().strftime('%d.%m.%Y %H:%M')} UTC",
    )

    # Gesamt-Ampel auf Deckblatt
    overall_score = scores["overall_score"]
    overall_ampel = scores["overall_ampel"]
    ampel_col = _AMPEL_COLORS.get(overall_ampel, colors.grey)
    c.setFont("Helvetica-Bold", 13)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT, PAGE_H - 7.0 * cm, "Gesamt-Readiness:")
    c.setFillColor(ampel_col)
    c.drawString(
        MARGIN_LEFT + 5.5 * cm,
        PAGE_H - 7.0 * cm,
        _ampel_label(overall_ampel, overall_score),
    )

    # Trennlinie
    y = PAGE_H - 7.8 * cm
    c.setStrokeColor(colors.HexColor("#1A3A5C"))
    c.setLineWidth(1.5)
    c.line(MARGIN_LEFT, y, PAGE_W - MARGIN_RIGHT, y)

    # Statistik
    y -= 0.7 * cm
    c.setFont("Helvetica", 10)
    c.setFillColor(colors.black)
    stats = (
        f"Items gesamt: {scores['total_items']}  |  "
        f"Beantwortet: {scores['total_answered']}  |  "
        f"Ausgeschlossen: {scores['total_excluded']}"
    )
    c.drawString(MARGIN_LEFT, y, stats)

    _draw_footer(c, page_num)
    c.showPage()
    page_num += 1

    # ── QB-Seiten ─────────────────────────────────────────────────────────────
    # Aspekte nach QB gruppieren
    aspects_by_qb: dict[str, list] = {}
    for aspect in catalog_tree:
        aspects_by_qb.setdefault(aspect.qb_key, []).append(aspect)

    for qb_key in sorted(aspects_by_qb.keys()):
        aspects = aspects_by_qb[qb_key]
        qb_score_data = scores["qb_scores"].get(qb_key, {})
        qb_score = qb_score_data.get("score")
        qb_ampel = qb_score_data.get("ampel", "n/a")
        qb_title = aspects[0].qb_title if aspects else qb_key

        y = PAGE_H - 2.5 * cm

        # QB-Header
        c.setFont("Helvetica-Bold", 13)
        c.setFillColor(colors.HexColor("#1A3A5C"))
        c.drawString(MARGIN_LEFT, y, f"{qb_key}: {qb_title}")
        y -= 0.6 * cm

        # Ampel
        ampel_col = _AMPEL_COLORS.get(qb_ampel, colors.grey)
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(colors.black)
        c.drawString(MARGIN_LEFT, y, "Status:")
        c.setFillColor(ampel_col)
        c.drawString(MARGIN_LEFT + 2.0 * cm, y, _ampel_label(qb_ampel, qb_score))
        y -= 0.4 * cm

        # Trennlinie
        c.setStrokeColor(colors.HexColor("#1A3A5C"))
        c.setLineWidth(0.8)
        c.line(MARGIN_LEFT, y, PAGE_W - MARGIN_RIGHT, y)
        y -= 0.5 * cm

        # Tabellen-Header
        c.setFont("Helvetica-Bold", 8)
        c.setFillColor(colors.black)
        c.drawString(MARGIN_LEFT, y, "Code")
        c.drawString(MARGIN_LEFT + 2.2 * cm, y, "Kriterium")
        c.drawRightString(PAGE_W - MARGIN_RIGHT, y, "Status")
        y -= 0.4 * cm
        c.setLineWidth(0.3)
        c.line(MARGIN_LEFT, y + 0.1 * cm, PAGE_W - MARGIN_RIGHT, y + 0.1 * cm)
        y -= 0.1 * cm

        # Items
        for aspect in aspects:
            for item in aspect._items:
                if y < 3.5 * cm:
                    _draw_footer(c, page_num)
                    c.showPage()
                    page_num += 1
                    y = PAGE_H - 2.5 * cm

                item_status = answers_by_item_id.get(item.id)
                status_label = _STATUS_LABELS.get(item_status or "offen", item_status or "offen")

                # Status-Farbe
                if item_status == "erfuellt":
                    st_color = _AMPEL_COLORS["gruen"]
                elif item_status == "teilweise":
                    st_color = _AMPEL_COLORS["gelb"]
                elif item_status == "nicht_zutreffend":
                    st_color = colors.grey
                else:
                    st_color = _AMPEL_COLORS["rot"]

                c.setFont("Helvetica", 8)
                c.setFillColor(colors.black)
                c.drawString(MARGIN_LEFT, y, item.item_code)
                c.drawString(MARGIN_LEFT + 2.2 * cm, y, _truncate(item.text, 62))
                c.setFillColor(st_color)
                c.drawRightString(PAGE_W - MARGIN_RIGHT, y, status_label)
                y -= 0.38 * cm

        _draw_footer(c, page_num)
        c.showPage()
        page_num += 1

    # ── Lückenliste ───────────────────────────────────────────────────────────
    gaps_result = readiness_service.build_gaps(db, org_id, assessment_id)
    if gaps_result and gaps_result["total_gaps"] > 0:
        y = PAGE_H - 2.5 * cm

        c.setFont("Helvetica-Bold", 14)
        c.setFillColor(colors.HexColor("#1A3A5C"))
        c.drawString(MARGIN_LEFT, y, "Lückenliste — Handlungsbedarf")
        y -= 0.5 * cm
        c.setFont("Helvetica", 10)
        c.setFillColor(colors.black)
        c.drawString(MARGIN_LEFT, y, f"Insgesamt {gaps_result['total_gaps']} offene Punkte")
        y -= 0.6 * cm

        for qb_key in sorted(gaps_result["gaps_by_qb"].keys()):
            gaps = gaps_result["gaps_by_qb"][qb_key]
            if not gaps:
                continue

            if y < 5.0 * cm:
                _draw_footer(c, page_num)
                c.showPage()
                page_num += 1
                y = PAGE_H - 2.5 * cm

            c.setFont("Helvetica-Bold", 11)
            c.setFillColor(colors.HexColor("#1A3A5C"))
            c.drawString(MARGIN_LEFT, y, f"{qb_key} ({len(gaps)} Lücken)")
            y -= 0.5 * cm

            for gap in gaps:
                if y < 3.5 * cm:
                    _draw_footer(c, page_num)
                    c.showPage()
                    page_num += 1
                    y = PAGE_H - 2.5 * cm

                c.setFont("Helvetica-Bold", 8)
                c.setFillColor(colors.black)
                c.drawString(MARGIN_LEFT, y, f"[{gap['item_code']}]")
                c.setFont("Helvetica", 8)
                c.drawString(MARGIN_LEFT + 2.2 * cm, y, _truncate(gap["text"], 62))
                y -= 0.35 * cm

                if gap.get("evidence_hint"):
                    c.setFont("Helvetica-Oblique", 7)
                    c.setFillColor(colors.HexColor("#555555"))
                    c.drawString(MARGIN_LEFT + 0.5 * cm, y, f"Nachweise: {_truncate(gap['evidence_hint'], 75)}")
                    y -= 0.35 * cm
                    c.setFillColor(colors.black)

        _draw_footer(c, page_num)
        c.showPage()

    c.save()
    return buf.getvalue()
