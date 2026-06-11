"""Readiness-PDF-Report.

Erzeugt einen ReportLab-PDF-Report für einen QPR-Readiness-Check:
- Deckblatt (Org, Datum, Prüfteil, Gesamt-Readiness + Ampel)
- Je QB: Ampel + Score + Item-Tabelle (Code, Frage gekürzt, Status)
- Abschließende Lückenliste

Vorlage: pruefungsmappe_service.py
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
from app.services import readiness_service

PAGE_W, PAGE_H = A4
MARGIN_LEFT = 2.5 * cm
MARGIN_RIGHT = 2.5 * cm
CONTENT_WIDTH = PAGE_W - MARGIN_LEFT - MARGIN_RIGHT

# Farb-/Label-Zuordnung je (typ-normalisiertem) Item-Status.
_STATUS_COLORS = {
    "A": design.AMPEL_GRUEN,
    "B": design.AMPEL_GELB,
    "C": design.AMPEL_ORANGE,
    "D": design.AMPEL_ROT,
    "ja": design.AMPEL_GRUEN,
    "nein": design.AMPEL_ROT,
    "bearbeitet": design.AMPEL_GRUEN,
    "offen": design.AMPEL_GRAU,
    "entfaellt": colors.grey,
    "tnz": colors.grey,
}

_STATUS_LABELS = {
    "A": "A", "B": "B", "C": "C", "D": "D",
    "ja": "ja", "nein": "nein", "tnz": "trifft n. zu",
    "bearbeitet": "bearbeitet", "offen": "offen", "entfaellt": "entfällt",
    # Alt-Werte (2026.1-Assessments)
    "erfuellt": "erfüllt", "teilweise": "teilweise", "nicht_zutreffend": "n. zutr.",
}

# Reihenfolge für die Verteilungs-Anzeige je Bewertungstyp.
_DIST_ORDER = {
    "ABCD": ["A", "B", "C", "D", "offen", "entfaellt"],
    "binaer": ["ja", "nein", "offen", "tnz"],
    "freitext": ["bearbeitet", "offen", "entfaellt"],
}

# #30: „Selbsteinschätzung" ersetzt durch „Bestandsaufnahme" (objektive Erfassung
# seit Intake-Redesign 24.5.2026 — kein Selbst-Benoten mehr).
DISCLAIMER = (
    "Bestandsaufnahme — keine MD-Bewertung. Dieser Report dokumentiert sachlich "
    "Ihren Vorbereitungsstand. Die verbindliche A/B/C/D-Bewertung trifft der "
    "Medizinische Dienst anhand einer Stichprobe versorgter Personen vor Ort."
)


def _normalize_for_display(status: str | None, typ: str) -> str:
    """Spiegelt readiness_service._normalize_status für die Anzeige (ohne Import-Zyklus-Risiko)."""
    if status is None:
        return "offen"
    if typ == "ABCD":
        return {"erfuellt": "A", "teilweise": "B", "nicht_zutreffend": "entfaellt"}.get(status, status)
    if typ == "binaer":
        return {"erfuellt": "ja", "teilweise": "nein", "nicht_zutreffend": "tnz"}.get(status, status)
    if status in ("erfuellt", "teilweise"):  # freitext: Alt-Status → bearbeitet
        return "bearbeitet"
    return status


def _distribution_text(qb_data: dict) -> str:
    """Baut z. B. „3× A · 1× C · 2× offen" aus qb_scores[*].counts."""
    counts = qb_data.get("counts") or {}
    typ = qb_data.get("bewertungstyp", "ABCD")
    order = _DIST_ORDER.get(typ, [])
    parts = [
        f"{counts[k]}× {_STATUS_LABELS.get(k, k)}"
        for k in order
        if counts.get(k, 0) > 0
    ]
    # unbekannte Buckets (z. B. Alt-Status) anhängen
    parts += [f"{n}× {_STATUS_LABELS.get(k, k)}" for k, n in counts.items() if k not in order and n > 0]
    return " · ".join(parts) if parts else "noch nicht bearbeitet"


