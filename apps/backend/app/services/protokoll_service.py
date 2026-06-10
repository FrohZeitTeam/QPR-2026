"""Protokoll-Generator: Teambesprechungen und interne Schulungen.

Zwei Flows, beide erzeugen ein gelenktes PDF-Dokument (ReportLab,
Marken-Tokens) und legen es im passenden QB5-Mappen-Slot ab:

- **Teambesprechung** → ``qb5.audit_protokolle`` (Qualitätszirkel-/
  Besprechungsnachweise): Teilnehmer aus dem Personalstamm, Themen,
  Beschlüsse/Maßnahmen.
- **Interne Schulung/Unterweisung** → ``qb5.fortbildungsnachweise``
  (Teilnehmerliste mit Unterschriftsspalte). Optional je Teilnehmer:in
  eine Teilnahmebescheinigung (über den gehärteten A6-Pfad mit Referent/
  Inhalten) plus Eintrag in ``training_history`` und — wenn gewünscht —
  ein Weiterbildungs-Tracker-Eintrag mit Ablaufdatum.

A6-Linie gilt auch hier: die Durchführung wird aktiv bestätigt (API-Layer),
extern auszustellende Qualifikationen (Ersthelfer/Brandschutzhelfer) sind
gesperrt, und der Tracker akzeptiert für Extern-Typen keine internen
Schulungen.
"""
from __future__ import annotations

import io
from datetime import date, datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.repositories import document_repository
from app.services import audit_service, document_storage
from app.services import pdf_design_tokens as design
from app.services.fortbildung_cert_service import (
    _issuer_name,
    _logo_image,
    _safe_title_part,
    _wrap,
)

QB_KEY = "QB5"
DOC_TYPE = "protokoll"
SLOT_TEAM = "qb5.audit_protokolle"
SLOT_SCHULUNG = "qb5.fortbildungsnachweise"

PAGE_W, PAGE_H = A4
MARGIN_LEFT = 2.5 * cm
MARGIN_RIGHT = 2.5 * cm
_BOTTOM = 2.6 * cm


class _Seite:
    """Minimaler Seiten-Cursor mit automatischem Umbruch."""

    def __init__(self, c: canvas.Canvas, start_y: float):
        self.c = c
        self.y = start_y

    def need(self, hoehe: float) -> None:
        if self.y - hoehe < _BOTTOM:
            self.c.showPage()
            self.y = PAGE_H - 2.5 * cm

    def line(self, text: str, *, font: str = design.FONT, size: float = 10.5,
             color=colors.black, x: float = MARGIN_LEFT, dy: float = 0.55 * cm) -> None:
        self.need(dy)
        self.c.setFont(font, size)
        self.c.setFillColor(color)
        self.c.drawString(x, self.y, text)
        self.y -= dy


def _kopf(c: canvas.Canvas, org: Organization, titel: str, untertitel: str) -> float:
    """Gemeinsamer Dokumentkopf (Logo, Org, Trennlinie, Titel). Gibt Start-y zurück."""
    top = PAGE_H - 2.3 * cm
    logo = _logo_image(org)
    text_x = MARGIN_LEFT
    if logo is not None:
        try:
            iw, ih = logo.getSize()
            scale = min((5.0 * cm) / iw, (2.0 * cm) / ih)
            c.drawImage(
                logo, MARGIN_LEFT, top - ih * scale + 0.3 * cm,
                width=iw * scale, height=ih * scale,
                preserveAspectRatio=True, mask="auto",
            )
            text_x = MARGIN_LEFT + iw * scale + 0.6 * cm
        except Exception:
            text_x = MARGIN_LEFT

    c.setFont(design.FONT_BOLD, 13)
    c.setFillColor(design.PRIMARY)
    c.drawString(text_x, top - 0.2 * cm, (org.name or "Pflegedienst").strip())

    y = top - 1.3 * cm
    c.setStrokeColor(design.PRIMARY)
    c.setLineWidth(1.5)
    c.line(MARGIN_LEFT, y, PAGE_W - MARGIN_RIGHT, y)

    y -= 1.2 * cm
    c.setFont(design.FONT_BOLD, 18)
    c.setFillColor(design.PRIMARY)
    c.drawString(MARGIN_LEFT, y, titel)
    y -= 0.65 * cm
    c.setFont(design.FONT, 11)
    c.setFillColor(design.TEXT_MUTED)
    c.drawString(MARGIN_LEFT, y, untertitel)
    return y - 1.0 * cm


