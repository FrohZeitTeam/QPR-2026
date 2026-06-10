"""Bestellungsurkunden-Generator v1 (B5, Plan §3.1).

Erzeugt Bestellungs-/Benennungsurkunden für die 8 intern bestellbaren
Beauftragten-Rollen des QB5-Kanons und legt sie als gelenktes Dokument im
Mappen-Slot ``qb5.bestellungen_beauftragte`` ab.

Harte Leitplanken aus dem Produktplan (Kritik → Konsequenz, §3.1):
- **Kuratierte Allowlist konkreter Pflicht-IDs** statt Attribut-Filter über den
  Atlas (art=bestellung enthält Duplikate, Extern- und Nicht-Urkunden-Pflichten).
  Alle 8 IDs sind dedup-/rename-stabil (Abgleich scope/dedup-aktionsplan).
- **Kuratierte Rechtsgrundlagen- und Aufgabentexte** — niemals Atlas-
  ``beschreibung``/``quelle``-Strings als Drucktext (Reifegrad-Risiko).
  Die Texte unten sind Teil des anwaltlich geprüften Pakets 06/2026.
- **Quali-Check als Warnung mit Bestätigungspflicht**, keine harte Sperre
  (keine Bevormundung): der API-Layer verlangt ``quali_bestaetigt=True``.
- **Rollen-Sync**: „Funktion bestellen" pflegt die Funktions-Wahrheit mit —
  ``staff_members.functions`` (wo eine Funktion existiert) und der
  ``atlas.org_bestehende_rollen.*``-Fact (wo das Vocabulary ihn kennt).
  Keine vierte unsynchronisierte Rollen-Wahrheit.
- **K3**: ``valid_until`` bleibt None — Bestellungen verfallen nicht per
  Frequenz-Approximation; ein Widerruf ist ein eigener künftiger Akt.
"""
from __future__ import annotations

import io
from dataclasses import dataclass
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
from app.services.facts_service import set_fact
from app.services.fortbildung_cert_service import (
    _issuer_name,
    _logo_image,
    _safe_title_part,
    _wrap,
)

QB_KEY = "QB5"
DOC_TYPE = "bestellungsurkunde"
SLOT_KEY = "qb5.bestellungen_beauftragte"

PAGE_W, PAGE_H = A4
MARGIN_LEFT = 2.5 * cm
MARGIN_RIGHT = 2.5 * cm


@dataclass(frozen=True)
class BestellungsRolle:
    """Kuratierte Definition einer intern bestellbaren Rolle."""

    key: str
    titel: str                       # Anzeige + Urkunden-Titelzeile
    rechtsgrundlage: str             # kuratiert, anwaltlich geprüft (06/2026)
    aufgaben: tuple[str, ...]        # 3-5 Kern-Aufgaben für die Urkunde
    pflicht_id: str                  # Atlas-Referenz (Allowlist, rename-stabil)
    staff_function: str | None       # STAFF_FUNCTIONS-Key oder None
    fact_key: str | None             # org_bestehende_rollen-Subkey oder None
    quali_hinweis: str               # Warntext für die Bestätigungs-Checkbox


