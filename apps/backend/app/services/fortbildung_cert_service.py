"""Fortbildungs-Zertifikate (Teilnahmebescheinigungen) erzeugen + ablegen.

Aus einem Eintrag der StaffMember.training_history ({theme,date,hours?}) wird ein
PDF (ReportLab — lokal testbar, KEIN WeasyPrint) erzeugt und als Document in der
documents-Tabelle abgelegt. Es landet im Fortbildungsnachweis-Slot der
Prüfungsmappe (`qb5.fortbildungsnachweise`, qb_key=QB5, doc_type=fortbildungsnachweis;
in 1b zeigt die Mappe diesen QB5-Inhalt als QB3 an — siehe mappe_slots.qb_display).

Konservatives Wording: Es ist eine VOM DIENST ausgestellte Bescheinigung über die
Teilnahme an einer (in der Regel internen) Fortbildung — KEINE extern akkreditierte
Zertifizierung. Das Dokument vermeidet Falschversprechen entsprechend.
"""

from __future__ import annotations

import base64
import binascii
import io
import re
from datetime import date, datetime

from reportlab.lib import colors

from app.services import pdf_design_tokens as design
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.repositories import document_repository
from app.services import audit_service, document_storage

# Mappe-Slot-Bindung für den Fortbildungsnachweis (siehe mappe_slots.MAPPE_SLOTS).
SLOT_KEY = "qb5.fortbildungsnachweise"
QB_KEY = "QB5"
DOC_TYPE = "fortbildungsnachweis"

PAGE_W, PAGE_H = A4
MARGIN_LEFT = 2.5 * cm
MARGIN_RIGHT = 2.5 * cm
CONTENT_WIDTH = PAGE_W - MARGIN_LEFT - MARGIN_RIGHT

_NAVY = design.PRIMARY


def _fmt_date(d: date | None) -> str:
    return d.strftime("%d.%m.%Y") if d else ""


def _parse_date(value) -> date | None:
    """Akzeptiert date oder ISO-/dd.mm.yyyy-String. None bei leer/ungültig."""
    if value is None or value == "":
        return None
    if isinstance(value, date):
        return value
    s = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def _logo_image(org: Organization) -> ImageReader | None:
    """Liefert ein ImageReader aus org.logo_data_url (data:image/...;base64,...)
    oder None, wenn kein/ungültiges Logo."""
    data_url = getattr(org, "logo_data_url", None)
    if not data_url:
        return None
    m = re.match(r"^data:image/[\w.+-]+;base64,(.+)$", data_url, re.DOTALL)
    if not m:
        return None
    try:
        raw = base64.b64decode(m.group(1))
        return ImageReader(io.BytesIO(raw))
    except (binascii.Error, ValueError, OSError):
        return None


def _issuer_name(org: Organization) -> str:
    """Ausstellende Einrichtung — bevorzugt legal_name, sonst Anzeigename."""
    return (getattr(org, "legal_name", None) or org.name or "").strip()