def _teilnehmer_tabelle(
    s: _Seite, teilnehmer: list[StaffMember], *, mit_unterschrift: bool
) -> None:
    s.line("Teilnehmer:innen:", font=design.FONT_BOLD, size=11,
           color=colors.HexColor("#444444"), dy=0.65 * cm)
    sig_x = PAGE_W - MARGIN_RIGHT - 5.0 * cm
    for sm in teilnehmer:
        s.need(0.75 * cm)
        s.c.setFont(design.FONT, 10.5)
        s.c.setFillColor(colors.black)
        funktion = ", ".join(sm.functions or []) or (sm.primary_qualification or "")
        name_zeile = sm.full_name + (f"  ({funktion})" if funktion else "")
        s.c.drawString(MARGIN_LEFT + 0.3 * cm, s.y, _wrap(name_zeile, 58)[0])
        if mit_unterschrift:
            s.c.setStrokeColor(colors.HexColor("#999999"))
            s.c.setLineWidth(0.5)
            s.c.line(sig_x, s.y - 0.05 * cm, PAGE_W - MARGIN_RIGHT, s.y - 0.05 * cm)
            s.c.setFont(design.FONT, 6.5)
            s.c.setFillColor(design.TEXT_MUTED)
            s.c.drawString(sig_x, s.y - 0.32 * cm, "Unterschrift")
        s.y -= 0.75 * cm
    s.y -= 0.2 * cm


def _textblock(s: _Seite, label: str, text: str) -> None:
    if not (text or "").strip():
        return
    s.line(label, font=design.FONT_BOLD, size=11,
           color=colors.HexColor("#444444"), dy=0.6 * cm)
    for absatz in text.strip().splitlines():
        absatz = absatz.strip()
        if not absatz:
            s.y -= 0.25 * cm
            continue
        for line in _wrap(absatz, 95):
            s.line(line, size=10.5, dy=0.5 * cm)
    s.y -= 0.3 * cm


def _abschluss(s: _Seite, org: Organization, *, datum: date, rolle_label: str) -> None:
    s.need(2.6 * cm)
    sign_y = max(s.y - 1.0 * cm, _BOTTOM + 0.8 * cm)
    place_city = (getattr(org, "city", None) or "").strip()
    ort_datum = f"{place_city + ', ' if place_city else ''}{datum.strftime('%d.%m.%Y')}"
    s.c.setFont(design.FONT, 11)
    s.c.setFillColor(colors.black)
    s.c.drawString(MARGIN_LEFT, sign_y + 0.8 * cm, ort_datum)
    line_w = 6.0 * cm
    line_x0 = PAGE_W - MARGIN_RIGHT - line_w
    s.c.setStrokeColor(colors.black)
    s.c.setLineWidth(0.75)
    s.c.line(line_x0, sign_y, PAGE_W - MARGIN_RIGHT, sign_y)
    s.c.setFont(design.FONT, 9)
    s.c.setFillColor(design.TEXT_MUTED)
    s.c.drawString(line_x0, sign_y - 0.45 * cm, rolle_label)

    s.c.setFont(design.FONT, 7)
    s.c.setFillColor(colors.grey)
    s.c.drawString(MARGIN_LEFT, 1.5 * cm, f"Ausstellende Stelle: {_issuer_name(org) or '—'}")
    s.c.drawRightString(
        PAGE_W - MARGIN_RIGHT, 1.5 * cm,
        f"Erstellt am: {date.today().strftime('%d.%m.%Y')}",
    )