BESTELLUNGS_ROLLEN: dict[str, BestellungsRolle] = {
    "pdl": BestellungsRolle(
        key="pdl",
        titel="Verantwortliche Pflegefachkraft (PDL)",
        rechtsgrundlage="§ 71 Abs. 1 und Abs. 3 SGB XI",
        aufgaben=(
            "Fachliche Gesamtverantwortung für die pflegerische Versorgung",
            "Steuerung des Pflegeprozesses und der Pflegedokumentation",
            "Dienst- und Einsatzplanung der Pflegekräfte",
            "Sicherstellung der Qualitätsanforderungen nach SGB XI",
        ),
        pflicht_id="sgb-xi-§71-pdl-qualifikation-bestellung",
        staff_function="leitung",
        fact_key="pdl",
        quali_hinweis=(
            "Pflegefachkraft mit mindestens 2 Jahren hauptberuflicher Tätigkeit "
            "innerhalb der letzten 8 Jahre sowie leitungsbezogener Weiterbildung "
            "(in der Regel 460 Stunden) oder einschlägigem Studium (§ 71 Abs. 3 SGB XI)."
        ),
    ),
    "stellv_pdl": BestellungsRolle(
        key="stellv_pdl",
        titel="Stellvertretende verantwortliche Pflegefachkraft",
        rechtsgrundlage="§ 71 Abs. 1 SGB XI i. V. m. Landesrahmenvertrag nach § 75 SGB XI",
        aufgaben=(
            "Vertretung der verantwortlichen Pflegefachkraft bei Abwesenheit",
            "Sicherstellung der ständigen Verantwortung einer Fachkraft",
            "Mitwirkung an Pflegeprozess-Steuerung und Qualitätssicherung",
        ),
        pflicht_id="pdl-stellvertretung-dauerhaft",
        staff_function="stellv_leitung",
        fact_key="stellv_pdl",
        quali_hinweis=(
            "Für die dauerhafte Stellvertretung gelten die PDL-Anforderungen "
            "(§ 71 Abs. 3 SGB XI) — landesrechtliche Abweichungen beachten."
        ),
    ),
    "qmb": BestellungsRolle(
        key="qmb",
        titel="Qualitätsmanagement-Beauftragte:r (QMB)",
        rechtsgrundlage="§§ 112, 113 SGB XI i. V. m. den Maßstäben und Grundsätzen (MuG ambulant)",
        aufgaben=(
            "Aufbau und Pflege des einrichtungsinternen QM-Systems",
            "Lenkung der QM-Dokumente und Verfahrensanweisungen",
            "Vorbereitung auf Qualitätsprüfungen nach §§ 114 ff. SGB XI",
            "Initiierung und Nachverfolgung von Verbesserungsmaßnahmen",
        ),
        pflicht_id="rolle-qmb-benennung",
        staff_function="qmb",
        fact_key="qmb",
        quali_hinweis=(
            "Qualifizierung im Qualitätsmanagement (QMB-Grundkurs) wird "
            "vorausgesetzt bzw. ist zeitnah nachzuholen und nachzuweisen."
        ),
    ),
    "hygienebeauftragte": BestellungsRolle(
        key="hygienebeauftragte",
        titel="Hygienebeauftragte Pflegefachkraft",
        rechtsgrundlage="§ 35 IfSG i. V. m. den KRINKO-Empfehlungen; § 113 SGB XI",
        aufgaben=(
            "Pflege und Fortschreibung des Hygieneplans",
            "Schulung und Anleitung der Mitarbeitenden in Hygienefragen",
            "Überwachung der Umsetzung (interne Hygiene-Begehungen)",
            "Ansprechperson für das Gesundheitsamt in Hygienefragen",
        ),
        pflicht_id="rolle-hygienebeauftragte-pflegefachkraft",
        staff_function="hygiene_beauftragter",
        fact_key="hygienebeauftragte",
        quali_hinweis=(
            "Pflegefachkraft mit hygienebezogener Fortbildung (marktüblich 40 UE; "
            "DGKH/AWMF empfehlen 60 UE) — Nachweis zur Personalakte nehmen."
        ),
    ),
    "dsb": BestellungsRolle(
        key="dsb",
        titel="Datenschutzbeauftragte:r",
        rechtsgrundlage="Art. 37–39 DSGVO i. V. m. § 38 BDSG",
        aufgaben=(
            "Überwachung der Einhaltung der DSGVO und des BDSG",
            "Beratung bei Datenschutz-Folgenabschätzungen",
            "Ansprechperson für Betroffene und die Aufsichtsbehörde",
            "Sensibilisierung und Schulung der Mitarbeitenden",
        ),
        pflicht_id="rolle-dsb-bestellung-art37-dsgvo",
        staff_function="datenschutzbeauftragter",
        fact_key="dsb",
        quali_hinweis=(
            "Erforderlich ist Fachkunde im Datenschutzrecht; Interessenkollision "
            "ausschließen (nicht Inhaber:in, IT- oder Personalleitung). Die "
            "Kontaktdaten sind der Aufsichtsbehörde zu melden (Art. 37 Abs. 7 DSGVO)."
        ),
    ),
    "mp_beauftragte": BestellungsRolle(
        key="mp_beauftragte",
        titel="Beauftragte:r für Medizinproduktesicherheit",
        rechtsgrundlage="§ 6 MPBetreibV",
        aufgaben=(
            "Zentrale Anlauf- und Meldestelle für Medizinprodukte-Risiken",
            "Koordination der Vorkommnis-Meldungen an das BfArM",
            "Koordination korrektiver Maßnahmen der Hersteller",
        ),
        pflicht_id="rolle-mp-beauftragte-mpbetreibv",
        staff_function=None,
        fact_key="mp_beauftragte",
        quali_hinweis=(
            "Medizinische, naturwissenschaftliche oder technische Ausbildung bzw. "
            "Sachkenntnis durch Berufserfahrung erforderlich; Pflicht ab mehr als "
            "20 Beschäftigten im Gesundheitsbereich (§ 6 Abs. 1 MPBetreibV)."
        ),
    ),
    "btm": BestellungsRolle(
        key="btm",
        titel="Verantwortliche Person für Betäubungsmittel",
        rechtsgrundlage="§§ 13, 14 BtMVV i. V. m. dem BtMG",
        aufgaben=(
            "Sicherstellung der ordnungsgemäßen BtM-Dokumentation",
            "Überwachung von Aufbewahrung und Bestandsführung beim Klienten",
            "Anleitung der Mitarbeitenden im Umgang mit Betäubungsmitteln",
        ),
        pflicht_id="rolle-arzneimittel-verantwortung-btmvv",
        staff_function=None,
        fact_key=None,
        quali_hinweis=(
            "Pflegefachkraft mit nachweisbarer Kenntnis der BtM-Dokumentations- "
            "und Aufbewahrungspflichten (BtMVV)."
        ),
    ),
    "gefahrstoffe": BestellungsRolle(
        key="gefahrstoffe",
        titel="Verantwortliche Person für Gefahrstoffe",
        rechtsgrundlage="§§ 6 ff. GefStoffV",
        aufgaben=(
            "Führung des Gefahrstoffverzeichnisses",
            "Erstellung und Pflege der Betriebsanweisungen (z. B. Desinfektionsmittel)",
            "Mitwirkung an der Gefährdungsbeurteilung Gefahrstoffe",
        ),
        pflicht_id="rolle-gefahrstoffbeauftragte-gefstoffv",
        staff_function=None,
        fact_key=None,
        quali_hinweis=(
            "Fachkundige Person erforderlich (Gefährdungsbeurteilung nach "
            "GefStoffV, Unterweisungs- und Dokumentationspflichten)."
        ),
    ),
}


