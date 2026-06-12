"""Dokument-Generierung (Phase 1+2: TEMPLATE / HYBRID / KI).

Phase 1: Rendert Jinja2-HTML-Vorlagen mit Org-Stammdaten zu PDF (WeasyPrint).
Phase 2: HYBRID- und KI-Vorlagen rufen zusätzlich Claude (ki_service) auf und
         befüllen Abschnitte mit KI-generiertem, HTML-escaped Fließtext.

WeasyPrint braucht System-Libs (pango/gobject). Der Import erfolgt LAZY in
render_pdf() — lokal macOS: DYLD_FALLBACK_LIBRARY_PATH=$(brew --prefix)/lib.

Neue Funktionen:
- build_html(tdef, context): extrahiertes HTML-Rendering (genutzt von PDF + DOCX).
- render_docx(tdef, context): DOCX-Bytes via python-docx + htmldocx.
- render_pdf(tdef, context, *, watermark): PDF; watermark=True → Demo-Wasserzeichen
  + pypdf-Kopierschutz (Extraktion gesperrt, Öffnen ohne Passwort möglich).
- org_is_demo(org): Demo-Predikat (pilot/trial/demo-Tarif).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from fastapi import HTTPException, status
from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy.orm import Session

from app.models.document import Document
from app.repositories import document_repository, readiness_repository
from app.repositories.organization_repository import (
    get_organization_with_staff,
)
from app.services import audit_service, document_storage, mappe_slots
from app.services.document_service import _check_quota

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates" / "dokumente"

_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=select_autoescape(["html", "j2", "html.j2"]),
)


@dataclass(frozen=True)
class VariantDef:
    """Dual-Use-Ausgabevariante eines Dokuments (Phase 3).

    Die A4-Mappe ist die implizite Default-Variante (_DEFAULT_VARIANT) und bleibt
    unverändert. Aushänge/Karten/Formulare definieren ein eigenes Seitenformat
    (page_css), eine Inhalts-Teilmenge (sections) und ob das "Chrome"
    (Header/Lenkungsblock/Historie/Entwurf-Badge) gezeigt wird.
    """
    key: str                       # "mappe" | "aushang" | "karte" | "formular" | "tasche"
    label: str
    page_css: str | None = None    # Datei unter templates/dokumente/, z. B. "variants/page_aushang.css"
    body_class: str = ""           # CSS-Klasse am <body> (z. B. "bare")
    sections: tuple[str, ...] | None = None  # None = alle Sections rendern
    chrome: bool = True            # False = ohne Header/Lenkung/Historie/Badge
    fillable: bool = False         # CSS-Schreibflächen statt Linien (Stufe 1)
    docx: bool = True              # DOCX-Export sinnvoll? (nur mappe/formular)
    wm_scale: float = 1.0          # Skalierung des Demo-Wasserzeichens

    def shows(self, key: str) -> bool:
        """True, wenn die Section mit diesem Key in dieser Variante gerendert wird."""
        return self.sections is None or key in self.sections


# Default-Variante: vollständige A4-Mappe (= bisheriges Verhalten)
_DEFAULT_VARIANT = VariantDef(key="mappe", label="Mappe (A4)")


@dataclass(frozen=True)
class TemplateDef:
    id: str
    title: str
    doc_type: str          # mappt auf Document.doc_type
    qb_key: str | None     # Standard-Qualitätsbereich
    template: str          # Dateiname unter templates/dokumente/
    classification: str    # "TEMPLATE" | "HYBRID" | "KI"
    description: str
    type_label: str = ""   # Dokumentenlenkung "Dokument-Typ"
    extra_fields: list[dict] = field(default_factory=list)  # optionale Eingaben (key,label)
    # KI-Abschnitte: Liste von {"key": str, "prompt": str, "system"?: str}
    # key  → context["ki"][key]  (wird in der Vorlage via {{ ki.<key> | safe }} genutzt)
    # prompt → Jinja2-Template-String; erhält org_context als Kontext
    # system → optionaler abweichender System-Prompt
    ki_sections: list[dict] = field(default_factory=list)
    # Dual-Use-Varianten (zusätzlich zur impliziten "mappe")
    variants: tuple[VariantDef, ...] = ()

    def variant(self, key: str | None) -> VariantDef | None:
        """Variante per Key (mappe = Default). None wenn unbekannt."""
        if key is None or key == "mappe":
            return _DEFAULT_VARIANT
        for v in self.variants:
            if v.key == key:
                return v
        return None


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
        variants=(
            VariantDef(
                key="aushang", label="Aushang 5-Momente (A3)", page_css="variants/page_aushang.css",
                body_class="bare", chrome=False, docx=False, wm_scale=2.0,
                sections=("haendehygiene", "psa"),
            ),
        ),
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
        variants=(
            VariantDef(
                key="aushang", label="Aushang (A3)", page_css="variants/page_aushang.css",
                body_class="bare", chrome=False, docx=False, wm_scale=2.0,
                sections=("sofortmassnahmen", "notfallnummern", "eskalationsstufen"),
            ),
            VariantDef(
                key="karte", label="Notfallkarte (A6)", page_css="variants/page_karte.css",
                body_class="bare", chrome=False, docx=False, wm_scale=0.4,
                sections=("notfallnummern",),
            ),
        ),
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
        variants=(
            VariantDef(
                key="karte", label="Notfallkarte (A6)", page_css="variants/page_karte.css",
                body_class="bare", chrome=False, docx=False, wm_scale=0.4,
                sections=("kernblatt", "medinfo", "notfallkontakte", "aerzte", "pflegedienst"),
            ),
        ),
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

    # ── Phase 2: KI-Dokumente ─────────────────────────────────────────────
    TemplateDef(
        id="gewaltschutzkonzept",
        title="Gewaltschutzkonzept",
        doc_type="sonstiges",
        qb_key="QB4",
        template="gewaltschutzkonzept.html.j2",
        classification="KI",
        description="KI-gestütztes Gewaltschutzkonzept: Leitbild, Prävention, Meldekette und Schulungskonzept.",
        type_label="Konzept / Gewaltschutz",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
        ki_sections=[
            {
                "key": "leitbild",
                "prompt": (
                    "Schreibe einen Leitbild-Absatz für das Gewaltschutzkonzept des ambulanten "
                    "Pflege-/Betreuungsdienstes '{org_name}'. "
                    "Betone die Würde und Selbstbestimmung betreuter Personen, Null-Toleranz gegenüber "
                    "Gewalt sowie das Recht auf Freiheit und körperliche Unversehrtheit. "
                    "Beziehe freiheitsentziehende Maßnahmen (FEM) als nur unter strenger rechtlicher "
                    "Prüfung (§ 1831 BGB) zulässige Ausnahme ein und nenne die Verantwortung der "
                    "{leitung_label}. Etwa 4–5 Sätze."
                ),
            },
            {
                "key": "praevention",
                "prompt": (
                    "Beschreibe Präventionsmaßnahmen gegen Gewalt im ambulanten Pflegedienst '{org_name}' "
                    "(Prüfteil {pruefteil}). "
                    "Themen: Personalauswahl, Einarbeitung, Supervision, Fallbesprechungen, "
                    "Deeskalationsschulung. Berücksichtige ambulanzspezifische Gefährdungen: Übergriffe "
                    "betreuter Personen auf Mitarbeitende (z. B. bei Demenz), Gewalt durch Angehörige "
                    "sowie die Isolation der Mitarbeitenden im Einzeleinsatz. Etwa 5–6 Sätze."
                ),
            },
            {
                "key": "meldekette",
                "prompt": (
                    "Beschreibe das Meldeverfahren bei Verdacht auf Gewalt im ambulanten Dienst '{org_name}'. "
                    "Nenne die Schritte: Wahrnehmen, Dokumentieren, Melden an {leitung_label}, externe "
                    "Beratung sowie die konkreten externen Stellen (Polizei bei strafrechtlich relevantem "
                    "Sachverhalt nach §§ 223 ff. StGB, Betreuungsgericht, zuständige Aufsichtsbehörde). "
                    "Nenne ausdrücklich die Meldepflicht gegenüber Kostenträger/Aufsicht nach § 47 SGB XI "
                    "Abs. 3. Etwa 4–5 Sätze."
                ),
            },
            {
                "key": "schulung",
                "prompt": (
                    "Beschreibe das Schulungskonzept zum Gewaltschutz für Mitarbeitende des "
                    "ambulanten Dienstes '{org_name}'. "
                    "Inhalte: Pflichtschulungen mit Frequenz (mind. jährlich) und Nachweisführung "
                    "(Teilnehmer-/Unterschriftenliste), Deeskalation, Erkennen von Warnsignalen, "
                    "Dokumentationspflichten. Etwa 3–4 Sätze."
                ),
            },
            {
                "key": "aufarbeitung",
                "prompt": (
                    "Beschreibe das Nachsorge- und Aufarbeitungsverfahren nach einem Gewaltvorfall im "
                    "ambulanten Dienst '{org_name}'. Themen: Unterstützungsangebote für betroffene "
                    "betreute Personen, psychosoziale Nachsorge/Supervision für betroffene Mitarbeitende, "
                    "strukturierte Fallauswertung im Team, Ableitung von Verbesserungsmaßnahmen sowie "
                    "Dokumentations- und ggf. Meldepflichten. Etwa 4–5 Sätze."
                ),
            },
        ],
    ),
    TemplateDef(
        id="verfahrensanweisung_sop",
        title="Verfahrensanweisung (SOP)",
        doc_type="sonstiges",
        qb_key="QB5",
        template="verfahrensanweisung_sop.html.j2",
        classification="KI",
        description="KI-gestützte generische Verfahrensanweisung (SOP): Zweck, Vorgehen und Verantwortlichkeiten.",
        type_label="Verfahrensanweisung / SOP",
        extra_fields=[
            {"key": "thema", "label": "Thema der Verfahrensanweisung (z. B. Medikamentenvergabe)"},
            {"key": "leitung_name", "label": "Name der Leitung"},
        ],
        ki_sections=[
            {
                "key": "zweck",
                "prompt": (
                    "Beschreibe Zweck und Ziel der Verfahrensanweisung zum Thema '{thema}' "
                    "für den ambulanten Pflege-/Betreuungsdienst '{org_name}' (Prüfteil {pruefteil}). "
                    "Nenne konkrete, für genau dieses Thema einschlägige Rechtsgrundlagen oder anerkannte "
                    "Leitlinien/Expertenstandards (z. B. DNQP-Expertenstandards bei Pflegethemen). "
                    "Weise darauf hin, dass die rechtliche Aktualität einrichtungsspezifisch zu prüfen ist. "
                    "Etwa 3–4 Sätze."
                ),
            },
            {
                "key": "vorgehen",
                "prompt": (
                    "Beschreibe das konkrete Vorgehen der Verfahrensanweisung '{thema}' im ambulanten "
                    "Dienst '{org_name}' in handlungsorientierten Einzelschritten, die für genau dieses "
                    "Thema fachlich korrekt sind (z. B. bei Medikamentenvergabe die 5-R-Regel, bei "
                    "Wundversorgung das Asepsis-Prinzip). Nenne typische Risiken und Sicherheitshinweise "
                    "sowie die jeweils erforderliche Dokumentation. Etwa 6–8 Sätze."
                ),
            },
            {
                "key": "verantwortlichkeiten",
                "prompt": (
                    "Beschreibe die Verantwortlichkeiten für die Verfahrensanweisung '{thema}' "
                    "im ambulanten Dienst '{org_name}'. "
                    "Nenne Rollen: {leitung_label}, ausführende Pflegekräfte, ggf. Qualitätsbeauftragte/r. "
                    "Etwa 3–4 Sätze."
                ),
            },
        ],
    ),
    TemplateDef(
        id="datenschutzkonzept",
        title="Datenschutzkonzept",
        doc_type="sonstiges",
        qb_key="QB5",
        template="datenschutzkonzept.html.j2",
        classification="HYBRID",
        description="HYBRID: Template-Gerüst (VVT-Tabelle, TOM) + KI-generierte Grundsätze und Betroffenenrechte.",
        type_label="Konzept / Datenschutz",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
        ki_sections=[
            {
                "key": "grundsaetze",
                "prompt": (
                    "Formuliere die Datenschutzgrundsätze (Art. 5 DSGVO) für den ambulanten "
                    "Pflege-/Betreuungsdienst '{org_name}'. "
                    "Erläutere: Zweckbindung, Datensparsamkeit, Speicherbegrenzung, Integrität, "
                    "Vertraulichkeit und Rechenschaftspflicht in der Praxis des Dienstes. "
                    "Beachte, dass für Sozialdaten das SGB X (§§ 67 ff.) als spezielleres Recht vorrangig "
                    "gilt. Formuliere ohne konkrete Jahresangaben zur Speicherdauer — diese sind "
                    "einrichtungsspezifisch und juristisch zu prüfen; weise auf gesetzliche "
                    "Aufbewahrungsfristen (z. B. § 147 AO) hin. Etwa 4–5 Sätze."
                ),
            },
            {
                "key": "betroffenenrechte",
                "prompt": (
                    "Erkläre die Rechte betroffener Personen (Betreute, Mitarbeitende) nach DSGVO "
                    "für den ambulanten Dienst '{org_name}'. "
                    "Nenne: Auskunftsrecht, Berichtigungsrecht, Recht auf Löschung, Widerspruchsrecht "
                    "und das konkrete Verfahren zur Geltendmachung. Nenne als Ansprechpartner die "
                    "{leitung_label} sowie die Kontaktmöglichkeit über den/die Datenschutzbeauftragte/n. "
                    "Etwa 4–5 Sätze."
                ),
            },
            {
                "key": "datenpannen",
                "prompt": (
                    "Beschreibe das Vorgehen bei Datenschutzverletzungen (Art. 33/34 DSGVO) im ambulanten "
                    "Dienst '{org_name}'. Nenne: Erkennen und internes Melden, die 72-Stunden-Frist zur "
                    "Meldung an die Aufsichtsbehörde, die Kriterien für eine Benachrichtigung der "
                    "Betroffenen (Art. 34 DSGVO) sowie die interne Dokumentationspflicht (Art. 33 Abs. 5 "
                    "DSGVO). Etwa 4–5 Sätze."
                ),
            },
        ],
    ),
    TemplateDef(
        id="qm_handbuch",
        title="QM-Handbuch",
        doc_type="qm_handbuch",
        qb_key="QB5",
        template="qm_handbuch.html.j2",
        classification="HYBRID",
        description="HYBRID: Standardkapitel als Template + KI-generiertes Leitbild und Organisationsbeschreibung.",
        type_label="Handbuch / Qualitätsmanagement",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
        ki_sections=[
            {
                "key": "leitbild",
                "prompt": (
                    "Schreibe ein Leitbild für das QM-Handbuch des ambulanten "
                    "Pflege-/Betreuungsdienstes '{org_name}' (Prüfteil {pruefteil}). "
                    "Kernthemen: Qualitätsverständnis, Menschenbild, Mitarbeiterorientierung, "
                    "kontinuierliche Verbesserung. Etwa 4–6 Sätze."
                ),
            },
            {
                "key": "organisationsbeschreibung",
                "prompt": (
                    "Schreibe eine sachliche Organisationsbeschreibung für das QM-Handbuch des "
                    "ambulanten Dienstes '{org_name}' (Prüfteil {pruefteil}). "
                    "Inhalt: Art des Dienstes, Versorgungsgebiet ('{versorgungsgebiet}'), "
                    "Leistungsspektrum ('{leistungsspektrum}'), Zielgruppe. Falls Versorgungsgebiet oder "
                    "Leistungsspektrum leer sind, verwende den deutlich markierten Platzhalter "
                    "[bitte ergänzen] statt zu erfinden. Etwa 3–5 Sätze."
                ),
            },
            {
                "key": "managementbewertung",
                "prompt": (
                    "Beschreibe das Element der Managementbewertung und kontinuierlichen Verbesserung "
                    "(PDCA-Zyklus) im QM-System des ambulanten Dienstes '{org_name}'. "
                    "Themen: jährliche Analyse der Qualitätsdaten durch die {leitung_label}, Auswertung "
                    "von Beschwerden, Fehlern und Audits, Ableitung und Nachverfolgung von "
                    "Verbesserungsmaßnahmen. Etwa 4–5 Sätze."
                ),
            },
        ],
    ),
    TemplateDef(
        id="risikomanagement_konzept",
        title="Risikomanagement-Konzept",
        doc_type="risikomanagement",
        qb_key="QB5",
        template="risikomanagement_konzept.html.j2",
        classification="KI",
        description="KI-gestütztes Risikomanagement-Konzept: Ziele, CIRS-Beschreibung und Risikoprozess.",
        type_label="Konzept / Risikomanagement",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
        ki_sections=[
            {
                "key": "ziele",
                "prompt": (
                    "Beschreibe die Ziele des Risikomanagements für den ambulanten "
                    "Pflege-/Betreuungsdienst '{org_name}' (Prüfteil {pruefteil}). "
                    "Stelle die Patientensicherheit als primäres Ziel heraus; rechtliche Absicherung "
                    "ergibt sich als Folge konsequenter Patientensicherheit. Weitere Schwerpunkte: "
                    "lernende Organisation und kontinuierliche Verbesserung. Nenne als normative Basis "
                    "§§ 112/113 SGB XI und die DNQP-Expertenstandards. Etwa 4–5 Sätze."
                ),
            },
            {
                "key": "cirs_beschreibung",
                "prompt": (
                    "Erkläre das Konzept des Kritischen Incident Reporting System (CIRS) für den "
                    "ambulanten Dienst '{org_name}'. "
                    "Nenne: Zweck, Prinzip der Sanktionsfreiheit, anonyme Meldung, Lerneffekte sowie "
                    "die Möglichkeit überregionaler anonymer CIRS-Meldeplattformen für die ambulante "
                    "Pflege. Etwa 3–4 Sätze."
                ),
            },
            {
                "key": "prozess",
                "prompt": (
                    "Beschreibe den Risikomanagement-Prozess (Identifikation, Bewertung, Maßnahmen, "
                    "Wirksamkeitsprüfung) für den ambulanten Dienst '{org_name}'. "
                    "Erläutere, wie Risiken priorisiert und Maßnahmen verfolgt werden. "
                    "Etwa 4–5 Sätze."
                ),
            },
        ],
    ),

    # ── Phase 3: Praxisnachweis-Blankoformulare (TEMPLATE, kein KI) ─────────
    # QB1 — Risiko/Anamnese/Ereignis
    TemplateDef(
        id="risikoassessment_bogen", title="Risikoassessment-Bogen",
        doc_type="sonstiges", qb_key="QB1", template="risikoassessment_bogen.html.j2",
        classification="TEMPLATE",
        description="Blanko-Sammelbogen für Sturz-, Dekubitus-, Ernährungs- und Schmerzrisiko (QB1.2).",
        type_label="Assessment / Risikoerfassung",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
        variants=(
            VariantDef(
                key="formular", label="Klemmbrett-Formular (A4)", page_css="variants/page_formular.css",
                body_class="fillable", chrome=True, fillable=True, docx=True,
            ),
        ),
    ),
    TemplateDef(
        id="pflegeanamnese", title="Pflege-/Betreuungsanamnese",
        doc_type="sonstiges", qb_key="QB1", template="pflegeanamnese.html.j2",
        classification="TEMPLATE",
        description="Blanko-Anamnese inkl. Biographie und Präferenzen der versorgten Person (QB1.1/1.4).",
        type_label="Formular / Anamnese",
    ),
    TemplateDef(
        id="sturzprotokoll", title="Sturz- und Ereignisprotokoll",
        doc_type="sonstiges", qb_key="QB1", template="sturzprotokoll.html.j2",
        classification="TEMPLATE",
        description="Blanko-Protokoll zur Dokumentation und Analyse von Stürzen/Zwischenfällen (QB1.3.4).",
        type_label="Protokoll / Ereignis",
    ),
    # QB2 — Planung & Leistungsnachweis
    TemplateDef(
        id="pflegeplanung", title="Pflege-/Betreuungsplanung",
        doc_type="pflegekonzept", qb_key="QB2", template="pflegeplanung.html.j2",
        classification="TEMPLATE",
        description="Blanko-Pflege-/Betreuungsplan im PESR-Schema mit Zielen und Maßnahmen (QB1.4/QB2).",
        type_label="Plan / Pflegeplanung",
    ),
    TemplateDef(
        id="leistungsnachweis", title="Leistungsnachweis",
        doc_type="sonstiges", qb_key="QB2", template="leistungsnachweis.html.j2",
        classification="TEMPLATE",
        description="Blanko-Raster zum täglichen Abzeichnen vereinbarter Leistungen (QB2).",
        type_label="Nachweis / Leistungen",
        variants=(
            VariantDef(
                key="formular", label="Klemmbrett-Formular (A4)", page_css="variants/page_formular.css",
                body_class="fillable", chrome=True, fillable=True, docx=True,
            ),
        ),
    ),
    # QB3 — Behandlungspflege-Nachweise
    TemplateDef(
        id="medikamentenplan", title="Medikamentenplan",
        doc_type="sonstiges", qb_key="QB3", template="medikamentenplan.html.j2",
        classification="TEMPLATE",
        description="Blanko-Medikationsdokumentation inkl. Gabe-Abzeichnung (QB3.1).",
        type_label="Nachweis / Medikation",
    ),
    TemplateDef(
        id="btm_bestandsblatt", title="BtM-Bestands- und Nachweisblatt",
        doc_type="sonstiges", qb_key="QB3", template="btm_bestandsblatt.html.j2",
        classification="TEMPLATE",
        description=(
            "Lückenlose BtM-Nachweisführung je Person und Betäubungsmittel: Zugang, "
            "Abgang/Verwurf, Restbestand, Bestandskontrolle, Rückgabe/Vernichtung "
            "(BtMVV; 3 Jahre aufzubewahren). Der Medikamentenplan allein genügt nicht."
        ),
        type_label="Nachweis / Betäubungsmittel",
    ),
    TemplateDef(
        id="wunddokumentation", title="Wunddokumentation",
        doc_type="sonstiges", qb_key="QB3", template="wunddokumentation.html.j2",
        classification="TEMPLATE",
        description="Blanko-Wunddokumentationsblatt mit Wundstatus und Verlauf (QB3.2).",
        type_label="Nachweis / Wundversorgung",
    ),
    TemplateDef(
        id="schmerzprotokoll", title="Schmerzprotokoll",
        doc_type="sonstiges", qb_key="QB3", template="schmerzprotokoll.html.j2",
        classification="TEMPLATE",
        description="Blanko-Schmerzassessment und -verlauf (NRS/BESD) mit Maßnahmen (QB3.3).",
        type_label="Protokoll / Schmerz",
    ),
    TemplateDef(
        id="vitalwertprotokoll", title="Vitalwert- und Blutzuckerprotokoll",
        doc_type="sonstiges", qb_key="QB3", template="vitalwertprotokoll.html.j2",
        classification="TEMPLATE",
        description="Blanko-Protokoll für Vitalzeichen und Blutzuckermessungen (QB3.6).",
        type_label="Protokoll / Vitalwerte",
    ),
    # QB4 — FEM & Meldewesen
    TemplateDef(
        id="fem_dokumentation", title="Dokumentation freiheitsentziehender Maßnahmen",
        doc_type="sonstiges", qb_key="QB4", template="fem_dokumentation.html.j2",
        classification="TEMPLATE",
        description="Blanko-FEM-Doku: Rechtsgrundlage (§ 1831 BGB), Alternativprüfung, Überprüfung (QB4.3).",
        type_label="Nachweis / FEM",
    ),
    TemplateDef(
        id="meldeprotokoll_gewalt", title="Meldeprotokoll Gewalt-/Vernachlässigungsverdacht",
        doc_type="sonstiges", qb_key="QB4", template="meldeprotokoll_gewalt.html.j2",
        classification="TEMPLATE",
        description="Blanko-Meldeprotokoll für Verdachtsfälle inkl. Meldekette (QB4.2.3).",
        type_label="Protokoll / Meldung",
    ),
    # QB5 — Organisation
    TemplateDef(
        id="dienst_tourenplan", title="Dienst- und Tourenplan",
        doc_type="dienstplan", qb_key="QB5", template="dienst_tourenplan.html.j2",
        classification="TEMPLATE",
        description="Blanko-Dienst-/Tourenplan inkl. Qualifikations- und Vertretungshinweis (QB5.5).",
        type_label="Plan / Dienst- und Tourenplanung",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
    ),
    TemplateDef(
        id="fortbildungsnachweis_register", title="Fortbildungsnachweis-Register",
        doc_type="fortbildungsnachweis", qb_key="QB5", template="fortbildungsnachweis_register.html.j2",
        classification="TEMPLATE",
        description="Blanko-Teilnehmer-/Nachweisregister für durchgeführte Fortbildungen (QB5.2.3).",
        type_label="Nachweis / Fortbildung",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
    ),
    TemplateDef(
        id="cirs_meldebogen", title="CIRS-Meldebogen",
        doc_type="risikomanagement", qb_key="QB5", template="cirs_meldebogen.html.j2",
        classification="TEMPLATE",
        description="Blanko-Meldebogen für kritische Ereignisse/Beinahe-Fehler (CIRS, QB5.6.3).",
        type_label="Formular / CIRS",
    ),
    TemplateDef(
        id="einarbeitungskonzept", title="Einarbeitungskonzept",
        doc_type="sonstiges", qb_key="QB5", template="einarbeitungskonzept.html.j2",
        classification="TEMPLATE",
        description="Strukturiertes Einarbeitungskonzept mit Checkliste und Zeitplan (QB5.2.4).",
        type_label="Konzept / Einarbeitung",
        extra_fields=[{"key": "leitung_name", "label": "Name der Leitung"}],
    ),
    TemplateDef(
        id="massnahmen_evaluierungsbogen", title="Maßnahmenevaluierungsbogen",
        doc_type="sonstiges", qb_key="QB5", template="massnahmen_evaluierungsbogen.html.j2",
        classification="TEMPLATE",
        description="Operativer PDCA-Nachweis: erkannte Qualitätsprobleme von der Maßnahme bis zur Wirksamkeitsprüfung (QB5.1.3/5.1.4).",
        type_label="Nachweis / Maßnahmenevaluation",
    ),
    TemplateDef(
        id="leitlinien_nutzungsnachweis", title="Nachweis Nutzung von Expertenstandards & Leitlinien",
        doc_type="sonstiges", qb_key="QB5", template="leitlinien_nutzungsnachweis.html.j2",
        classification="TEMPLATE",
        description="Belegt, welche Expertenstandards/Leitlinien (DNQP, KRINKO) der Dienst eingeführt hat und anwendet (QB5.1.2).",
        type_label="Nachweis / Expertenstandards",
    ),
    TemplateDef(
        id="beratungsprotokoll_risiken", title="Beratungs- und Hinweisprotokoll (Risiken)",
        doc_type="sonstiges", qb_key="QB1", template="beratungsprotokoll_risiken.html.j2",
        classification="TEMPLATE",
        description="Dokumentiert Beratung/Hinweise zu Risiken, Destabilisierung und Hilfsmitteln — sichert die Bewertung auch bei abgelehnter Empfehlung (QB1.2/1.3, QB2).",
        type_label="Protokoll / Risikoberatung",
    ),
    TemplateDef(
        id="hautbefund_verlaufsbogen", title="Hautbefund- und Verlaufsbogen",
        doc_type="sonstiges", qb_key="QB2", template="hautbefund_verlaufsbogen.html.j2",
        classification="TEMPLATE",
        description="Verlaufsdokumentation von Hautauffälligkeiten unterhalb der Wundschwelle (QB2.5.3).",
        type_label="Nachweis / Hautbefund",
    ),
    TemplateDef(
        id="anleitungsplan_angehoerige", title="Anleitungsplan für pflegende Angehörige",
        doc_type="sonstiges", qb_key="QB2", template="anleitungsplan_angehoerige.html.j2",
        classification="TEMPLATE",
        description="Methodische Anleitung/Beratung Angehöriger mit Kompetenzentwicklung (QB2.9).",
        type_label="Plan / Anleitung Angehörige",
    ),
    TemplateDef(
        id="anleitungsplan_patient", title="Anleitungsplan zur Selbstpflegeförderung",
        doc_type="sonstiges", qb_key="QB2", template="anleitungsplan_patient.html.j2",
        classification="TEMPLATE",
        description="Methodische Anleitung der versorgten Person zur Förderung der Selbstpflegekompetenz (QB2.10).",
        type_label="Plan / Selbstpflegeförderung",
    ),
    # ── QB3-Spezialvorlagen: HKP / außerklinische Intensiv- (AKI) / psychiatr. HKP (pHKP) ──
    TemplateDef(
        id="hkp_kommunikationslog", title="Arzt-Kommunikationslog (HKP)",
        doc_type="sonstiges", qb_key="QB3", template="hkp_kommunikationslog.html.j2",
        classification="TEMPLATE",
        description="Laufendes Protokoll der Arzt-Kommunikation je Person (QB3.1.2/3.2.4, § 132a SGB V).",
        type_label="Protokoll / Arzt-Kommunikation",
    ),
    TemplateDef(
        id="leitlinien_checkliste_hkp", title="Leitlinien-Checkliste je HKP-Maßnahme",
        doc_type="sonstiges", qb_key="QB3", template="leitlinien_checkliste_hkp.html.j2",
        classification="TEMPLATE",
        description="Nachweis leitlinienkonformer Durchführung je HKP-Maßnahme (QB3.1.4).",
        type_label="Checkliste / Leitlinien HKP",
    ),
    TemplateDef(
        id="aki_aufnahmedokumentation", title="AKI-Aufnahmedokumentation",
        doc_type="sonstiges", qb_key="QB3", template="aki_aufnahmedokumentation.html.j2",
        classification="TEMPLATE",
        description="Aufnahme außerklinische Intensivpflege inkl. Beatmungsparameter/Weaningpotenzial (QB3.2.1, § 37c SGB V).",
        type_label="Aufnahme / AKI",
    ),
    TemplateDef(
        id="aki_risikoplan", title="AKI-Risiko- und Notfallplan",
        doc_type="sonstiges", qb_key="QB3", template="aki_risikoplan.html.j2",
        classification="TEMPLATE",
        description="AKI-spezifische Notfallszenarien und Sofortmaßnahmen (QB3.2.2).",
        type_label="Plan / AKI-Notfall",
    ),
    TemplateDef(
        id="aki_angehoerigen_schulungsnachweis", title="AKI-Angehörigen-Schulungsnachweis",
        doc_type="fortbildungsnachweis", qb_key="QB3", template="aki_angehoerigen_schulungsnachweis.html.j2",
        classification="TEMPLATE",
        description="Schulungsnachweis für Angehörige zu Geräten/Notfall in der AKI (QB3.2.7).",
        type_label="Nachweis / AKI-Schulung",
    ),
    TemplateDef(
        id="phkp_aufnahmedokumentation", title="pHKP-Aufnahmedokumentation",
        doc_type="sonstiges", qb_key="QB3", template="phkp_aufnahmedokumentation.html.j2",
        classification="TEMPLATE",
        description="Aufnahme psychiatrische häusliche Krankenpflege inkl. Behandlungsplan/Frühwarnzeichen (QB3.3.1).",
        type_label="Aufnahme / pHKP",
    ),
    TemplateDef(
        id="phkp_krisenplan", title="pHKP-Krisenplan",
        doc_type="sonstiges", qb_key="QB3", template="phkp_krisenplan.html.j2",
        classification="TEMPLATE",
        description="Personenspezifischer psychiatrischer Krisenplan (Frühwarnzeichen/Deeskalation/Notfallkontakte) (QB3.3.2).",
        type_label="Plan / pHKP-Krise",
    ),
    TemplateDef(
        id="fallbesprechungsprotokoll_phkp", title="Fallbesprechungsprotokoll (pHKP)",
        doc_type="sonstiges", qb_key="QB3", template="fallbesprechungsprotokoll_phkp.html.j2",
        classification="TEMPLATE",
        description="Interprofessionelle Fallbesprechung (Arzt/SpDi/weitere Beteiligte) (QB3.3.6).",
        type_label="Protokoll / Fallbesprechung",
    ),
    # ── 1b-spezifische Vorlagen (Betreuungsdienste) ──
    TemplateDef(
        id="betreuungsverlaufsdokumentation", title="Betreuungsverlaufsdokumentation",
        doc_type="sonstiges", qb_key="QB1", template="betreuungsverlaufsdokumentation.html.j2",
        classification="TEMPLATE",
        description="Laufender Nachweis erbrachter Betreuungs-/Alltagsbegleitungsleistungen je Einsatz, § 36 SGB XI (1b QB1).",
        type_label="Nachweis / Betreuungsverlauf",
    ),
    TemplateDef(
        id="betreuungsplanung_1b", title="Betreuungsplanung (§ 36 SGB XI)",
        doc_type="pflegekonzept", qb_key="QB1", template="betreuungsplanung_1b.html.j2",
        classification="TEMPLATE",
        description="Individuelle Betreuungsziele, Maßnahmen und Tagesstruktur für Betreuungsdienste (1b QB1).",
        type_label="Plan / Betreuung",
    ),
    TemplateDef(
        id="qualifizierungsnachweis_betreuungskraft", title="Qualifizierungsnachweis Betreuungskräfte",
        doc_type="fortbildungsnachweis", qb_key="QB5", template="qualifizierungsnachweis_betreuungskraft.html.j2",
        classification="TEMPLATE",
        description="Belegt die Qualifizierung der Betreuungskräfte nach § 53b SGB XI (1b QB3).",
        type_label="Nachweis / Qualifizierung",
    ),
    TemplateDef(
        id="hygiene_begehungsprotokoll_1b", title="Hygiene-Begehungsprotokoll (ambulant)",
        doc_type="hygieneplan", qb_key="QB5", template="hygiene_begehungsprotokoll_1b.html.j2",
        classification="TEMPLATE",
        description="Checkliste zur regelmäßigen Hygiene-Begehung im Betreuungsdienst (1b QB3).",
        type_label="Protokoll / Hygiene-Begehung",
    ),
]

_REGISTRY_BY_ID = {t.id: t for t in REGISTRY}

# ── Statische Fallback-Inhalte für KI/HYBRID-Abschnitte ─────────────────────────
# Ohne aktiven KI-Dienst (ANTHROPIC_API_KEY) wird statt eines leeren Platzhalters
# ein vollwertiger, fachlich fundierter Standardtext eingesetzt — das Dokument ist
# immer sofort nutzbar und nur noch einrichtungsindividuell anzupassen.
_KI_FALLBACKS: dict[tuple[str, str], str] = {
    ("gewaltschutzkonzept", "leitbild"):
        "<p>Unser Dienst bekennt sich uneingeschränkt zur Würde, Selbstbestimmung und körperlichen "
        "Unversehrtheit der betreuten Menschen. Gewalt in jeder Form — körperlich, psychisch, sexuell, "
        "durch Vernachlässigung oder durch Einschränkung der Freiheit — wird nicht geduldet. "
        "Freiheitsentziehende Maßnahmen sind nur als letztes Mittel und ausschließlich auf richterlicher "
        "Grundlage (§ 1831 BGB) zulässig. Die Leitung trägt die Verantwortung für die Umsetzung dieses "
        "Schutzauftrags und fördert eine Kultur, in der kritische Situationen offen angesprochen werden.</p>",
    ("gewaltschutzkonzept", "praevention"):
        "<ul>"
        "<li>Sorgfältige Personalauswahl (Führungszeugnis) und strukturierte Einarbeitung.</li>"
        "<li>Regelmäßige Fallbesprechungen, kollegiale Beratung und bei Bedarf Supervision.</li>"
        "<li>Schulung in Deeskalation und im Erkennen von Warnsignalen.</li>"
        "<li>Beachtung ambulanzspezifischer Gefährdungen: Übergriffe betreuter Personen (z. B. bei Demenz), "
        "Gewalt durch Angehörige sowie die Isolation im Einzeleinsatz.</li>"
        "<li>Klare Regeln zum Vorgehen in Belastungs- und Konfliktsituationen.</li>"
        "</ul>",
    ("gewaltschutzkonzept", "meldekette"):
        "<p>Bei Verdacht auf Gewalt gilt: <strong>Wahrnehmen → Dokumentieren → unverzüglich an die "
        "Leitung melden → bewerten → handeln.</strong> Je nach Sachverhalt werden externe Stellen "
        "eingebunden: Polizei bei strafrechtlich relevanten Vorfällen (§§ 223 ff. StGB), das "
        "Betreuungsgericht sowie die zuständige Aufsichtsbehörde. Schwerwiegende Vorkommnisse werden "
        "gegenüber Kostenträger/Aufsicht gemeldet (§ 47 Abs. 3 SGB XI). Jede Meldung und die ergriffenen "
        "Maßnahmen werden nachvollziehbar dokumentiert.</p>",
    ("gewaltschutzkonzept", "schulung"):
        "<p>Alle Mitarbeitenden werden mindestens jährlich zum Gewaltschutz geschult (Deeskalation, "
        "Erkennen von Warnsignalen, Melde- und Dokumentationspflichten). Die Teilnahme wird über "
        "Teilnehmer-/Unterschriftenlisten nachgewiesen und in der Personalakte hinterlegt.</p>",
    ("gewaltschutzkonzept", "aufarbeitung"):
        "<p>Nach einem Vorfall werden betroffene betreute Personen unterstützt und betroffene "
        "Mitarbeitende psychosozial begleitet (Nachsorge/Supervision). Der Vorfall wird strukturiert im "
        "Team ausgewertet, Verbesserungsmaßnahmen werden abgeleitet und nachverfolgt; Dokumentations- und "
        "ggf. Meldepflichten werden eingehalten.</p>",
    ("verfahrensanweisung_sop", "zweck"):
        "<p>Diese Verfahrensanweisung regelt das in der Kopfzeile genannte Thema verbindlich für alle "
        "Mitarbeitenden und sichert eine einheitliche, fachgerechte und sichere Durchführung. Sie stützt "
        "sich auf die einschlägigen rechtlichen Grundlagen sowie anerkannte Leitlinien/Expertenstandards "
        "(z. B. DNQP-Expertenstandards bei pflegerischen Themen). <span class='doc-meta__placeholder'>"
        "[Einschlägige Norm/Leitlinie für dieses Thema hier konkretisieren — Aktualität einrichtungs"
        "spezifisch prüfen.]</span></p>",
    ("verfahrensanweisung_sop", "vorgehen"):
        "<p>Das Vorgehen ist in nachvollziehbaren Einzelschritten festzulegen:</p>"
        "<ul>"
        "<li>Vorbereitung (Material, Hygiene, Information der betreuten Person).</li>"
        "<li>Durchführung gemäß fachlichem Standard (z. B. 5-R-Regel bei Medikamentengabe, "
        "Asepsis bei Wundversorgung).</li>"
        "<li>Beachtung der typischen Risiken und Sicherheitshinweise.</li>"
        "<li>Nachbereitung und vollständige Dokumentation des Vorgangs.</li>"
        "</ul>"
        "<p class='doc-meta__placeholder'>[Themenspezifische Schritte hier konkretisieren.]</p>",
    ("verfahrensanweisung_sop", "verantwortlichkeiten"):
        "<p>Die Leitung verantwortet Erstellung, Freigabe und Aktualität dieser Verfahrensanweisung. "
        "Die ausführenden Pflege-/Betreuungskräfte setzen sie verbindlich um. Die/der "
        "Qualitätsbeauftragte überwacht die Einhaltung und veranlasst Aktualisierungen.</p>",
    ("datenschutzkonzept", "grundsaetze"):
        "<p>Die Verarbeitung personenbezogener Daten folgt den Grundsätzen des Art. 5 DSGVO: "
        "Zweckbindung, Datenminimierung, Speicherbegrenzung sowie Integrität und Vertraulichkeit; die "
        "Einhaltung wird durch die Leitung verantwortet (Rechenschaftspflicht). Für Sozialdaten gilt "
        "vorrangig das SGB X (§§ 67 ff.). Daten werden nur so lange aufbewahrt, wie es erforderlich ist "
        "bzw. gesetzliche Aufbewahrungsfristen es verlangen. <span class='doc-meta__placeholder'>"
        "[Konkrete Aufbewahrungsfristen einrichtungsspezifisch und juristisch prüfen.]</span></p>",
    ("datenschutzkonzept", "betroffenenrechte"):
        "<p>Betroffene Personen (Betreute, Mitarbeitende) haben das Recht auf Auskunft, Berichtigung, "
        "Löschung, Einschränkung der Verarbeitung, Datenübertragbarkeit und Widerspruch (Art. 15–21 "
        "DSGVO). Anträge sind an die Leitung zu richten; die Bearbeitung erfolgt unverzüglich, spätestens "
        "innerhalb eines Monats. Ansprechpartner ist zudem der/die Datenschutzbeauftragte.</p>",
    ("datenschutzkonzept", "datenpannen"):
        "<p>Datenschutzverletzungen sind unverzüglich intern an die Leitung zu melden. Meldepflichtige "
        "Verletzungen werden binnen <strong>72 Stunden</strong> der Aufsichtsbehörde gemeldet (Art. 33 "
        "DSGVO); bei hohem Risiko werden die Betroffenen benachrichtigt (Art. 34 DSGVO). Alle Vorfälle "
        "werden intern dokumentiert (Art. 33 Abs. 5 DSGVO).</p>",
    ("qm_handbuch", "leitbild"):
        "<p>Qualität bedeutet für unseren Dienst eine an den Bedürfnissen und der Selbstbestimmung der "
        "betreuten Menschen ausgerichtete, fachlich fundierte Versorgung. Wir handeln wertschätzend, "
        "verlässlich und transparent. Unsere Mitarbeitenden sind die Grundlage unserer Qualität; wir "
        "fördern ihre Kompetenz und Zufriedenheit. Wir verstehen Qualität als kontinuierlichen "
        "Verbesserungsprozess.</p>",
    ("qm_handbuch", "organisationsbeschreibung"):
        "<p>Unser Dienst erbringt ambulante Leistungen für Menschen in der eigenen Häuslichkeit. "
        "<span class='doc-meta__placeholder'>[Versorgungsgebiet, Leistungsspektrum und Zielgruppe hier "
        "ergänzen — diese Angaben können auch im Konto unter „Organisation“ hinterlegt und automatisch "
        "übernommen werden.]</span></p>",
    ("qm_handbuch", "managementbewertung"):
        "<p>Die Leitung wertet mindestens jährlich die Qualitätsdaten aus (Beschwerden, Fehler-/CIRS-"
        "Meldungen, interne Audits, Prüfergebnisse). Auf dieser Basis werden Verbesserungsmaßnahmen "
        "abgeleitet, mit Verantwortlichen und Fristen versehen und auf ihre Wirksamkeit überprüft "
        "(PDCA-Zyklus). Die Ergebnisse werden dokumentiert und ins Team kommuniziert.</p>",
    ("risikomanagement_konzept", "ziele"):
        "<p>Vorrangiges Ziel des Risikomanagements ist die Sicherheit der betreuten Menschen; die "
        "rechtliche Absicherung des Dienstes ergibt sich als Folge konsequenter Sicherheitsarbeit. "
        "Weitere Ziele sind eine lernende Organisation und kontinuierliche Verbesserung. Normative Basis "
        "sind §§ 112/113 SGB XI sowie die einschlägigen DNQP-Expertenstandards.</p>",
    ("risikomanagement_konzept", "cirs_beschreibung"):
        "<p>Das Critical Incident Reporting System (CIRS) dient dem sanktionsfreien, anonymen Melden "
        "kritischer Ereignisse und Beinahe-Fehler mit dem Ziel, daraus zu lernen und Wiederholungen zu "
        "vermeiden. Meldungen werden ausgewertet, Maßnahmen abgeleitet und die Erkenntnisse ins Team "
        "zurückgespiegelt. Ergänzend können überregionale anonyme CIRS-Plattformen für die ambulante "
        "Pflege genutzt werden.</p>",
    ("risikomanagement_konzept", "prozess"):
        "<p>Der Risikomanagement-Prozess umfasst vier Schritte: <strong>Identifikation</strong> "
        "(Erkennen von Risiken aus Assessments, Meldungen, Beschwerden), <strong>Bewertung</strong> "
        "(Eintrittswahrscheinlichkeit × Schadensausmaß, Priorisierung), <strong>Maßnahmen</strong> "
        "(Festlegung mit Verantwortlichen und Fristen) und <strong>Wirksamkeitsprüfung</strong> "
        "(Evaluation, ggf. Anpassung). Der Prozess wird fortlaufend geführt und dokumentiert.</p>",
}

# ── Individualisierung: Freitext „gelebte Prozessabläufe" ───────────────────
# Optionales Feld, mit dem der Dienst individuelle Festlegungen und tatsächlich
# gelebte Abläufe einbringt. Erscheint VERBATIM als eigener Abschnitt im Dokument
# (kein KI-Halluzinationsrisiko) und fließt zusätzlich in den KI-Kontext (org_flat).
_INDIVIDUAL_FIELD = {
    "key": "individuelle_prozesse",
    "label": "Individuelle Festlegungen / gelebte Prozessabläufe (optional)",
    "multiline": True,
}
# Konzept-/Plan-/SOP-Dokumente, bei denen Individualisierung sinnvoll ist
# (reine Blanko-Formulare/Nachweise werden ohnehin per Hand befüllt).
_INDIVIDUAL_TEMPLATES = {
    "hygieneplan", "desinfektionsplan", "fortbildungsplan", "gewaltschutzkonzept",
    "datenschutzkonzept", "qm_handbuch", "risikomanagement_konzept",
    "verfahrensanweisung_sop", "notfallplan", "einarbeitungskonzept",
    "organigramm", "stellenbeschreibung", "qualifikationsmatrix",
    "beschwerdeformular", "leistungsvertrag", "dienst_tourenplan",
}
for _t in REGISTRY:
    if _t.id in _INDIVIDUAL_TEMPLATES:
        _t.extra_fields.append(dict(_INDIVIDUAL_FIELD))


# Template-ID-Aliasse für Rückwärtskompatibilität/DX (#74).
# Kurzaliasse (z. B. behandlungspflege_ln) werden auf den kanonischen ID aufgelöst.
_TEMPLATE_ALIASES: dict[str, str] = {
    "behandlungspflege_ln": "behandlungspflege_leistungsnachweis",
}


def get_template(template_id: str) -> TemplateDef | None:
    canonical = _TEMPLATE_ALIASES.get(template_id, template_id)
    return _REGISTRY_BY_ID.get(canonical)


# Vorlagen mit qb_key "QB3" sind die 1a-spezifischen ärztlichen Behandlungspflege-
# Maßnahmen (HKP). Ambulante Betreuungsdienste (Teil 1b) haben keinen QB3-ärztlich
# → diese Vorlagen werden 1b NICHT angeboten.
# Betreuungsspezifische Vorlagen — nur für 1b anzeigen (nicht in 1a).
_ONLY_1B = {
    "betreuungsverlaufsdokumentation",
    "betreuungsplanung_1b",
    "qualifizierungsnachweis_betreuungskraft",
    "hygiene_begehungsprotokoll_1b",
}


# 1a-klinische Vorlagen (körperbezogene Pflege/Behandlung) — für reine
# Betreuungsdienste (1b, § 36 SGB XI) fachlich NICHT vorgesehen. Eindeutige Fälle,
# von Persona-Tests belegt (R4/R6): ohne diesen Filter konnte 1b sie generieren.
_ONLY_1A_EXPLICIT = {
    "fem_dokumentation",            # FEM inkl. richterl. Beschluss (§ 1831 BGB)
    "pflegeanamnese",               # körperbezogene Pflegeanamnese (1b: Betreuungsanamnese)
    "sturzprotokoll",               # klinisches Sturzprotokoll
    "hautbefund_verlaufsbogen",     # Dekubitus-/Hautbefund (klinisch)
    "behandlungspflege_leistungsnachweis",
    # #28 — weitere 1a-only-Vorlagen, die für 1b fälschlich erzeugbar waren:
    "pflegeplanung",                # PESR-Pflegeplanung (klinisch); 1b nutzt betreuungsplanung_1b
    "anleitungsplan_patient",       # Selbstpflegeförderung (HKP-Anleitung) — kein 1b-Pendant
    "leitlinien_nutzungsnachweis",  # Expertenstandards/Leitlinien §113a SGB XI (Pflegeeinrichtung)
    "btm_bestandsblatt",            # BtM = Behandlungspflege; 1b gibt keine BtM (wie medikamentenplan)
}

_ONLY_1A_SLOT_DERIVED: set[str] | None = None


def _only_1a_template_ids() -> set[str]:
    """1a-only-Vorlagen = explizit klinische + alle, deren Mappe-Slots AUSSCHLIESSLICH
    1a sind. Fachliche Quelle = mappe_slots.required_for (lazy import → kein Zyklus)."""
    global _ONLY_1A_SLOT_DERIVED
    if _ONLY_1A_SLOT_DERIVED is None:
        from app.services import mappe_slots
        by_tpl: dict[str, set[str]] = {}
        for s in mappe_slots.MAPPE_SLOTS:
            if s.generator_template_id:
                by_tpl.setdefault(s.generator_template_id, set()).update(s.required_for)
        _ONLY_1A_SLOT_DERIVED = {t for t, p in by_tpl.items() if p == {"1a"}}
    return _ONLY_1A_EXPLICIT | _ONLY_1A_SLOT_DERIVED


def _template_for_pruefteil(t: TemplateDef, pruefteil: str | None) -> bool:
    if pruefteil == "1b" and t.qb_key == "QB3":
        return False
    if pruefteil != "1b" and t.id in _ONLY_1B:
        return False
    # 1a-klinische Vorlagen für reine Betreuungsdienste (1b) ausblenden/sperren.
    if pruefteil == "1b" and t.id in _only_1a_template_ids():
        return False
    return True


def list_templates(pruefteil: str | None = None) -> list[TemplateDef]:
    return [t for t in REGISTRY if _template_for_pruefteil(t, pruefteil)]


# ── Demo-Predikat ─────────────────────────────────────────────────────────────

_DEMO_TIERS = {"pilot", "trial", "demo"}


def org_is_demo(org) -> bool:
    """True wenn org.subscription_tier ein kostenloser/Demo-Tarif ist."""
    return getattr(org, "subscription_tier", "pilot") in _DEMO_TIERS


def _render_user_prompt(prompt_template: str, org_context: dict) -> str:
    """Rendert den KI-User-Prompt mit dem Org-Kontext (simple str.format_map)."""
    try:
        return prompt_template.format_map(org_context)
    except KeyError:
        return prompt_template


def _build_context(
    org,
    tdef: TemplateDef,
    extra: dict | None,
    doc=None,
    variant: VariantDef | None = None,
    *,
    skip_ki: bool = False,
) -> dict:
    """skip_ki=True überspringt die KI-Aufrufe und nutzt die statischen
    Fallback-Inhalte — für den Editor-Startinhalt (Draft) reicht das und
    kostet weder Latenz noch Tokens."""
    from app.services import ki_service  # lazy import — kein API-Key nötig beim Import

    extra = extra or {}
    leitung_label = "Pflegedienstleitung" if org.pruefteil == "1a" else "Betreuungsleitung"

    addr_parts = [p for p in [org.street, f"{(org.postal_code or '').strip()} {(org.city or '').strip()}".strip()] if p]
    address_line = ", ".join(addr_parts)
    contact_line = org.contact_email or ""

    # extra['leitung_name'] überschreibt den DB-Wert (Abwärtskompatibilität)
    leitung_name_resolved = extra.get("leitung_name") or getattr(org, "leitung_name", None)
    leitung_qualifikation_resolved = getattr(org, "leitung_qualifikation", None)

    def _g(attr: str) -> str | None:
        """Org-Attribut lesen; extra überschreibt DB (Abwärtskompatibilität)."""
        return extra.get(attr) or getattr(org, attr, None)

    def _fmt(dt):
        return dt.strftime("%d.%m.%Y") if dt else None

    # ── Personalstamm → context['staff'] + Funktionsträger-Ableitung ──────────
    _FN_LABELS = {
        "leitung": "Leitung", "stellv_leitung": "Stellv. Leitung",
        "verantwortliche_fachkraft": "Verantwortliche Fachkraft", "qmb": "QMB",
        "hygiene_beauftragter": "Hygienebeauftragte:r", "ersthelfer": "Ersthelfer:in",
        "datenschutzbeauftragter": "Datenschutzbeauftragte:r",
        "pflegefachkraft": "Pflegefachkraft", "pflegehilfskraft": "Pflegehilfskraft",
        "betreuungskraft": "Betreuungskraft (§ 53b)", "verwaltung": "Verwaltung",
    }
    try:
        _members = [
            m for m in (getattr(org, "staff_members", None) or [])
            if getattr(m, "is_active", True) and getattr(m, "deleted_at", None) is None
        ]
    except Exception:
        _members = []
    _members = sorted(_members, key=lambda m: ((m.last_name or "").lower(), (m.first_name or "").lower()))
    staff_rows = [
        {
            "name": m.full_name, "first_name": m.first_name, "last_name": m.last_name,
            "functions": list(m.functions or []),
            "function_labels": [_FN_LABELS.get(f, f) for f in (m.functions or [])],
            "qualification": m.primary_qualification,
            "qualification_date": _fmt(m.qualification_date),
            "weiterbildung_ue": m.weiterbildung_ue,
            "additional_qualifications": list(m.additional_qualifications or []),
            "training_history": list(m.training_history or []),
            "employment_date": _fmt(m.employment_date),
            "email": m.email, "phone": m.phone,
        }
        for m in _members
    ]

    def _staff_name(fn: str) -> str | None:
        return next((r["name"] for r in staff_rows if fn in r["functions"]), None)

    def _staff_qual(fn: str) -> str | None:
        return next((r["qualification"] for r in staff_rows if fn in r["functions"]), None)

    org_ctx = {
        "name": org.name,
        "logo_data_url": getattr(org, "logo_data_url", None),
        "legal_name": getattr(org, "legal_name", None),
        "rechtsform": getattr(org, "rechtsform", None),
        "ik": org.ik_number,
        "address_line": address_line,
        "street": org.street,
        "postal_code": org.postal_code,
        "city": org.city,
        "contact_line": contact_line,
        "phone": getattr(org, "phone", None),
        "website": getattr(org, "website", None),
        "leitung_label": leitung_label,
        # Funktionsträger: zuerst Org-Stammdaten/extra, sonst aus Personalstamm.
        "leitung_name": leitung_name_resolved or _staff_name("leitung"),
        "leitung_qualifikation": leitung_qualifikation_resolved or _staff_qual("leitung"),
        "leitung_mobil": _g("leitung_mobil"),
        "traeger_name": _g("traeger_name") or getattr(org, "manager_name", None),
        "manager_name": getattr(org, "manager_name", None),
        "stellv_leitung_name": _g("stellv_leitung_name") or _staff_name("stellv_leitung"),
        "stellv_leitung_qualifikation": _g("stellv_leitung_qualifikation") or _staff_qual("stellv_leitung"),
        "hygiene_beauftragter": _g("hygiene_beauftragter") or _staff_name("hygiene_beauftragter"),
        "qmb_name": _g("qmb_name") or _staff_name("qmb"),
        "verantwortliche_fachkraft": _staff_name("verantwortliche_fachkraft"),
        "staff": staff_rows,
        "dsb_name": getattr(org, "dsb_name", None),
        "dsb_contact": getattr(org, "dsb_contact", None),
        # Versorgungsprofil
        "versorgungsgebiet": _g("versorgungsgebiet"),
        "leistungsspektrum": _g("leistungsspektrum"),
        "pflegesoftware": _g("pflegesoftware"),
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
        # Lenkungsfelder (Default = leer/Platzhalter; werden aus dem DB-Doc gespeist)
        "status": None,
        "gueltig_ab": None,
        "gueltig_bis": None,
        "naechste_revision": None,
        "geprueft_am": None,
        "freigegeben_am": None,
    }
    # Lenkungsblock aus dem DB-Dokument speisen (Re-Render/Preview bestehender Docs)
    if doc is not None:
        doc_ctx["version"] = f"v{getattr(doc, 'version', 1)}.0"
        doc_ctx["status"] = getattr(doc, "status", None)
        doc_ctx["gueltig_ab"] = _fmt(getattr(doc, "valid_from", None))
        doc_ctx["gueltig_bis"] = _fmt(getattr(doc, "valid_until", None))
        doc_ctx["naechste_revision"] = _fmt(getattr(doc, "review_date", None))
        doc_ctx["geprueft_am"] = _fmt(getattr(doc, "reviewed_at", None))
        doc_ctx["freigegeben_am"] = _fmt(getattr(doc, "released_at", None))

    context = {
        "org": org_ctx, "doc": doc_ctx, "pruefteil": org.pruefteil,
        "variant": variant or _DEFAULT_VARIANT,
        **extra,
    }

    # ── Phase 2: KI-Abschnitte ──────────────────────────────────────────────
    if tdef.classification in ("HYBRID", "KI"):
        ki_ctx: dict[str, str] = {}

        # Org-Kontext für Prompt-Interpolation (flat dict). Leere Werte als ""
        # damit str.format_map keinen KeyError wirft und Prompts sauber bleiben.
        org_flat = {
            "org_name": org.name,
            "leitung_label": leitung_label,
            "pruefteil": org.pruefteil,
            "doc_title": tdef.title,
            "thema": extra.get("thema", ""),
            "rechtsform": getattr(org, "rechtsform", "") or "",
            "city": org.city or "",
            "dsb_name": getattr(org, "dsb_name", "") or "",
            "dsb_contact": getattr(org, "dsb_contact", "") or "",
            "qmb_name": (org_ctx.get("qmb_name") or "") if org_ctx.get("qmb_name") else "",
            "versorgungsgebiet": org_ctx.get("versorgungsgebiet") or "",
            "leistungsspektrum": org_ctx.get("leistungsspektrum") or "",
            "pflegesoftware": org_ctx.get("pflegesoftware") or "",
        }
        # extra-Felder auch durchreichen
        org_flat.update({k: v for k, v in extra.items() if isinstance(v, str)})

        # Vom Dienst eingetragene gelebte Prozesse als Anker für die KI
        # (verhindert erfundene Abläufe; die KI soll diese Angaben einarbeiten).
        _indiv = (extra.get("individuelle_prozesse") or "").strip()
        _indiv_suffix = (
            f"\n\nBerücksichtige die folgenden tatsächlich gelebten Abläufe/Festlegungen "
            f"des Dienstes und arbeite sie ein, ohne ihnen zu widersprechen oder darüber "
            f"hinausgehende Abläufe zu erfinden:\n„{_indiv}\""
            if _indiv else ""
        )

        if not skip_ki and ki_service.is_enabled():
            for section in tdef.ki_sections:
                key = section["key"]
                user_prompt = _render_user_prompt(section["prompt"], org_flat) + _indiv_suffix
                system_prompt = section.get("system")  # None → Default
                text = ki_service.generate_section(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                )
                ki_ctx[key] = ki_service.to_paragraphs_html(text)
        else:
            # KI deaktiviert → vollwertige statische Fallback-Inhalte einsetzen.
            # Das Dokument bleibt IMMER nutzbar (kein 503, kein leerer Platzhalter);
            # die Inhalte sind fachlich fundiert und nur noch anzupassen.
            for section in tdef.ki_sections:
                key = section["key"]
                ki_ctx[key] = _KI_FALLBACKS.get((tdef.id, key)) or (
                    "<p class='doc-meta__placeholder'>[Bitte hier ergänzen]</p>"
                )

        context["ki"] = ki_ctx

    return context


def _watermark_css(scale: float = 1.0) -> str:
    """Demo-Wasserzeichen-CSS, format-abhängig skaliert (A6/A3 brauchen andere Größe)."""
    size = max(12, round(48 * scale))
    text = "DEMO – NICHT ZUR VERWENDUNG" if scale >= 0.6 else "DEMO"
    return f"""
