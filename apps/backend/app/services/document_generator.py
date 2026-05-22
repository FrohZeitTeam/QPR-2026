"""Dokument-Generierung (Phase 1: TEMPLATE-Klasse).

Rendert Jinja2-HTML-Vorlagen (einheitliches Design, siehe app/templates/dokumente/)
mit Org-Stammdaten zu PDF (WeasyPrint) und legt das Ergebnis als ENTWURF in der
Prüfungsmappe (documents) ab — optional als Nachweis an einer Readiness-Antwort.

WeasyPrint braucht System-Libs (pango/gob-ject). Der Import erfolgt daher LAZY
in render_pdf(), damit Import-Fehler nur beim tatsächlichen Generieren auftreten
(lokal macOS: DYLD_FALLBACK_LIBRARY_PATH=$(brew --prefix)/lib; Linux/Docker: libpango via apt).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from fastapi import HTTPException, status
from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy.orm import Session

from app.models.document import Document
from app.repositories import document_repository, readiness_repository
from app.repositories.organization_repository import get_organization_by_id
from app.services import audit_service, document_storage

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates" / "dokumente"

_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=select_autoescape(["html", "j2", "html.j2"]),
)


@dataclass(frozen=True)
class TemplateDef:
    id: str
    title: str
    doc_type: str          # mappt auf Document.doc_type
    qb_key: str | None     # Standard-Qualitätsbereich
    template: str          # Dateiname unter templates/dokumente/
    classification: str    # "TEMPLATE" | "HYBRID"
    description: str
    type_label: str = ""   # Dokumentenlenkung "Dokument-Typ"
    extra_fields: list[dict] = field(default_factory=list)  # optionale Eingaben (key,label)


# Registry der generierbaren Vorlagen. Weitere TEMPLATE/HYBRID-Dokumente werden
# hier ergänzt (je ein .j2 unter templates/dokumente/).
REGISTRY: list[TemplateDef] = [
    TemplateDef(
        id="hygieneplan",
        title="Hygieneplan",
        doc_type="hygieneplan",
        qb_key="QB5",
        template="hygieneplan.html.j2",
        classification="TEMPLATE",
        description="Hygiene- und Infektionsschutzplan nach § 36 IfSG mit Händehygiene, PSA und Verantwortlichkeiten.",
        type_label="Verfahrensanweisung / Hygieneplan",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
    ),
    TemplateDef(
        id="fortbildungsplan",
        title="Fortbildungsplan",
        doc_type="fortbildungsnachweis",
        qb_key="QB5",
        template="fortbildungsplan.html.j2",
        classification="TEMPLATE",
        description="Prospektive Jahres-Fortbildungsplanung mit verbindlichen Pflichtthemen.",
        type_label="Plan / Fortbildungsplanung",
        extra_fields=[
            {"key": "leitung_name", "label": "Name der Leitung"},
            {"key": "jahr", "label": "Planungsjahr (z. B. 2026)"},
        ],
    ),
    TemplateDef(
        id="beschwerdeformular",
        title="Beschwerdeformular",
        doc_type="beschwerdemanagement",
        qb_key="QB5",
        template="beschwerdeformular.html.j2",
        classification="TEMPLATE",
        description="Strukturiertes Formular zur Erfassung und Bearbeitung von Beschwerden.",
        type_label="Formular / Beschwerdemanagement",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
    ),
    TemplateDef(
        id="desinfektionsplan", title="Desinfektions- und Reinigungsplan",
        doc_type="hygieneplan", qb_key="QB5", template="desinfektionsplan.html.j2",
        classification="TEMPLATE",
        description="Reinigungs- und Desinfektionsplan (Was/Wann/Womit/Wer) für Flächen, Hilfsmittel und Hände.",
        type_label="Plan / Hygiene",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
    ),
    TemplateDef(
        id="qualifikationsmatrix", title="Qualifikationsmatrix",
        doc_type="sonstiges", qb_key="QB5", template="qualifikationsmatrix.html.j2",
        classification="TEMPLATE",
        description="Übersicht der Qualifikationen und Pflichtnachweise je Mitarbeiterrolle.",
        type_label="Matrix / Personal",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
    ),
    TemplateDef(
        id="stellenbeschreibung", title="Stellenbeschreibung",
        doc_type="sonstiges", qb_key="QB5", template="stellenbeschreibung.html.j2",
        classification="TEMPLATE",
        description="Generische Stellenbeschreibung mit Aufgaben, Kompetenzen und Verantwortung.",
        type_label="Stellenbeschreibung / Personal",
        extra_fields=[
            {"key": "rolle", "label": "Stelle/Rolle (z. B. Pflegefachkraft)"},
            {"key": "leitung_name", "label": "Name der Leitung"},
        ],
    ),
    TemplateDef(
        id="organigramm", title="Organigramm",
        doc_type="sonstiges", qb_key="QB5", template="organigramm.html.j2",
        classification="TEMPLATE",
        description="Aufbauorganisation des Dienstes (Leitung, Fach-/Betreuungskräfte, Verwaltung).",
        type_label="Organigramm / Aufbauorganisation",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
    ),
    TemplateDef(
        id="notfallplan", title="Notfall- und Eskalationsplan",
        doc_type="sonstiges", qb_key="QB5", template="notfallplan.html.j2",
        classification="TEMPLATE",
        description="Handlungsanweisung und Erreichbarkeiten bei Notfällen und Krisensituationen.",
        type_label="Plan / Notfallmanagement",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
    ),
    TemplateDef(
        id="aufnahmebogen", title="Aufnahme- und Stammdatenbogen",
        doc_type="sonstiges", qb_key="QB1", template="aufnahmebogen.html.j2",
        classification="TEMPLATE",
        description="Formular zur strukturierten Erfassung der versorgten Person bei Aufnahme.",
        type_label="Formular / Aufnahme",
    ),
    TemplateDef(
        id="stammblatt", title="Stammblatt / Notfalldatenblatt",
        doc_type="sonstiges", qb_key="QB1", template="stammblatt.html.j2",
        classification="TEMPLATE",
        description="Kompaktes Stamm-/Notfalldatenblatt mit den wichtigsten Versorgungsangaben.",
        type_label="Formular / Stammdaten",
    ),
    TemplateDef(
        id="einwilligungsdokument", title="Einwilligungs- und Datenschutzdokument",
        doc_type="sonstiges", qb_key="QB1", template="einwilligungsdokument.html.j2",
        classification="TEMPLATE",
        description="Einwilligung in Datenverarbeitung und Schweigepflichtentbindung (ENTWURF — juristisch zu prüfen).",
        type_label="Formular / Datenschutz",
    ),
    TemplateDef(
        id="leistungsvertrag", title="Leistungsvertrag",
        doc_type="pflegevertrag", qb_key="QB2", template="leistungsvertrag.html.j2",
        classification="TEMPLATE",
        description="Pflege-/Betreuungsvertrag nach § 120 SGB XI (ENTWURF — juristisch zu prüfen).",
        type_label="Vertrag / Leistungen",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
    ),
    TemplateDef(
        id="behandlungspflege_leistungsnachweis", title="Behandlungspflege-Leistungsnachweis",
        doc_type="sonstiges", qb_key="QB3", template="behandlungspflege_leistungsnachweis.html.j2",
        classification="TEMPLATE",
        description="Raster zum Abzeichnen erbrachter Behandlungspflege (HKP) — v. a. Teil 1a.",
        type_label="Nachweis / Behandlungspflege",
    ),
    TemplateDef(
        id="arzt_kommunikationsblatt", title="Arzt-Kommunikations- und Verordnungsblatt",
        doc_type="sonstiges", qb_key="QB3", template="arzt_kommunikationsblatt.html.j2",
        classification="TEMPLATE",
        description="Formular zur Dokumentation der Kommunikation mit behandelnden Ärzt:innen.",
        type_label="Formular / Arztkommunikation",
    ),
    TemplateDef(
        id="angehoerigen_kommunikationsprotokoll", title="Angehörigen-Kommunikationsprotokoll",
        doc_type="sonstiges", qb_key="QB4", template="angehoerigen_kommunikationsprotokoll.html.j2",
        classification="TEMPLATE",
        description="Protokoll für Gespräche, Beratung und Absprachen mit Angehörigen/Bezugspersonen.",
        type_label="Protokoll / Angehörige",
    ),
]

_REGISTRY_BY_ID = {t.id: t for t in REGISTRY}


def get_template(template_id: str) -> TemplateDef | None:
    return _REGISTRY_BY_ID.get(template_id)


def list_templates() -> list[TemplateDef]:
    return list(REGISTRY)


def _build_context(org, tdef: TemplateDef, extra: dict | None) -> dict:
    extra = extra or {}
    leitung_label = "Pflegedienstleitung" if org.pruefteil == "1a" else "Betreuungsleitung"

    addr_parts = [p for p in [org.street, f"{(org.postal_code or '').strip()} {(org.city or '').strip()}".strip()] if p]
    address_line = ", ".join(addr_parts)
    contact_line = org.contact_email or ""

    org_ctx = {
        "name": org.name,
        "ik": org.ik_number,
        "address_line": address_line,
        "contact_line": contact_line,
        "leitung_label": leitung_label,
        "leitung_name": extra.get("leitung_name"),
        "pruefteil": org.pruefteil,
    }
    doc_ctx = {
        "title": tdef.title,
        "id": tdef.id.upper().replace("_", "-"),
        "type_label": tdef.type_label or tdef.title,
        "version": "v1.0",
        "erstellt_am": date.today().strftime("%d.%m.%Y"),
        "geltungsbereich": f"Gesamter {org.name}, alle Mitarbeitenden",
        "jahr": extra.get("jahr"),
    }
    return {"org": org_ctx, "doc": doc_ctx, "pruefteil": org.pruefteil, **extra}


def render_pdf(tdef: TemplateDef, context: dict) -> bytes:
    """Rendert die Vorlage zu PDF-Bytes. WeasyPrint wird lazy importiert."""
    html = _env.get_template(tdef.template).render(**context)
    try:
        from weasyprint import HTML  # lazy
    except OSError as exc:  # fehlende System-Libs
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="PDF-Engine nicht verfügbar (WeasyPrint-Systembibliotheken fehlen).",
        ) from exc
    return HTML(string=html, base_url=str(_TEMPLATES_DIR)).write_pdf()


def generate_and_store(
    db: Session,
    *,
    org_id: int,
    template_id: str,
    actor_user_id: int,
    extra: dict | None = None,
    assessment_id: int | None = None,
    answer_id: int | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> Document:
    tdef = get_template(template_id)
    if tdef is None:
        raise HTTPException(status_code=404, detail="Vorlage nicht gefunden")

    org = get_organization_by_id(db, org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")

    context = _build_context(org, tdef, extra)
    pdf_bytes = render_pdf(tdef, context)

    filename = f"{tdef.title.replace(' ', '_')}_Entwurf.pdf"
    storage_key, sha256, size = document_storage.save(org_id, filename, pdf_bytes)

    doc = document_repository.create(
        db,
        org_id=org_id,
        qb_key=tdef.qb_key,
        doc_type=tdef.doc_type,
        title=f"[ENTWURF] {tdef.title}",
        original_filename=filename,
        storage_key=storage_key,
        content_type="application/pdf",
        size_bytes=size,
        sha256=sha256,
        valid_from=None,
        valid_until=None,
        uploaded_by_user_id=actor_user_id,
    )

    # Optional als Nachweis an eine Readiness-Antwort hängen (gleiche Org, gleiches
    # Assessment, nicht abgeschlossen).
    if answer_id is not None and assessment_id is not None:
        answer = readiness_repository.get_answer(db, org_id, answer_id)
        assessment = readiness_repository.get_assessment(db, org_id, assessment_id)
        if (
            answer is not None
            and assessment is not None
            and answer.assessment_id == assessment_id
            and assessment.status not in ("completed", "archived")
        ):
            readiness_repository.add_evidence(db, answer_id, doc.id)

    audit_service.log(
        db,
        user_id=actor_user_id,
        org_id=org_id,
        action="document.generate",
        entity_type="document",
        entity_id=doc.id,
        ip_address=ip_address,
        user_agent=user_agent,
        payload={"template_id": template_id, "doc_id": doc.id},
    )
    return doc