def build_team_protokoll_pdf(
    org: Organization,
    *,
    titel: str,
    datum: date,
    leitung: str,
    teilnehmer: list[StaffMember],
    themen: str,
    beschluesse: str | None = None,
) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = _kopf(c, org, "Besprechungsprotokoll", titel)
    s = _Seite(c, y)

    s.line(f"Datum: {datum.strftime('%d.%m.%Y')}    ·    Leitung: {leitung or '—'}",
           size=10.5, color=colors.black, dy=0.75 * cm)
    _teilnehmer_tabelle(s, teilnehmer, mit_unterschrift=False)
    _textblock(s, "Themen / Verlauf:", themen)
    _textblock(s, "Beschlüsse / Maßnahmen:", beschluesse or "")
    _abschluss(s, org, datum=datum, rolle_label="Protokollführung / Leitung")
    c.save()
    return buf.getvalue()


def build_schulungs_protokoll_pdf(
    org: Organization,
    *,
    thema: str,
    datum: date,
    referent: str,
    inhalte: str,
    ue: float | None,
    teilnehmer: list[StaffMember],
) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = _kopf(c, org, "Schulungs-/Unterweisungsprotokoll", thema)
    s = _Seite(c, y)

    meta = f"Datum: {datum.strftime('%d.%m.%Y')}    ·    Referent:in: {referent}"
    if ue is not None:
        ue_val = int(ue) if float(ue).is_integer() else ue
        meta += f"    ·    Umfang: {ue_val} UE"
    s.line(meta, size=10.5, color=colors.black, dy=0.75 * cm)
    _textblock(s, "Vermittelte Inhalte:", inhalte)
    _teilnehmer_tabelle(s, teilnehmer, mit_unterschrift=True)

    s.need(1.2 * cm)
    s.c.setFont(design.FONT_OBLIQUE, 8)
    s.c.setFillColor(colors.HexColor("#777777"))
    for line in _wrap(
        "Mit ihrer Unterschrift bestätigen die Teilnehmenden die Teilnahme und "
        "die Kenntnisnahme der vermittelten Inhalte. Dieses Protokoll dokumentiert "
        "eine dienstinterne Schulung/Unterweisung.", 105,
    ):
        s.line(line, font=design.FONT_OBLIQUE, size=8,
               color=colors.HexColor("#777777"), dy=0.42 * cm)

    _abschluss(s, org, datum=datum, rolle_label="Referent:in / Leitung")
    c.save()
    return buf.getvalue()


def _store(
    db: Session,
    *,
    org: Organization,
    pdf_bytes: bytes,
    title: str,
    filename: str,
    slot_key: str,
    user_id: int | None,
    valid_from: date,
):
    storage_key, sha256, size = document_storage.save(org.id, filename, pdf_bytes)
    now = datetime.utcnow()
    return document_repository.create(
        db,
        org_id=org.id,
        qb_key=QB_KEY,
        doc_type=DOC_TYPE,
        title=_safe_title_part(title, 240),
        original_filename=filename,
        storage_key=storage_key,
        content_type="application/pdf",
        size_bytes=size,
        sha256=sha256,
        valid_from=valid_from,
        valid_until=None,
        uploaded_by_user_id=user_id,
        slot_key=slot_key,
        released_at=now,
        status="freigegeben",
    )


