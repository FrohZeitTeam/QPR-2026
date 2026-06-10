"""Anforderungs-Checklisten je Dokument/Slot (MD-Prüfkriterien).

Pro Mappen-Slot eine Liste konkreter, abhakbarer Prüfkriterien — der Maßstab,
ob ein Dokument den Ansprüchen des Medizinischen Dienstes genügt. Doppelter Zweck:
  1. Self-Check für EIGENE hochgeladene Dokumente ("erfüllt mein Hygieneplan
     die Anforderungen?").
  2. Audit-Maßstab für UNSERE generierten Vorlagen.

Jedes Kriterium:
  text : prüfbare Aussage (Stichwort).
  pn   : True = nur per Praxisnachweis (echte Betriebs-/Patientendaten) erfüllbar;
         eine generierte Blanko-/Konzeptvorlage kann es NICHT abdecken — der
         Dienst muss es aus dem laufenden Betrieb beibringen.
  norm : optionaler Gesetzes-/Normbezug.

Katalog ist eine In-Code-Konstante (analog mappe_slots), keyed nach slot_key.
"""

from __future__ import annotations


def _c(text: str, *, pn: bool = False, norm: str | None = None,
       only: tuple[str, ...] | None = None) -> dict:
    """only=("1a",)/("1b",) beschränkt das Kriterium auf einen Prüfteil
    (None = beide). Betreuungsdienste (1b) erbringen keine ärztlich-pflegerischen
    Leistungen → klinische/HKP-Kriterien sind 1a-spezifisch."""
    return {"text": text, "pn": pn, "norm": norm, "only": only}


# Allgemeine Lenkungs-Kriterien, die für (fast) jedes Dokument gelten.
_LENKUNG = [
    _c("Version, Erstell-/Freigabedatum und Geltungsbereich sind angegeben"),
    _c("Durch die Leitung geprüft und freigegeben (Datum/Unterschrift)"),
    _c("Nächstes Revisionsdatum gesetzt (i. d. R. ≤ 3 Jahre)"),
]