<style>
body::before {{
    content: "{text}";
    position: fixed;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%) rotate(-30deg);
    font-size: {size}px;
    color: rgba(180, 180, 180, 0.35);
    white-space: nowrap;
    pointer-events: none;
    z-index: 9999;
    font-family: Arial, sans-serif;
    font-weight: bold;
    letter-spacing: 4px;
}}
@page {{ background: white; }}
</style>
"""


def _safe_url_fetcher(url: str):
    """Custom ``url_fetcher`` für WeasyPrint (SSRF-Hardening, Issue be-sec-01).

    WeasyPrints Default-Fetcher folgt ALLEN URL-Schemata, die ``urllib`` kennt
    — auch ``http://``, ``https://`` und ``file:///etc/passwd``. Über einen
    präparierten Template-Pfad oder ein per Konfiguration eingeschleustes
    Logo könnte ein Angreifer interne URLs probieren (SSRF) oder lokale
    Dateien einlesen.

    Wir erlauben nur:

    * ``data:`` — base64-eingebettete Bilder/Fonts (z. B. das Org-Logo).
    * ``file://`` unterhalb von :data:`_TEMPLATES_DIR` — unsere eigenen
      Templates/Assets, die WeasyPrint via ``base_url`` lädt.

    Alles andere → :class:`PermissionError`, der WeasyPrint als
    "Ressource nicht ladbar" interpretiert (Fallback: leeres Bild). So
    bleibt die PDF-Generierung robust, ohne unkontrolliert Netzwerk-Verkehr
    auszulösen.
    """
    # Lazy-Import: WeasyPrint ist optional installiert/loadbar.
    from urllib.parse import unquote, urlparse

    from weasyprint.urls import default_url_fetcher  # type: ignore[import-not-found]

    parsed = urlparse(url)
    scheme = parsed.scheme.lower()

    if scheme == "data":
        # data:-URLs sind selbstenthalten — kein Netzwerk, kein FS-Zugriff.
        return default_url_fetcher(url)

    if scheme == "file":
        # Pfad auf den absoluten, aufgelösten Templates-Ordner einschränken.
        # `path` von file:// ist URL-encoded; daher unquote vor resolve().
        from pathlib import Path

        try:
            target = Path(unquote(parsed.path)).resolve()
            templates_root = _TEMPLATES_DIR.resolve()
        except (OSError, ValueError) as exc:
            raise PermissionError(
                f"file://-URL kann nicht aufgelöst werden: {url}"
            ) from exc
        try:
            target.relative_to(templates_root)
        except ValueError as exc:
            raise PermissionError(
                f"file://-Zugriff außerhalb des Templates-Ordners blockiert: {url}"
            ) from exc
        return default_url_fetcher(url)

    # Alles andere (http, https, ftp, gopher, …) → hart blocken.
    raise PermissionError(
        f"URL-Schema '{scheme or '<leer>'}' in PDF-Render nicht erlaubt: {url}"
    )


def build_html(tdef: TemplateDef, context: dict) -> str:
    """Rendert die Jinja2-Vorlage zu einem HTML-String."""
    return _env.get_template(tdef.template).render(**context)


def template_start_html(org, template_id: str) -> tuple[str, str] | None:
    """Befülltes Vorlagen-HTML als Editor-Startinhalt (Body-Fragment).

    Rendert die Vorlage mit den Org-Stammdaten, OHNE KI-Aufrufe (statische
    Fallback-Abschnitte). Der Drafts-Editor arbeitet auf Body-Fragmenten —
    die Style-Basis legt der Preview-/Render-Pfad wieder darüber.

    Returns (titel, body_html) oder None bei unbekanntem template_id.
    """
    tdef = get_template(template_id)
    if tdef is None:
        return None
    context = _build_context(org, tdef, extra=None, skip_ki=True)
    html = build_html(tdef, context)
    # Nur den Dokument-INHALT (<main>) — Briefkopf/Fusszeile sind Render-Chrome
    # und wuerden im Editor als kryptische Span-Suppe auftauchen (und beim
    # finalen Rendern doppelt entstehen). Fallback: Body, dann Roh-HTML.
    m = re.search(r"<main[^>]*>(.*)</main>", html, re.DOTALL | re.IGNORECASE)
    if m is None:
        m = re.search(r"<body[^>]*>(.*)</body>", html, re.DOTALL | re.IGNORECASE)
    body = (m.group(1) if m else html).strip()
    return tdef.title, body


def render_pdf(tdef: TemplateDef, context: dict, *, watermark: bool = False) -> bytes:
    """Rendert die Vorlage zu PDF-Bytes.

    WeasyPrint wird lazy importiert.
    watermark=True → Demo-Wasserzeichen im HTML + pypdf-Kopierschutz.
    """
    html = build_html(tdef, context)

    if watermark:
        variant = context.get("variant") or _DEFAULT_VARIANT
        wm_css = _watermark_css(getattr(variant, "wm_scale", 1.0))
        # Wasserzeichen-CSS direkt vor </head> oder als Präfix einfügen
        if "</head>" in html:
            html = html.replace("</head>", f"{wm_css}</head>", 1)
        else:
            html = wm_css + html

    try:
        from weasyprint import HTML  # lazy
    except OSError as exc:  # fehlende System-Libs
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="PDF-Engine nicht verfügbar (WeasyPrint-Systembibliotheken fehlen).",
        ) from exc

    pdf_bytes = HTML(
        string=html,
        base_url=str(_TEMPLATES_DIR),
        url_fetcher=_safe_url_fetcher,
    ).write_pdf()

    if watermark:
        pdf_bytes = _apply_copy_protection(pdf_bytes)

    return pdf_bytes


def _apply_copy_protection(pdf_bytes: bytes) -> bytes:
    """Sperrt Textextraktion/Kopieren via pypdf PdfWriter.encrypt.

    Drucken/Anzeigen bleiben erlaubt. Kein Passwort zum Öffnen.
    """
    import io
    import secrets

    from pypdf import PdfReader, PdfWriter
    from pypdf.constants import UserAccessPermissions

    reader = PdfReader(io.BytesIO(pdf_bytes))
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)

    # Erlaubt: Drucken (PRINT, PRINT_TO_REPRESENTATION), Anzeigen (R1, R2, R7, R8).
    # Gesperrt: EXTRACT, EXTRACT_TEXT_AND_GRAPHICS, MODIFY, ADD_OR_MODIFY, ASSEMBLE_DOC,
    #           FILL_FORM_FIELDS.
    allowed = (
        UserAccessPermissions.PRINT
        | UserAccessPermissions.PRINT_TO_REPRESENTATION
        | UserAccessPermissions.R1
        | UserAccessPermissions.R2
        | UserAccessPermissions.R7
        | UserAccessPermissions.R8
    )
    owner_pwd = secrets.token_urlsafe(32)
    writer.encrypt(
        user_password="",
        owner_password=owner_pwd,
        permissions_flag=allowed,
    )

    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def render_preview_page_count(tdef: TemplateDef, context: dict) -> int:
    """Gibt die Seitenanzahl des generierten PDFs zurück (ohne Wasserzeichen).

    Wird für GET /{doc_id}/preview genutzt.
    """
    pdf_bytes = render_pdf(tdef, context, watermark=False)
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz  # type: ignore[no-redef]
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    count = len(doc)
    doc.close()
    return count


def render_preview_page_png(
    tdef: TemplateDef, context: dict, page_index: int, *, dpi: int = 120
) -> bytes:
    """Rendert Seite ``page_index`` des generierten PDFs als PNG-Bytes.

    Das PDF wird MIT Wasserzeichen gerendert — das Wasserzeichen ist somit
    fest in das Bild eingebrannt (kein markierbarer Text, kein Download).

    Raises:
        HTTPException 404 — wenn ``page_index`` außerhalb des gültigen Bereichs.
    """
    pdf_bytes = render_pdf(tdef, context, watermark=True)
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz  # type: ignore[no-redef]

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        if page_index < 0 or page_index >= len(doc):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Seite {page_index} nicht vorhanden (Dokument hat {len(doc)} Seite(n)).",
            )
        page = doc[page_index]
        mat = fitz.Matrix(dpi / 72, dpi / 72)
        pix = page.get_pixmap(matrix=mat)
        return pix.tobytes("png")
    finally:
        doc.close()


def render_docx(tdef: TemplateDef, context: dict) -> bytes:
    """Rendert die Vorlage zu DOCX-Bytes via python-docx + htmldocx.

    Fügt oben einen Hinweis-Absatz ein. Robust gegen htmldocx-Fehler an
    einzelnen Tags (try/except).
    """
    import io

    from docx import Document as DocxDocument
    from htmldocx import HtmlToDocx

    html = build_html(tdef, context)

    doc = DocxDocument()

    # Hinweis-Absatz am Anfang
    hint = doc.add_paragraph()
    run = hint.add_run(
        f"[ENTWURF] {tdef.title} — fachlich/rechtlich zu prüfen"
    )
    run.bold = True
    # Trennlinie als Leerzeile
    doc.add_paragraph()

    # HTML → DOCX konvertieren (robust: bei Fehler Fallback auf Klartext)
    try:
        converter = HtmlToDocx()
        converter.add_html_to_document(html, doc)
    except Exception:
        # Fallback: rohen Text ohne Formatierung einfügen
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")
            text = soup.get_text(separator="\n")
            doc.add_paragraph(text)
        except Exception:
            doc.add_paragraph("[Inhalt konnte nicht konvertiert werden]")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _intake_notes_for_template(
    db: Session, org_id: int, assessment_id: int, template_id: str, pruefteil: str
) -> list[tuple[str, str]]:
    """„Eigener Weg/Beleg"-Freitexte der Bestandsaufnahme, die zu dieser Vorlage gehören
    (über das item_template_map). Liste von (item_code, freetext), dedupliziert."""
    from app.models.checklist import ChecklistItem
    from app.models.intake import IntakeQuestion, IntakeResponse
    from app.services.item_template_map import items_for_template

    codes = items_for_template(template_id, pruefteil)
    if not codes:
        return []
    rows = (
        db.query(ChecklistItem.item_code, IntakeResponse.freetext)
        .join(IntakeQuestion, IntakeQuestion.item_id == ChecklistItem.id)
        .join(IntakeResponse, IntakeResponse.question_id == IntakeQuestion.id)
        .filter(
            IntakeResponse.org_id == org_id,
            IntakeResponse.assessment_id == assessment_id,
            IntakeResponse.freetext.isnot(None),
            ChecklistItem.item_code.in_(codes),
        )
        .all()
    )
    out: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for code, ft in rows:
        ft = (ft or "").strip()
        if ft and (code, ft) not in seen:
            seen.add((code, ft))
            out.append((code, ft))
    return out


def generate_and_store(
    db: Session,
    *,
    org_id: int,
    template_id: str,
    actor_user_id: int,
    extra: dict | None = None,
    assessment_id: int | None = None,
    answer_id: int | None = None,
    overwrite: bool = False,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> Document:
    tdef = get_template(template_id)
    if tdef is None:
        raise HTTPException(status_code=404, detail="Vorlage nicht gefunden")

    # Dokumentengenerator braucht den Personalstamm (Funktionsträger-Ableitung in
    # _build_context) — daher explizit mit selectinload laden, nicht über den
    # generischen get_organization_by_id (der wäre eine Zweit-Query wert).
    org = get_organization_with_staff(db, org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")

    if not _template_for_pruefteil(tdef, org.pruefteil):
        raise HTTPException(
            status_code=422,
            detail="Diese Vorlage (ärztliche Behandlungspflege, Teil 1a) ist für "
            "ambulante Betreuungsdienste (Teil 1b) nicht vorgesehen.",
        )

    # ── #39: Schutz vor stillem Datenverlust beim Re-Generieren ───────────────
    # Bestehende Dokumente derselben Vorlage erfassen (nicht gelöscht/archiviert).
    # Ein bereits FREIGEGEBENES (oder in Prüfung / abgelaufenes) Dokument darf NICHT
    # still überschrieben werden. Default (overwrite=False) → 409 mit Hinweis auf den
    # Versions-Workflow. Mit overwrite=True wird stattdessen eine neue Version in der
    # bestehenden Dokumentgruppe erzeugt (Versionskette + Altversion bleiben erhalten).
    existing = (
        db.query(Document)
        .filter(
            Document.org_id == org_id,
            Document.generator_template_id == template_id,
            Document.deleted_at.is_(None),
            Document.status != "archiviert",
        )
        .order_by(Document.version.desc(), Document.id.desc())
        .all()
    )
    protected = next(
        (d for d in existing if d.status in ("freigegeben", "in_pruefung", "abgelaufen")),
        None,
    )
    version_parent: Document | None = None
    if protected is not None:
        if not overwrite:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Es existiert bereits ein {protected.status}es Dokument dieser "
                    f"Vorlage (v{protected.version}). Es wird nicht still überschrieben. "
                    "Erneut generieren mit overwrite=true legt eine neue Version an "
                    "(die bisherige bleibt erhalten)."
                ),
            )
        version_parent = protected

    # Stufe 2: erfasste „Eigener Weg/Beleg"-Angaben aus der Bestandsaufnahme automatisch
    # in den individuelle_prozesse-Block einspeisen → individualisiert den Dokumentinhalt
    # (erscheint verbatim im Dokument UND verankert die KI-Generierung).
    if assessment_id is not None:
        notes = _intake_notes_for_template(db, org_id, assessment_id, template_id, org.pruefteil)
        if notes:
            block = "Aus der Bestandsaufnahme (tatsächlich gelebte Abläufe / Belege):\n" + "\n".join(
                f"- {code}: {ft}" for code, ft in notes
            )
            extra = dict(extra or {})
            existing = (extra.get("individuelle_prozesse") or "").strip()
            extra["individuelle_prozesse"] = f"{existing}\n\n{block}".strip() if existing else block

    context = _build_context(org, tdef, extra)
    pdf_bytes = render_pdf(tdef, context)

    # Vorherige, noch NICHT freigegebene Entwürfe derselben Vorlage ersetzen,
    # statt beliebig viele zu stapeln. Freigegebene/eingereichte Dokumente bleiben
    # unangetastet (#39: vor diesen schützt der overwrite-Check oben; sie werden
    # höchstens als Eltern einer neuen Version verwendet, nie gelöscht).
    old_drafts = (
        db.query(Document)
        .filter(
            Document.org_id == org_id,
            Document.generator_template_id == template_id,
            Document.status == "entwurf",
            Document.deleted_at.is_(None),
        )
        .all()
    )
    for old in old_drafts:
        document_storage.delete(old.storage_key)
        old.deleted_at = datetime.utcnow()
    if old_drafts:
        db.flush()

    # Bei Versionierung (overwrite über eine freigegebene Vorgängerversion) die neue
    # Generierung als Folgeversion in derselben Gruppe anlegen.
    new_version = (version_parent.version + 1) if version_parent is not None else 1
    new_group_id = version_parent.document_group_id if version_parent is not None else None
    supersedes_id = version_parent.id if version_parent is not None else None

    # Quota prüfen (generierte PDFs zählen mit)
    _check_quota(db, org_id, new_size=len(pdf_bytes))

    # Dateinamen-Sanitizing: Slash/Backslash würden im ZIP einen Phantom-
    # Unterordner erzeugen (z. B. "Stammblatt / Notfalldatenblatt").
    _safe_title = tdef.title.replace(" ", "_").replace("/", "-").replace("\\", "-")
    filename = f"{_safe_title}_Entwurf.pdf"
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
        generator_template_id=template_id,
        generator_context=extra or {},
        slot_key=mappe_slots.slot_key_for_template(template_id),
        version=new_version,
        document_group_id=new_group_id,
        supersedes_id=supersedes_id,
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