def create_and_store_team_protokoll(
    db: Session,
    *,
    org: Organization,
    titel: str,
    datum: date,
    leitung: str,
    teilnehmer: list[StaffMember],
    themen: str,
    beschluesse: str | None,
    user_id: int | None,
):
    pdf = build_team_protokoll_pdf(
        org, titel=titel, datum=datum, leitung=leitung,
        teilnehmer=teilnehmer, themen=themen, beschluesse=beschluesse,
    )
    doc = _store(
        db, org=org, pdf_bytes=pdf,
        title=f"Protokoll – {titel} – {datum.strftime('%d.%m.%Y')}",
        filename=f"protokoll_team_{datum.isoformat()}.pdf",
        slot_key=SLOT_TEAM, user_id=user_id, valid_from=datum,
    )
    audit_service.log(
        db, user_id=user_id, org_id=org.id,
        action="protokoll.team.create",
        entity_type="document", entity_id=doc.id,
        payload={
            "titel": _safe_title_part(titel, 120),
            "datum": datum.isoformat(),
            "teilnehmer_ids": [sm.id for sm in teilnehmer],
        },
    )
    return doc


def create_and_store_schulung(
    db: Session,
    *,
    org: Organization,
    thema: str,
    datum: date,
    referent: str,
    inhalte: str,
    ue: float | None,
    teilnehmer: list[StaffMember],
    zertifikate_erstellen: bool,
    tracker_typ: str | None,
    gueltig_bis: date | None,
    user_id: int | None,
) -> dict:
    """Schulungs-Flow: Sammelprotokoll + optionale Zertifikate + Tracker-Upserts.

    Returns: ``{"protokoll": Document, "zertifikate": [Document], "tracker_ids": [int]}``.
    """
    from app.models.mitarbeiter_weiterbildung import MitarbeiterWeiterbildung
    from app.services import fortbildung_cert_service

    pdf = build_schulungs_protokoll_pdf(
        org, thema=thema, datum=datum, referent=referent,
        inhalte=inhalte, ue=ue, teilnehmer=teilnehmer,
    )
    protokoll = _store(
        db, org=org, pdf_bytes=pdf,
        title=f"Schulungsprotokoll – {thema} – {datum.strftime('%d.%m.%Y')}",
        filename=f"protokoll_schulung_{datum.isoformat()}.pdf",
        slot_key=SLOT_SCHULUNG, user_id=user_id, valid_from=datum,
    )

    zertifikate = []
    tracker_ids: list[int] = []
    for sm in teilnehmer:
        # Fortbildungs-Historie der Person fortschreiben (speist künftige Certs).
        eintrag = {"theme": thema, "date": datum.isoformat()}
        if ue is not None:
            eintrag["hours"] = ue
        sm.training_history = [*(sm.training_history or []), eintrag]
        db.add(sm)

        if zertifikate_erstellen:
            zertifikate.append(
                fortbildung_cert_service.create_and_store_certificate(
                    db, org=org, staff=sm, theme=thema,
                    training_date=datum, hours=ue, user_id=user_id,
                    referent=referent, inhalte=inhalte,
                )
            )

        if tracker_typ:
            wb = MitarbeiterWeiterbildung(
                org_id=org.id,
                mitarbeiter_id=sm.id,
                weiterbildungs_typ=tracker_typ,
                absolviert_am=datum,
                gueltig_bis=gueltig_bis,
                notiz=f"Interne Schulung: {_safe_title_part(thema, 200)} (Referent:in {referent})",
            )
            db.add(wb)
            db.flush()
            tracker_ids.append(wb.id)

    db.commit()

    audit_service.log(
        db, user_id=user_id, org_id=org.id,
        action="protokoll.schulung.create",
        entity_type="document", entity_id=protokoll.id,
        payload={
            "thema": _safe_title_part(thema, 120),
            "referent": _safe_title_part(referent, 120),
            "datum": datum.isoformat(),
            "teilnehmer_ids": [sm.id for sm in teilnehmer],
            "zertifikate": [d.id for d in zertifikate],
            "tracker_ids": tracker_ids,
            "durchfuehrung_bestaetigt": True,
        },
    )
    return {"protokoll": protokoll, "zertifikate": zertifikate, "tracker_ids": tracker_ids}