REQUIREMENTS: dict[str, list[dict]] = {
    # ── QB1 ──────────────────────────────────────────────────────────────────
    "qb1.aufnahmebogen": [
        _c("Vollständige Stammdaten der versorgten Person erfassbar"),
        _c("Diagnosen, Risiken, Hilfsmittel und Versorgungsbedarf abgefragt"),
        _c("Hausarzt-/Notfallkontakte und gesetzliche Vertretung erfasst"),
        _c("Wünsche/Gewohnheiten/Präferenzen dokumentierbar", norm="QB1.1"),
        _c("Einverständnis/Unterschrift der versorgten Person vorgesehen"),
        _c("Bei realer Aufnahme vollständig ausgefüllt", pn=True),
    ],
    "qb1.stammblatt": [
        _c("Notfall-Kerndaten kompakt (Diagnosen, Allergien, Medikation, Kontakte)"),
        _c("Ärztliche Kontakte und Notfallnummern enthalten"),
        _c("Patientenverfügung/Vorsorgevollmacht vermerkt", norm="§ 1827/1820 BGB"),
        _c("Aktualität: letztes Aktualisierungsdatum sichtbar"),
        _c("Je versorgter Person ausgefüllt und am Einsatzort verfügbar", pn=True),
    ],
    "qb1.einwilligung": [
        _c("Rechtsgrundlage korrekt: Versorgung = Art. 9 Abs. 2 lit. h DSGVO i. V. m. §§ 67 ff. SGB X", norm="Art. 9 DSGVO / SGB X"),
        _c("Schweigepflichtentbindung für Informationsweitergabe enthalten", norm="§ 203 StGB"),
        _c("Widerrufsrecht ausgewiesen", norm="Art. 7 Abs. 3 DSGVO"),
        _c("Unterschrift der versorgten Person/Vertretung mit Datum", pn=True),
        _c("Aktuell gültig (nicht widerrufen)", pn=True),
    ],
    "qb1.anamnese": [
        _c("Pflege-/Betreuungsanamnese strukturiert (Bedarf, Ressourcen)"),
        _c("Biographie/Lebensgewohnheiten und Präferenzen erfasst", norm="QB1.1"),
        _c("Diagnosen, Medikation und Hilfsmittel berücksichtigt", only=("1a",)),
        _c("Tagesstruktur, soziale Kontakte und Alltagskompetenzen erfasst", norm="QB1.4", only=("1b",)),
        _c("Je versorgter Person ausgefüllt und datiert", pn=True),
    ],
    "qb1.risikoassessment": [
        _c("Validierte Instrumente: Sturz (STRATIFY/Morse), Dekubitus (Braden/Norton), Ernährung (MNA/MUST), Schmerz (NRS/BESD)", norm="QB1.2", only=("1a",)),
        _c("Risiken erkannt: Sturz, Selbst-/Fremdgefährdung, Destabilisierung der Selbstständigkeit, Ernährung/Flüssigkeit", norm="QB1.2", only=("1b",)),
        _c("Score/Ergebnis je Risiko dokumentierbar mit Datum"),
        _c("Abgeleitete Maßnahmen je Risiko vorgesehen", norm="QB1.2"),
        _c("Pro versorgter Person erhoben und bei Veränderung aktualisiert", pn=True),
    ],
    "qb1.sturzprotokoll": [
        _c("Ereignisdaten (Zeit/Ort/Hergang/Verletzung) erfassbar"),
        _c("Sofortmaßnahmen + Information an Arzt/Angehörige dokumentierbar"),
        _c("Ursachenanalyse und abgeleitete Prävention", norm="QB1.2"),
        _c("Tatsächliche Vorfälle dokumentiert und ausgewertet", pn=True),
    ],
    # ── QB2 ──────────────────────────────────────────────────────────────────
    "qb2.leistungsvertrag": [
        _c("Vertragsparteien, Leistungsumfang und Vergütung geregelt", norm="§ 120/§ 72 SGB XI"),
        _c("Kündigung, Haftung/Datenschutz und Anlagen enthalten"),
        _c("Leistungsinhalte HKP § 37 SGB V berücksichtigt", norm="§ 37 SGB V", only=("1a",)),
        _c("Betreuungs-/Pflegesachleistungen § 36 SGB XI (kein § 45b — bei 1b ausgeschlossen)", norm="§ 36 SGB XI", only=("1b",)),
        _c("Konkrete Vergütungssätze/Leistungsinhalte eingetragen", pn=True),
        _c("Von der versorgten Person unterzeichnet", pn=True),
    ],
    "qb2.leistungsnachweis": [
        _c("Tagesgenaues Raster zum Abzeichnen vereinbarter Leistungen"),
        _c("Handzeichen/Unterschrift je Leistung vorgesehen"),
        _c("Übereinstimmung mit Leistungsvertrag/Verordnung", norm="QB2"),
        _c("Real geführt und abgezeichnet je Person/Monat", pn=True),
    ],
    "qb2.pflegeplanung": [
        _c("Strukturierte Planung (PESR: Problem/Ressource–Ziel–Maßnahme–Evaluation)"),
        _c("Risiken aus dem Assessment fließen in Maßnahmen ein", norm="QB1.2"),
        _c("Beteiligung der versorgten Person/Bezugsperson dokumentierbar", norm="QB1.4"),
        _c("Regelmäßige Aktualisierung/Evaluation mit Datum", norm="QB1.4"),
        _c("Individuell je versorgter Person erstellt und gepflegt", pn=True),
    ],
    # 1b-Planung: Betreuungsplanung statt klinischer Pflegeplanung (§ 36 SGB XI).
    "qb1.betreuungsplanung": [
        _c("Individuelle Betreuungsziele und Maßnahmen festgelegt", norm="QB1.4"),
        _c("Tagesstruktur/Alltagsgestaltung und soziale Teilhabe abgebildet", norm="QB1.4"),
        _c("Beteiligung der versorgten Person/Bezugsperson dokumentierbar", norm="QB1.4"),
        _c("Regelmäßige Aktualisierung/Evaluation mit Datum", norm="QB1.4"),
        _c("Individuell je versorgter Person erstellt und gepflegt", pn=True),
    ],
    # ── QB3 (nur 1a) ─────────────────────────────────────────────────────────
    "qb3.medikamentenplan": [
        _c("Medikament/Wirkstoff, Dosierung, Einnahmezeiten, verordnender Arzt"),
        _c("Gabe-Abzeichnung mit Handzeichen", norm="QB3.1 (Maßnahmen-Schema)"),
        _c("Unverträglichkeiten/UAW mit Arztmeldung dokumentierbar"),
        _c("Hinweis Vier-Augen-Prinzip + sichere Aufbewahrung", norm="QB3.1 (4-Augen)"),
        _c("Aktuelle ärztliche Verordnung liegt jeder Gabe zugrunde", pn=True),
    ],
    "qb3.wunddokumentation": [
        _c("Wundlokalisation/-art, Größe (L×B×T), Wundgrund/-rand/Exsudat"),
        _c("Verlaufstabelle mit Datum/Befund/Maßnahme/Handzeichen", norm="QB3 / 3.1.28 chron. Wunde"),
        _c("Arztinformation bei Stagnation/Verschlechterung vorgesehen", norm="QB3 (Arztkommunikation)"),
        _c("DNQP-Expertenstandard chronische Wunden berücksichtigt", norm="DNQP"),
        _c("Reale Wundverläufe lückenlos dokumentiert", pn=True),
    ],
    "qb3.schmerzprotokoll": [
        _c("Assessment-Instrument (NRS/VRS/BESD) und Verlauf", norm="QB3.1 (Schmerz)"),
        _c("Maßnahmen (medikamentös/nicht-med.) + Wirksamkeit dokumentierbar"),
        _c("Arztinformation bei unzureichender Wirkung", norm="QB3 (Arztkommunikation)"),
        _c("Real je Person geführt", pn=True),
    ],
    "qb3.vitalwertprotokoll": [
        _c("Messwerte (RR, Puls, Temp, BZ, Gewicht) mit Datum/Handzeichen"),
        _c("Insulinschema/Zielbereiche + Abweichungs-/Arztmeldung", norm="QB3 / 3.1.5 Blutzucker"),
        _c("Hinweis Gerätekalibrierung", norm="QB3 (Geräte)"),
        _c("Verordnungskonform real geführt", pn=True),
    ],
    "qb3.behandlungspflege_nachweis": [
        _c("HKP-Leistungen mit Datum/Abzeichnung erfassbar", norm="§ 37 SGB V / HKP-RL"),
        _c("Bezug auf ärztliche Verordnung", norm="QB3 (Verordnungsbezug)"),
        _c("Monatsabschluss/Übersicht vorgesehen"),
        _c("Real abgezeichnet je Person/Monat", pn=True),
    ],
    "qb3.arztkommunikation": [
        _c("Kommunikationsprotokoll Pflege↔Arzt mit Datum/Inhalt", norm="QB3 (Arztkommunikation)"),
        _c("Verordnungsbezug und Rückmeldung dokumentierbar"),
        _c("Real geführte Kommunikation belegt", pn=True),
    ],
    "qb3.aerztl_verordnungen": [
        _c("Aktuelle ärztliche Verordnungen je Maßnahme vorhanden", pn=True, norm="QB3 (Verordnungsbezug)"),
        _c("Vor Leistungserbringung gültig und archiviert", pn=True),
    ],
    # ── QB4 ──────────────────────────────────────────────────────────────────
    "qb4.gewaltschutzkonzept": [
        _c("Leitbild + Null-Toleranz, Bezug FEM/§ 1831 BGB", norm="§ 1831 BGB"),
        _c("Meldekette inkl. § 47 Abs. 3 SGB XI und externer Stellen", norm="§ 47 SGB XI / §§ 223 StGB"),
        _c("Abschnitt sexuelle Übergriffe/Machtmissbrauch", norm="QB4.2"),
        _c("Aufarbeitung/Nachsorge nach Vorfällen"),
        _c("Ansprechpartner-Verzeichnis (intern/extern)", norm="QB4.2"),
        _c("Schulung mit Frequenz + Nachweis", pn=True),
    ],
    "qb4.fem_dokumentation": [
        _c("Rechtsgrundlage je FEM (richterl. Beschluss/Einwilligung)", norm="§ 1831 BGB"),
        _c("Art/Beginn/Ende und anordnende Person erfasst"),
        _c("Pflicht-Alternativenprüfung (geringstmögliche Einschränkung)", norm="QB4.2"),
        _c("Regelmäßige Überprüfung dokumentiert", norm="QB4.2"),
        _c("Reale FEM mit gültiger Rechtsgrundlage belegt", pn=True),
    ],
    "qb4.meldeprotokoll_gewalt": [
        _c("Verdacht/Sachverhalt, betroffene/meldende Person erfassbar"),
        _c("Interne + externe Meldung (Polizei/Betreuungsgericht/Aufsicht)", norm="§ 47 SGB XI"),
        _c("Eingeleitete Maßnahmen dokumentierbar", norm="QB4.2"),
        _c("Reale Verdachtsfälle dokumentiert und gemeldet", pn=True),
    ],
    "qb4.angehoerigen_protokoll": [
        _c("Gesprächs-/Beratungsprotokoll mit Datum/Inhalt", norm="QB4.1"),
        _c("Anleitungsnachweis für pflegende Angehörige"),
        _c("Real geführte Gespräche belegt", pn=True),
    ],
    "qb4.schulung_gewaltpraevention": [
        _c("Teilnehmerlisten Gewaltprävention mit Datum/Unterschrift", pn=True, norm="QB4.2"),
        _c("Regelmäßige Wiederholung nachgewiesen", pn=True),
    ],
    # ── QB5 ──────────────────────────────────────────────────────────────────
    "qb5.qm_handbuch": [
        _c("Leitbild + Organisationsbeschreibung (Träger, Versorgungsgebiet, Leistungen)"),
        _c("Bezug §§ 112/113/114 SGB XI und QPR 2026", norm="§§ 112–114 SGB XI"),
        _c("QB-Struktur; QB3 bei 1b ausgeblendet"),
        _c("Managementbewertung/KVP (PDCA) enthalten"),
        _c("QMB benannt; aktuelles Revisionsdatum", pn=True),
    ],
    "qb5.audit_protokolle": [
        _c("Interne Audits/Qualitätszirkel mit Datum/Teilnehmern", pn=True, norm="QB5.1"),
        _c("Abgeleitete Maßnahmen mit Follow-up", pn=True, norm="QB5.1"),
    ],
    "qb5.fortbildungsplan": [
        _c("Pflicht-Fortbildungsthemen inkl. DNQP-Expertenstandards (alle 8)", norm="DNQP/§ 113 SGB XI", only=("1a",)),
        _c("Pflicht-Fortbildungsthemen (Erste Hilfe, Hygiene, Gewaltschutz/Deeskalation, Datenschutz, Umgang mit Demenz)", norm="§ 113 SGB XI", only=("1b",)),
        _c("Bezug § 71 Abs. 3 SGB XI; jährliche Fortbildung", norm="§ 71 Abs. 3 SGB XI"),
        _c("Planungsjahr + Termine eingetragen", pn=True),
    ],
    "qb5.fortbildungsnachweise": [
        _c("Teilnehmerregister (Datum/Thema/Referent/Dauer/Unterschrift)", norm="QB5.3"),
        _c("Tatsächlich durchgeführte Fortbildungen belegt", pn=True),
    ],
    "qb5.personalakten_quali": [
        _c("Qualifikationsnachweise/Zeugnisse je Mitarbeitende:r", pn=True, norm="QB5.3"),
        _c("Vollständig und aktuell in der Personalakte", pn=True),
    ],
    "qb5.einarbeitungskonzept": [
        _c("Phasen (Tag 1/Woche 1/Monat 1–3) + Themen-Checkliste", norm="QB5.3"),
        _c("Mentor:in und Abschlussgespräch vorgesehen"),
        _c("Real durchlaufene Einarbeitungen belegt", pn=True),
    ],
    "qb5.qualifikationsmatrix": [
        _c("Qualifikationen/Pflichtnachweise je Rolle; § 71/§ 53b SGB XI", norm="§ 71 Abs. 3 / § 53b SGB XI"),
        _c("Betreuungskräfte: 173 UE (nicht 160)", norm="§ 53b-RL 2022"),
        _c("Tatsächliche Mitarbeitende eingetragen", pn=True),
    ],
    "qb5.stellenbeschreibung": [
        _c("Stelle/Rolle, Aufgaben, Kompetenzen, Vertretung"),
        _c("Leitungsqualifikation korrekt: § 71 Abs. 3 SGB XI (460 UE, 2 J. in 8 J.)", norm="§ 71 Abs. 3 SGB XI"),
        _c("Vom Stelleninhaber unterzeichnet", pn=True),
    ],
    "qb5.organigramm": [
        _c("Aufbauorganisation (Träger/GF, Leitung, Fach-/Betreuungskräfte)"),
        _c("Vertretungsregelung und Kooperationspartner", norm="QB5.3"),
        _c("Echte Namen/Funktionen/Stellenzahlen eingetragen", pn=True),
    ],
    "qb5.bestellung_leitung": [
        _c("Schriftliche Bestellung der verantwortlichen Pflegefachkraft", pn=True, norm="§ 71 SGB XI"),
        _c("Qualifikationsnachweis beigefügt", pn=True),
    ],
    "qb5.bestellungen_beauftragte": [
        _c("Schriftliche Bestellung/Benennung der Beauftragten-Rollen "
           "(z. B. QMB, Hygienebeauftragte, DSB, MP-Sicherheit, BtM, Gefahrstoffe)",
           norm="§ 113 SGB XI / § 35 IfSG / Art. 37 DSGVO / § 6 MPBetreibV"),
        _c("Rolle, übertragene Aufgaben und Rechtsgrundlage in der Urkunde benannt", norm="QB5.3"),
        _c("Unterschriften von Leitung und bestellter Person", pn=True),
        _c("Qualifikationsnachweis der bestellten Person in der Personalakte", pn=True),
    ],
    "qb5.vertretungsregelung": [
        _c("Geregelte Vertretung der Leitung bei Abwesenheit", pn=True, norm="QB5.3"),
    ],
    "qb5.hygieneplan": [
        _c("Händehygiene WHO-5-Momente; PSA; Aufbereitung", norm="§ 36 IfSG / KRINKO"),
        _c("Hygienebeauftragte/r benannt", pn=True, norm="QB5.2"),
        _c("Einrichtungsspezifische Mittel/Intervalle ergänzt", pn=True),
        _c("Aktuell + Revisionsdatum"),
    ],
    "qb5.desinfektionsplan": [
        _c("Was/Wann/Womit/Wer je Bereich (Hände/Flächen/Instrumente)"),
        _c("Konkrete Mittel + Konzentration + Einwirkzeit eingetragen", pn=True),
        _c("Bei 1b: chirurg. Händedesinfektion entfällt"),
    ],
    "qb5.hygiene_begehung": [
        _c("Begehungs-/Kontrollprotokolle mit Datum/Befund", pn=True, norm="QB5.2"),
        _c("Abgeleitete Maßnahmen nachverfolgt", pn=True),
    ],
    "qb5.dienst_tourenplan": [
        _c("Qualifikationsgerechte Besetzung erkennbar", norm="QB5.3"),
        _c("Vertretung bei Ausfall geregelt", norm="QB5.3"),
        _c("Reale Pläne mit Namen/Touren/Zeiten", pn=True),
    ],
    "qb5.beschwerdemanagement": [
        _c("Erfassung, Bearbeitung, Rückmeldung geregelt", norm="QB5.1"),
        _c("Analyse/aggregierte Auswertung für QM"),
        _c("Bezug § 112 SGB XI", norm="§ 112 SGB XI"),
        _c("Reale Beschwerden erfasst und ausgewertet", pn=True),
    ],
    "qb5.risikomanagement_konzept": [
        _c("Ziele (Patientensicherheit primär), CIRS, RM-Prozess"),
        _c("Normbasis §§ 112/113 SGB XI + DNQP", norm="§§ 112/113 SGB XI"),
        _c("Einrichtungsspezifische Risiken/Kennzahlen ergänzt", pn=True),
    ],
    "qb5.cirs": [
        _c("Anonymer Meldebogen (Ereignis, Faktoren, Vorschlag), Sanktionsfreiheit"),
        _c("QM-Auswertung vorgesehen", norm="QB5.1"),
        _c("Reale Meldungen + Auswertung belegt", pn=True),
    ],
    "qb5.datenschutzkonzept": [
        _c("Grundsätze Art. 5 DSGVO + SGB X §§ 67 ff. (vorrangig)", norm="Art. 5 DSGVO / SGB X"),
        _c("Betroffenenrechte + Verfahren/Ansprechpartner"),
        _c("Datenpannen-Management (Art. 33/34, 72-h-Frist)", norm="Art. 33/34 DSGVO"),
        _c("VVT + TOM einrichtungsspezifisch (inkl. Pflegesoftware)", pn=True),
        _c("DSB benannt", pn=True, norm="Art. 37 DSGVO"),
    ],
    "qb5.notfallplan": [
        _c("Sofortmaßnahmen, Eskalationsstufen, Notfallnummern", norm="QB1.3"),
        _c("Mobilnummer Leitung/Stellvertretung + nächstes Krankenhaus", pn=True),
        _c("Aktuell + Revisionsdatum"),
    ],
    "qb5.verfahrensanweisung_sop": [
        _c("Zweck/Rechtsgrundlage, Vorgehen, Verantwortlichkeiten"),
        _c("Themenspezifische Schritte (z. B. 5-R, Asepsis) statt generisch"),
        _c("Gelebter Prozess des Dienstes abgebildet", pn=True),
    ],
}


def _filter_pruefteil(items: list[dict], pruefteil: str | None) -> list[dict]:
    """Filtert Kriterien nach Prüfteil; ohne Angabe (Audit-Sicht) bleiben alle."""
    if pruefteil is None:
        return items
    return [c for c in items if not c.get("only") or pruefteil in c["only"]]


def requirements_for_slot(slot_key: str | None, pruefteil: str | None = None) -> list[dict]:
    """Anforderungs-Checkliste eines Slots. Prüfteil-bewusst: 1a-spezifische
    (klinische/HKP-)Kriterien werden 1b ausgeblendet und umgekehrt. Leere Liste,
    wenn unbekannt."""
    if not slot_key:
        return []
    items = list(REQUIREMENTS.get(slot_key, []))
    return _filter_pruefteil(items, pruefteil)


def requirements_for_template(template_id: str | None, pruefteil: str | None = None):
    """Anforderungen über die Template→Slot-Zuordnung (für generierte Dokumente)."""
    if not template_id:
        return []
    from app.services import mappe_slots
    slot_key = mappe_slots.slot_key_for_template(template_id)
    return requirements_for_slot(slot_key, pruefteil)