def build_certificate_pdf(
    org: Organization,
    staff: StaffMember,
    *,
    theme: str,
    training_date: date | None,
    hours: float | int | None = None,
    referent: str | None = None,
    inhalte: str | None = None,
) -> bytes:
    """Erzeugt das Teilnahmebescheinigungs-PDF als Bytes."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)

    org_name = (org.name or "").strip()

    # ── Kopf: Logo + Org-Name ────────────────────────────────────────────
    top = PAGE_H - 2.3 * cm
    logo = _logo_image(org)
    if logo is not None:
        try:
            iw, ih = logo.getSize()
            max_h = 2.0 * cm
            max_w = 5.0 * cm
            scale = min(max_w / iw, max_h / ih)
            dw, dh = iw * scale, ih * scale
            c.drawImage(
                logo, MARGIN_LEFT, top - dh + 0.3 * cm, width=dw, height=dh,
                preserveAspectRatio=True, mask="auto",
            )
            text_x = MARGIN_LEFT + dw + 0.6 * cm
        except Exception:
            text_x = MARGIN_LEFT
    else:
        text_x = MARGIN_LEFT

    c.setFont("Helvetica-Bold", 13)
    c.setFillColor(_NAVY)
    c.drawString(text_x, top - 0.2 * cm, org_name or "Pflegedienst")
    c.setFont("Helvetica", 8)
    c.setFillColor(design.TEXT_MUTED)
    addr_parts = []
    if getattr(org, "street", None):
        addr_parts.append(org.street)
    plz_ort = f"{(org.postal_code or '').strip()} {(org.city or '').strip()}".strip()
    if plz_ort:
        addr_parts.append(plz_ort)
    if addr_parts:
        c.drawString(text_x, top - 0.75 * cm, ", ".join(addr_parts))

    # Trennlinie
    y = top - 1.6 * cm
    c.setStrokeColor(_NAVY)
    c.setLineWidth(1.5)
    c.line(MARGIN_LEFT, y, PAGE_W - MARGIN_RIGHT, y)

    # ── Titel ────────────────────────────────────────────────────────────
    y -= 1.8 * cm
    c.setFont("Helvetica-Bold", 22)
    c.setFillColor(_NAVY)
    c.drawCentredString(PAGE_W / 2, y, "Teilnahmebescheinigung")
    y -= 0.8 * cm
    c.setFont("Helvetica", 12)
    c.setFillColor(design.TEXT_MUTED)
    c.drawCentredString(PAGE_W / 2, y, "Fortbildungsnachweis")

    # ── Fließtext ────────────────────────────────────────────────────────
    y -= 1.8 * cm
    c.setFont("Helvetica", 12)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT, y, "Hiermit wird bescheinigt, dass")

    y -= 1.1 * cm
    c.setFont("Helvetica-Bold", 16)
    c.setFillColor(_NAVY)
    c.drawCentredString(PAGE_W / 2, y, staff.full_name or "—")

    y -= 1.1 * cm
    c.setFont("Helvetica", 12)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT, y, "an der folgenden Fortbildung teilgenommen hat:")

    # ── Detail-Block ─────────────────────────────────────────────────────
    y -= 1.3 * cm
    label_x = MARGIN_LEFT
    val_x = MARGIN_LEFT + 4.5 * cm

    def _row(label: str, value: str):
        nonlocal y
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(colors.HexColor("#444444"))
        c.drawString(label_x, y, label)
        c.setFont("Helvetica", 11)
        c.setFillColor(colors.black)
        c.drawString(val_x, y, value)
        y -= 0.8 * cm

    _row("Thema:", (theme or "").strip() or "—")
    _row("Datum:", _fmt_date(training_date) or "—")
    if hours is not None:
        # ganzzahlig ohne Nachkommastelle anzeigen
        h_val = int(hours) if float(hours).is_integer() else hours
        _row("Umfang:", f"{h_val} Unterrichtseinheiten / Stunden")
    if referent and referent.strip():
        _row("Referent:in:", referent.strip())
    _row("Ausstellende Stelle:", _issuer_name(org) or "—")

    # Inhalte (A6-Härtung): stichpunktartige Wiedergabe der vermittelten
    # Inhalte — macht die Bescheinigung prüffest statt Ein-Klick-Behauptung.
    if inhalte and inhalte.strip():
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(colors.HexColor("#444444"))
        c.drawString(label_x, y, "Inhalte:")
        c.setFont("Helvetica", 10)
        c.setFillColor(colors.black)
        inhalt_lines = _wrap(inhalte.strip(), 70)
        if len(inhalt_lines) > 8:
            inhalt_lines = inhalt_lines[:8]
            inhalt_lines[-1] = inhalt_lines[-1].rstrip(".") + " …"
        for line in inhalt_lines:
            c.drawString(val_x, y, line)
            y -= 0.55 * cm
        y -= 0.25 * cm

    # ── Konservativer Hinweis ────────────────────────────────────────────
    y -= 0.4 * cm
    c.setFont("Helvetica-Oblique", 8)
    c.setFillColor(colors.HexColor("#777777"))
    hint = (
        "Diese Bescheinigung wird vom oben genannten Pflege-/Betreuungsdienst "
        "ausgestellt und dokumentiert die Teilnahme an einer dienstinternen bzw. "
        "vom Dienst veranlassten Fortbildung. Sie stellt keine extern "
        "akkreditierte Zertifizierung dar."
    )
    for line in _wrap(hint, 105):
        c.drawString(MARGIN_LEFT, y, line)
        y -= 0.42 * cm

    # ── Ort/Datum + Unterschriftslinie ───────────────────────────────────
    sign_y = 4.5 * cm
    place_city = (getattr(org, "city", None) or "").strip()
    ort_datum = f"{place_city + ', ' if place_city else ''}{_fmt_date(date.today())}"
    c.setFont("Helvetica", 11)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT, sign_y + 0.3 * cm, ort_datum)

    # Unterschriftslinie rechts
    line_w = 6.0 * cm
    line_x0 = PAGE_W - MARGIN_RIGHT - line_w
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.75)
    c.line(line_x0, sign_y, PAGE_W - MARGIN_RIGHT, sign_y)
    c.setFont("Helvetica", 9)
    c.setFillColor(design.TEXT_MUTED)
    c.drawString(line_x0, sign_y - 0.45 * cm, "Unterschrift / Stempel der Einrichtung")

    # ── Footer ───────────────────────────────────────────────────────────
    c.setFont("Helvetica", 7)
    c.setFillColor(colors.grey)
    c.drawString(MARGIN_LEFT, 1.5 * cm, "Erstellt mit QM-Cockpit — vertraulich")
    c.drawRightString(
        PAGE_W - MARGIN_RIGHT, 1.5 * cm,
        f"Ausgestellt am: {date.today().strftime('%d.%m.%Y')}",
    )

    c.save()
    return buf.getvalue()


def _wrap(text: str, max_chars: int) -> list[str]:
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


def _safe_title_part(text: str, max_len: int = 80) -> str:
    text = (text or "").strip()
    return text[:max_len] if len(text) > max_len else text


def create_and_store_certificate(
    db: Session,
    *,
    org: Organization,
    staff: StaffMember,
    theme: str,
    training_date: date | None,
    hours: float | int | None,
    user_id: int | None,
    referent: str | None = None,
    inhalte: str | None = None,
):
    """Erzeugt das Zertifikat-PDF, legt es als Document ab (org-scoped,
    freigegeben → zählt sofort in der Prüfungsmappe) und gibt das Document zurück.
    """
    pdf_bytes = build_certificate_pdf(
        org, staff, theme=theme, training_date=training_date, hours=hours,
        referent=referent, inhalte=inhalte,
    )

    title = (
        f"Fortbildungsnachweis – {_safe_title_part(theme, 80)} – {staff.full_name}"
    )
    filename = f"fortbildungsnachweis_{staff.id}.pdf"

    storage_key, sha256, size = document_storage.save(org.id, filename, pdf_bytes)

    now = datetime.utcnow()
    doc = document_repository.create(
        db,
        org_id=org.id,
        qb_key=QB_KEY,
        doc_type=DOC_TYPE,
        title=title,
        original_filename=filename,
        storage_key=storage_key,
        content_type="application/pdf",
        size_bytes=size,
        sha256=sha256,
        valid_from=training_date,
        valid_until=None,
        uploaded_by_user_id=user_id,
        slot_key=SLOT_KEY,
        # freigegeben → der Slot zählt als erfüllt (released_at + status).
        released_at=now,
        status="freigegeben",
    )

    audit_service.log(
        db,
        user_id=user_id,
        org_id=org.id,
        action="staff.certificate.create",
        entity_type="document",
        entity_id=doc.id,
        payload={
            "staff_id": staff.id,
            "theme": _safe_title_part(theme, 120),
            "referent": _safe_title_part(referent or "", 120),
            "durchfuehrung_bestaetigt": True,
        },
    )
    return doc