def _draw_footer(c: canvas.Canvas, page_num: int) -> None:
    c.setFont("Helvetica", 7)
    c.setFillColor(colors.grey)
    c.drawString(MARGIN_LEFT, 1.5 * cm, "QM-Cockpit Readiness-Report — vertraulich")
    c.drawRightString(
        PAGE_W - MARGIN_RIGHT,
        1.5 * cm,
        f"Seite {page_num} | {date.today().strftime('%d.%m.%Y')}",
    )


def _truncate(text: str, max_len: int = 65) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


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
    if org is not None:
        catalog_tree = checklist_repository.filter_tree_for_org(catalog_tree, org)
    answers = readiness_repository.list_answers(db, org_id, assessment_id)
    answers_by_item_id = {a.item_id: a.status for a in answers}
    answers_map = {a.item_id: a for a in answers}

    # Individuelle Angaben aus der Bestandsaufnahme (intake-Freitext „Eigener Weg/Beleg")
    # je Item — individualisieren den Report mit dem konkreten Vorgehen der Org.
    from app.models.intake import IntakeQuestion, IntakeResponse

    intake_notes: dict[int, list[str]] = {}
    for ft, item_id in (
        db.query(IntakeResponse.freetext, IntakeQuestion.item_id)
        .join(IntakeQuestion, IntakeQuestion.id == IntakeResponse.question_id)
        .filter(
            IntakeResponse.org_id == org_id,
            IntakeResponse.assessment_id == assessment_id,
            IntakeResponse.freetext.isnot(None),
        )
        .all()
    ):
        if ft and ft.strip():
            intake_notes.setdefault(item_id, []).append(ft.strip())

    scores = readiness_service.compute_scores(catalog_tree, answers_by_item_id)

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    page_num = 1

    # ── Deckblatt ────────────────────────────────────────────────────────────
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

    # Gesamt-Fortschritt auf Deckblatt (KEINE Bewertungsnote — reiner Bearbeitungsstand).
    # Prozentwert wird dynamisch hinter das Label gesetzt (stringWidth), damit er das
    # Label nie überlagert — der frühere feste 6.5cm-Offset war kürzer als das Label.
    overall_score = scores["overall_score"]
    pct = f"{overall_score * 100:.0f}%" if overall_score is not None else "–"
    label = "Bearbeitungsstand:"
    label_y = PAGE_H - 7.0 * cm
    c.setFont("Helvetica-Bold", 13)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT, label_y, label)
    label_w = c.stringWidth(label, "Helvetica-Bold", 13)
    c.setFillColor(design.PRIMARY)
    c.drawString(MARGIN_LEFT + label_w + 0.4 * cm, label_y, pct)
    # Klarstellung: Bearbeitungsstand ist keine Qualitätsnote
    c.setFont("Helvetica", 8.5)
    c.setFillColor(colors.HexColor("#6B7280"))
    c.drawString(MARGIN_LEFT, label_y - 0.55 * cm, "Anteil beantworteter Fragen – keine Qualitätsnote.")

    # Disclaimer-Box (prominent, da Self-Assessment ≠ amtliche Prüfung)
    box_y = PAGE_H - 9.6 * cm
    c.setFillColor(colors.HexColor("#FFF8E1"))
    c.setStrokeColor(design.AMPEL_GELB)
    c.setLineWidth(0.8)
    c.roundRect(MARGIN_LEFT, box_y, CONTENT_WIDTH, 1.9 * cm, 4, stroke=1, fill=1)
    c.setFillColor(colors.HexColor("#8D6E00"))
    c.setFont("Helvetica-Bold", 9)
    c.drawString(MARGIN_LEFT + 0.4 * cm, box_y + 1.45 * cm, "Hinweis")
    c.setFont("Helvetica", 8)
    text_obj = c.beginText(MARGIN_LEFT + 0.4 * cm, box_y + 1.05 * cm)
    text_obj.setLeading(11)
    for line in textwrap.wrap(DISCLAIMER, width=105):
        text_obj.textLine(line)
    c.drawText(text_obj)

    # Trennlinie
    y = PAGE_H - 10.4 * cm
    c.setStrokeColor(design.PRIMARY)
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

    # ── Management-Überblick auf Seite 1 (behebt „Seite 1 leer", Tester ×9) ──
    _qb_titles: dict[str, str] = {}
    for _asp in catalog_tree:
        _qb_titles.setdefault(_asp.qb_key, _asp.qb_title)
    _ampel_colors = {
        "gruen": design.AMPEL_GRUEN,
        "gelb": design.AMPEL_GELB,
        "rot": design.AMPEL_ROT,
    }
    _ampel_labels = {"gruen": "bereit", "gelb": "in Arbeit", "rot": "Handlungsbedarf"}

    y -= 1.0 * cm
    c.setFont("Helvetica-Bold", 12)
    c.setFillColor(design.PRIMARY)
    c.drawString(MARGIN_LEFT, y, "Überblick je Qualitätsbereich")
    y -= 0.65 * cm
    for qb_key in sorted(scores["qb_scores"].keys()):
        qd = scores["qb_scores"][qb_key]
        ampel = qd.get("ampel")
        col = _ampel_colors.get(ampel, colors.grey)
        c.setFillColor(col)
        c.circle(MARGIN_LEFT + 0.12 * cm, y + 0.12 * cm, 0.12 * cm, stroke=0, fill=1)
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(MARGIN_LEFT + 0.5 * cm, y, _truncate(f"{qb_key}: {_qb_titles.get(qb_key, qb_key)}", 58))
        c.setFont("Helvetica-Bold", 8)
        c.setFillColor(col)
        c.drawRightString(PAGE_W - MARGIN_RIGHT, y, _ampel_labels.get(ampel, "—"))
        y -= 0.38 * cm
        c.setFont("Helvetica", 7.5)
        c.setFillColor(colors.grey)
        c.drawString(MARGIN_LEFT + 0.5 * cm, y, _truncate(_distribution_text(qd), 95))
        y -= 0.5 * cm

    # Wichtigste offene Punkte: nur echte Befunde (C/D bzw. nein). freitext (QB4,
    # beschreibend) ist KEINE Lücke → ausgeschlossen.
    _crit_rank = {"D": 0, "C": 1, "nein": 2}
    crit: list[tuple[int, str, str, str]] = []
    for asp in catalog_tree:
        typ = getattr(asp, "bewertungstyp", "ABCD") or "ABCD"
        if typ == "freitext":
            continue
        for item in asp._items:
            st = _normalize_for_display(answers_by_item_id.get(item.id), typ)
            if st in _crit_rank:
                crit.append((_crit_rank[st], item.item_code, item.text, st))
    crit.sort(key=lambda t: (t[0], t[1]))

    y -= 0.45 * cm
    c.setFont("Helvetica-Bold", 12)
    c.setFillColor(design.PRIMARY)
    c.drawString(MARGIN_LEFT, y, "Wichtigste offene Punkte")
    y -= 0.6 * cm
    if not crit:
        c.setFont("Helvetica", 9)
        c.setFillColor(colors.grey)
        c.drawString(MARGIN_LEFT, y, "Aktuell sind keine kritischen Punkte erfasst.")
    else:
        for _rank, code, text, st in crit[:7]:
            col = _STATUS_COLORS.get(st, colors.black)
            c.setFillColor(col)
            c.setFont("Helvetica-Bold", 8)
            c.drawString(MARGIN_LEFT, y, _STATUS_LABELS.get(st, st))
            c.setFillColor(colors.black)
            c.setFont("Helvetica", 8)
            c.drawString(MARGIN_LEFT + 1.0 * cm, y, _truncate(f"{code}  {text}", 90))
            y -= 0.48 * cm
        if len(crit) > 7:
            c.setFont("Helvetica-Oblique", 8)
            c.setFillColor(colors.grey)
            c.drawString(MARGIN_LEFT, y, f"… und {len(crit) - 7} weitere (Details auf den Folgeseiten).")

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
        qb_typ = qb_score_data.get("bewertungstyp", "ABCD")
        qb_worst = qb_score_data.get("worst")
        qb_title = aspects[0].qb_title if aspects else qb_key

        y = PAGE_H - 2.5 * cm

        # QB-Header
        c.setFont("Helvetica-Bold", 13)
        c.setFillColor(design.PRIMARY)
        c.drawString(MARGIN_LEFT, y, f"{qb_key}: {_truncate(qb_title, 70)}")
        y -= 0.6 * cm

        # Verteilung statt Ampel-Prozent (typ-bewusst)
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(colors.black)
        if qb_typ == "freitext":
            label = "Bearbeitung:"
        elif qb_typ == "binaer":
            label = "Erfüllung:"
        else:
            label = "Verteilung:"
        c.drawString(MARGIN_LEFT, y, label)
        c.setFont("Helvetica", 10)
        worst_col = _STATUS_COLORS.get(qb_worst, colors.black) if qb_worst else colors.black
        c.setFillColor(worst_col)
        dist = _distribution_text(qb_score_data)
        if qb_worst:
            dist += f"   (kritischster Punkt: {_STATUS_LABELS.get(qb_worst, qb_worst)})"
        c.drawString(MARGIN_LEFT + 2.3 * cm, y, _truncate(dist, 78))
        y -= 0.4 * cm

        # Trennlinie
        c.setStrokeColor(design.PRIMARY)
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
            aspect_typ = getattr(aspect, "bewertungstyp", "ABCD") or "ABCD"
            for item in aspect._items:
                if y < 3.5 * cm:
                    _draw_footer(c, page_num)
                    c.showPage()
                    page_num += 1
                    y = PAGE_H - 2.5 * cm

                raw_status = answers_by_item_id.get(item.id)
                disp = _normalize_for_display(raw_status, aspect_typ)
                status_label = _STATUS_LABELS.get(disp, disp)
                st_color = _STATUS_COLORS.get(disp, design.AMPEL_GRAU)

                c.setFont("Helvetica", 8)
                c.setFillColor(colors.black)
                c.drawString(MARGIN_LEFT, y, item.item_code)
                c.drawString(MARGIN_LEFT + 2.2 * cm, y, _truncate(item.text, 62))
                c.setFillColor(st_color)
                c.drawRightString(PAGE_W - MARGIN_RIGHT, y, status_label)
                y -= 0.38 * cm

                # Individuelle Angabe(n) der Org zu diesem Punkt („Ihr Vorgehen / Beleg").
                # #36: bei entfällt/tnz keinen „Ihr Vorgehen"-Block rendern — der
                # Freetext widerspricht dem Status und verwirrt den MD-Prüfer.
                _SKIP_NOTE_STATUSES = {"entfaellt", "tnz", "nicht_zutreffend"}
                if disp not in _SKIP_NOTE_STATUSES:
                    for note in intake_notes.get(item.id, []):
                        if y < 3.5 * cm:
                            _draw_footer(c, page_num)
                            c.showPage()
                            page_num += 1
                            y = PAGE_H - 2.5 * cm
                        c.setFont("Helvetica-Oblique", 7.5)
                        # #44: einheitliche Navy-Akzentfarbe (kein Teal-Split)
                        c.setFillColor(design.PRIMARY)
                        c.drawString(MARGIN_LEFT + 2.2 * cm, y, _truncate(f"Ihr Vorgehen: {note}", 90))
                        y -= 0.34 * cm

        _draw_footer(c, page_num)
        c.showPage()
        page_num += 1

    # ── Lückenliste ───────────────────────────────────────────────────────────
    gaps_result = readiness_service.build_gaps(db, org_id, assessment_id)
    if gaps_result and gaps_result["total_gaps"] > 0:
        y = PAGE_H - 2.5 * cm

        c.setFont("Helvetica-Bold", 14)
        c.setFillColor(design.PRIMARY)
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
            c.setFillColor(design.PRIMARY)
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
                c.drawString(MARGIN_LEFT + 2.2 * cm, y, _truncate(gap["text"], 55))
                # Status-Tag rechts (typ-bewusst gefärbt)
                gst = gap.get("status", "offen")
                tag = _STATUS_LABELS.get(gst, gst)
                if gap.get("negative_folgen"):
                    tag += " · neg. Folgen"
                c.setFont("Helvetica-Bold", 7)
                c.setFillColor(_STATUS_COLORS.get(gst, design.AMPEL_GRAU))
                c.drawRightString(PAGE_W - MARGIN_RIGHT, y, tag)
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