def build_bestellungsurkunde_pdf(
    org: Organization,
    staff: StaffMember,
    rolle: BestellungsRolle,
    *,
    bestellt_am: date,
) -> bytes:
    """Erzeugt die Bestellungsurkunde als PDF-Bytes (ReportLab, Marken-Tokens)."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)

    org_name = (org.name or "").strip()

    # ── Kopf: Logo + Org-Name (wie Teilnahmebescheinigung) ───────────────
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
    c.drawString(text_x, top - 0.2 * cm, org_name or "Pflegedienst")
    c.setFont(design.FONT, 8)
    c.setFillColor(design.TEXT_MUTED)
    addr_parts = []
    if getattr(org, "street", None):
        addr_parts.append(org.street)
    plz_ort = f"{(org.postal_code or '').strip()} {(org.city or '').strip()}".strip()
    if plz_ort:
        addr_parts.append(plz_ort)
    if addr_parts:
        c.drawString(text_x, top - 0.75 * cm, ", ".join(addr_parts))

    y = top - 1.6 * cm
    c.setStrokeColor(design.PRIMARY)
    c.setLineWidth(1.5)
    c.line(MARGIN_LEFT, y, PAGE_W - MARGIN_RIGHT, y)

    # ── Titel ────────────────────────────────────────────────────────────
    y -= 1.8 * cm
    c.setFont(design.FONT_BOLD, 22)
    c.setFillColor(design.PRIMARY)
    c.drawCentredString(PAGE_W / 2, y, "Bestellungsurkunde")
    y -= 0.8 * cm
    c.setFont(design.FONT, 12)
    c.setFillColor(design.TEXT_MUTED)
    c.drawCentredString(PAGE_W / 2, y, rolle.titel)

    # ── Fließtext ────────────────────────────────────────────────────────
    y -= 1.7 * cm
    c.setFont(design.FONT, 12)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT, y, "Hiermit wird")

    y -= 1.0 * cm
    c.setFont(design.FONT_BOLD, 16)
    c.setFillColor(design.PRIMARY)
    c.drawCentredString(PAGE_W / 2, y, staff.full_name or "—")

    y -= 1.0 * cm
    c.setFont(design.FONT, 12)
    c.setFillColor(colors.black)
    for line in _wrap(
        f"mit Wirkung vom {bestellt_am.strftime('%d.%m.%Y')} zur/zum "
        f"{rolle.titel} bestellt.", 90,
    ):
        c.drawString(MARGIN_LEFT, y, line)
        y -= 0.6 * cm

    # ── Rechtsgrundlage + Aufgaben ───────────────────────────────────────
    y -= 0.5 * cm
    c.setFont(design.FONT_BOLD, 11)
    c.setFillColor(colors.HexColor("#444444"))
    c.drawString(MARGIN_LEFT, y, "Rechtsgrundlage:")
    c.setFont(design.FONT, 11)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT + 4.5 * cm, y, rolle.rechtsgrundlage)
    y -= 0.9 * cm

    c.setFont(design.FONT_BOLD, 11)
    c.setFillColor(colors.HexColor("#444444"))
    c.drawString(MARGIN_LEFT, y, "Übertragene Aufgaben:")
    y -= 0.65 * cm
    c.setFont(design.FONT, 10.5)
    c.setFillColor(colors.black)
    for aufgabe in rolle.aufgaben:
        for i, line in enumerate(_wrap(aufgabe, 88)):
            prefix = "–  " if i == 0 else "   "
            c.drawString(MARGIN_LEFT + 0.3 * cm, y, prefix + line)
            y -= 0.55 * cm
    y -= 0.3 * cm

    # ── Hinweis ──────────────────────────────────────────────────────────
    c.setFont(design.FONT_OBLIQUE, 8)
    c.setFillColor(colors.HexColor("#777777"))
    hint = (
        "Die Bestellung erfolgt durch die Leitung des Dienstes. Die bestellte "
        "Person ist im Rahmen der übertragenen Aufgaben weisungsbefugt bzw. "
        "ansprechverantwortlich; die Gesamtverantwortung der Leitung bleibt "
        "unberührt. Erforderliche Qualifikationsnachweise sind zur Personalakte "
        "zu nehmen."
    )
    for line in _wrap(hint, 105):
        c.drawString(MARGIN_LEFT, y, line)
        y -= 0.42 * cm

    # ── Ort/Datum + zwei Unterschriftslinien ─────────────────────────────
    sign_y = 4.2 * cm
    place_city = (getattr(org, "city", None) or "").strip()
    ort_datum = f"{place_city + ', ' if place_city else ''}{bestellt_am.strftime('%d.%m.%Y')}"
    c.setFont(design.FONT, 11)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT, sign_y + 0.8 * cm, ort_datum)

    line_w = 6.0 * cm
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.75)
    c.line(MARGIN_LEFT, sign_y, MARGIN_LEFT + line_w, sign_y)
    c.setFont(design.FONT, 9)
    c.setFillColor(design.TEXT_MUTED)
    c.drawString(MARGIN_LEFT, sign_y - 0.45 * cm, "Leitung / Inhaber:in (Bestellende)")

    line_x0 = PAGE_W - MARGIN_RIGHT - line_w
    c.setStrokeColor(colors.black)
    c.line(line_x0, sign_y, PAGE_W - MARGIN_RIGHT, sign_y)
    c.setFillColor(design.TEXT_MUTED)
    c.drawString(line_x0, sign_y - 0.45 * cm, "Bestellte Person (zur Kenntnis genommen)")

    # ── Footer ───────────────────────────────────────────────────────────
    c.setFont(design.FONT, 7)
    c.setFillColor(colors.grey)
    c.drawString(MARGIN_LEFT, 1.5 * cm, f"Ausstellende Stelle: {_issuer_name(org) or '—'}")
    c.drawRightString(
        PAGE_W - MARGIN_RIGHT, 1.5 * cm,
        f"Erstellt am: {date.today().strftime('%d.%m.%Y')}",
    )

    c.save()
    return buf.getvalue()


def create_and_store_bestellung(
    db: Session,
    *,
    org: Organization,
    staff: StaffMember,
    rolle_key: str,
    user_id: int | None,
):
    """Erzeugt die Urkunde, legt sie gelenkt im QB5-Slot ab und synct die Rolle.

    Rollen-Sync (Plan §3.1, „Funktion bestellen pflegt die Funktions-Wahrheit"):
    ``staff_members.functions`` und der ``atlas.org_bestehende_rollen.*``-Fact
    werden mitgeschrieben, soweit für die Rolle definiert.
    """
    rolle = BESTELLUNGS_ROLLEN[rolle_key]
    bestellt_am = date.today()

    pdf_bytes = build_bestellungsurkunde_pdf(org, staff, rolle, bestellt_am=bestellt_am)

    title = f"Bestellungsurkunde – {rolle.titel} – {staff.full_name}"
    filename = f"bestellungsurkunde_{rolle.key}_{staff.id}.pdf"
    storage_key, sha256, size = document_storage.save(org.id, filename, pdf_bytes)

    now = datetime.utcnow()
    doc = document_repository.create(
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
        valid_from=bestellt_am,
        # K3: Bestellungen verfallen nicht per Approximation — kein valid_until.
        valid_until=None,
        uploaded_by_user_id=user_id,
        slot_key=SLOT_KEY,
        released_at=now,
        status="freigegeben",
    )

    # Rollen-Sync 1: staff_members.functions (neue Liste zuweisen — JSON-Spalte).
    if rolle.staff_function and rolle.staff_function not in (staff.functions or []):
        staff.functions = [*(staff.functions or []), rolle.staff_function]
        db.add(staff)

    # Rollen-Sync 2: org_bestehende_rollen-Fact (Profil/Inferenz-Wahrheit).
    if rolle.fact_key:
        set_fact(
            db,
            org_id=org.id,
            fact_key=f"atlas.org_bestehende_rollen.{rolle.fact_key}",
            value=True,
            # org_facts erlaubt nur die kanonischen Quellen (ck_org_fact_source) —
            # die Bestellung ist ein Staff-Akt, der Herkunfts-Detail steht in reason.
            source="staff",
            confidence="explizit",
            reason=f"Bestellung {rolle.titel} (staff_id={staff.id})",
        )

    audit_service.log(
        db,
        user_id=user_id,
        org_id=org.id,
        action="staff.bestellung.create",
        entity_type="document",
        entity_id=doc.id,
        payload={
            "staff_id": staff.id,
            "rolle": rolle.key,
            "pflicht_id": rolle.pflicht_id,
            "quali_bestaetigt": True,
        },
    )
    return doc
