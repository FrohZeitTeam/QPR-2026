"""Kuratiertes Mapping Atlas-Pflicht → Generator-Vorlagen (A7, Plan §3.2 Slice 0).

Bisher zeigte der Templates-Tab der Pflicht-Detail-View fast überall nur den
Stub ("Vorlagen werden gepflegt"), obwohl der Dokument-Generator 49 Vorlagen
mitbringt — die Verknüpfung fehlte (Atlas: mit_vorlage 1/335). Dieses Modul
schließt die Lücke produktseitig, ohne den read-only-Atlas anzufassen:

- ``GENERATOR_VORLAGEN``: Pflicht-ID → Generator-Template-Keys, deren Erzeugnis
  die Pflicht ganz oder teilweise belegt. Kuratiert mit Quellen-Check pro Paar
  (Gesetz/Art/Titel der Pflicht gegen Inhalt der Vorlage) — KEIN Auto-Matching.
- ``BESCHAFFUNG``: Pflichten, für die bewusst KEINE interne Vorlage angeboten
  wird: ``extern`` (Nachweis stammt zwingend von Dritten — ermächtigte Stelle,
  Behörde, Vertragspartner, Prüforganisation) oder ``nicht-sinnvoll``
  (Rechtsgrundlagen-/Prüfnorm-Wissen ohne eigenes vorzuhaltendes Dokument).
- Pflichten ohne Eintrag gelten als ``fehlt`` — ehrliche Lücke, Kandidat für
  den qm-research-Template-Drip (Plan §4.5).

Konsistenz wird in tests/test_atlas_template_map.py erzwungen: jeder Key muss
ein existierendes Generator-Template sein, jede Pflicht-ID im Atlas existieren,
und keine ID darf gleichzeitig Vorlagen UND eine Beschaffungs-Klassifikation
tragen.
"""
from __future__ import annotations

from typing import Literal

Beschaffung = Literal["extern", "nicht-sinnvoll"]

# ── Pflicht-ID → Generator-Template-Keys ────────────────────────────────────
# Reihenfolge je Pflicht = Anzeige-Reihenfolge (wichtigste Vorlage zuerst).
GENERATOR_VORLAGEN: dict[str, tuple[str, ...]] = {
    # — Hygiene —
    "ifsg-hygieneplan-§36": ("hygieneplan", "desinfektionsplan"),
    "mdqpr-1b-ifsg-35-hygieneplan-pflicht-fuer-ambulante-pflege-und-vergle": ("hygieneplan",),
    "mdqpr-hygiene-grundlage-ambulant": ("hygieneplan", "desinfektionsplan"),
    "hygiene-empfehlungen-rki-fachverband": ("hygieneplan",),
    "rki-haendehygiene-empfehlung": ("hygieneplan",),
    "mdqpr-1b-empfehlung-der-krinko-be-23-krinko-empfehlung-haendehygiene": ("hygieneplan",),
    "mdqpr-ifsg-23-krinko-empfehlungen-beim-rki-als-fachlicher-massstab": ("hygieneplan",),
    "mdqpr-ifsg-35-krinko-rki-empfehlungen-fachlicher-massstab-fuer-inh": ("hygieneplan",),
    "medizinprodukte-aufbereitung-empfehlung": ("verfahrensanweisung_sop", "desinfektionsplan"),
    "kuechenpflege-haccp-tagespflege": ("verfahrensanweisung_sop", "desinfektionsplan"),
    "tagespflege-lebensmittelhygiene-haccp": ("verfahrensanweisung_sop",),
    "ifsg-belehrung-§43": ("fortbildungsnachweis_register",),

    # — QM-System / PDCA —
    "internes-qm-system-113-sgbxi": ("qm_handbuch", "massnahmen_evaluierungsbogen"),
    "sgb-xi-§113": ("qm_handbuch", "massnahmen_evaluierungsbogen"),
    "abvp-qm-handbuch-vorlage": ("qm_handbuch",),
    "mdqpr-sgb-xi-112-pflicht-zur-durchfuehrung-von-qualitaetsmanagemen": ("qm_handbuch",),
    "mdqpr-1b-sgb-xi-112-qm-qualitaetssicherungs-pflicht-nach-112-abs-2-sa": ("qm_handbuch",),
    "mdqpr-1b-sgb-xi-113-verbindlichkeit-der-qm-qualitaetssicherungs-anfor": ("qm_handbuch",),
    "mdqpr-1b-sozialgesetzbuch-sgb-e-112-gesetzliche-pflicht-zu-qualitaets": ("qm_handbuch",),
    "mdqpr-mug-massstaebe-und-grundsaetze-mug-zur-qualitaet-nach-113-sg": ("qm_handbuch",),
    "mdqpr-sgb-xi-113-mug-sind-fuer-zugelassene-pflegeeinrichtungen-unm": ("qm_handbuch",),
    "mdqpr-1b-sozialgesetzbuch-sgb-e-113-verbindlichkeit-der-mug-unmittelb": ("qm_handbuch",),
    "bpa-musterverfahrensanweisungen-qm": ("verfahrensanweisung_sop",),
    # Direkte Quelle der Prueffrage QB5.1.3 ("Massnahmen zur Behebung identifizierter
    # Qualitaetsprobleme") — genau dafuer ist der Evaluierungsbogen gebaut; stand
    # vorher faelschlich auf nicht-sinnvoll (Audit 2026-06-12, BESCHAFFUNG #1).
    "mdqpr-1b-qualitaetspruefungs-rich-qpr-ambulante-pflege-teil-1a-anlage": ("massnahmen_evaluierungsbogen",),

    # — Gewaltschutz / Schutzkonzepte —
    "gewaltschutzkonzept-pflege": ("gewaltschutzkonzept", "meldeprotokoll_gewalt"),
    "gewaltschutzkonzept-bagfw": ("gewaltschutzkonzept", "meldeprotokoll_gewalt"),
    "mdqpr-sgb-xi-113b-bundeseinheitliche-empfehlungen-zur-foerderung-d": ("gewaltschutzkonzept",),
    "mdqpr-1b-bundeseinheitliche-empfe-bundeseinheitliche-empfehlungen-zur": ("gewaltschutzkonzept",),
    "kinderpflege-schutzkonzept-kinderschutz": ("gewaltschutzkonzept",),

    # — Datenschutz —
    "dsgvo-tom-art32": ("datenschutzkonzept",),
    "dsgvo-vvt-art30": ("datenschutzkonzept",),
    "dsgvo-art-33": ("datenschutzkonzept",),
    "dsgvo-meldung-datenpanne-art33": ("datenschutzkonzept",),
    # Art. 9: Rechtsgrundlage ist Art. 9 II lit. h + VVT-Eintrag — die Pflicht sagt
    # ausdruecklich "Einwilligung verlangen ist i. d. R. falsch". Das Einwilligungs-
    # dokument waere hier genau das falsche Dokument (Audit 2026-06-12, #1).
    "dsgvo-art9-einwilligung-gesundheitsdaten": ("datenschutzkonzept",),
    "schweigepflichtsentbindung-dokumentiert": ("einwilligungsdokument",),
    # § 630e = Aufklaerung vor MASSNAHMEN — das Risiko-Beratungsprotokoll deckt den
    # Kern; das Einwilligungsdokument betrifft nur Datenverarbeitung (Zweitplatz).
    "bgb-§630e-aufklaerung-einwilligung": ("beratungsprotokoll_risiken", "einwilligungsdokument"),
    "aufbewahrung-personalakte": ("datenschutzkonzept",),
    # GoBD-Verfahrensdoku beschreibt DV-Verfahren (steuerlich) — SOP, kein DS-Konzept.
    "gobd-aufbewahrung-pflegedoku": ("verfahrensanweisung_sop",),
    "pflegedoku-aufbewahrung-nach-ende": ("datenschutzkonzept",),

    # — Verträge / Klientenrechte —
    "pflegevertrag-mit-klienten": ("leistungsvertrag",),
    "mdqpr-sgb-xi-120-pflegevertrag-bei-haeuslicher-pflege-gesonderte-b": ("leistungsvertrag",),
    "kostenvoranschlag-vor-leistungserbringung": ("leistungsvertrag",),
    "mug-ambulant-bargeldverwaltung-klient": ("verfahrensanweisung_sop",),
    "mug-ambulant-schluesselverwaltung-klient": ("verfahrensanweisung_sop",),
    "pflichten-pflege-charta-aufnahme": ("aufnahmebogen",),

    # — Beschwerde / AGG —
    "beschwerdemanagement-konzept-verband": ("verfahrensanweisung_sop", "beschwerdeformular"),
    "agg-beschwerdestelle-§13": ("beschwerdeformular",),
    "rolle-agg-beschwerdestelle-§13": ("beschwerdeformular",),

    # — Notfall / Erreichbarkeit —
    "notfallkonzept-stromausfall-pandemie": ("notfallplan",),
    # Pflicht verlangt den INDIVIDUELLEN Plan je Beatmungspatient → aki_risikoplan zuerst.
    "beatmung-notfallplan-stromausfall": ("aki_risikoplan", "notfallplan"),
    "erreichbarkeit-24-7": ("notfallplan",),

    # — Pflegeprozess / Doku (klinische Blanko-Vorlagen) —
    "sis-strukturmodell-einsatz": ("pflegeanamnese", "pflegeplanung"),
    "pflegedokumentation-vollstaendigkeit": ("pflegeplanung", "leistungsnachweis"),
    # ABSICHT: gemischtes 1a/1b-Paar — pflegeplanung ist 1a-only, betreuungsverlaufs-
    # dokumentation 1b-only; der Pruefteil-Filter zeigt jeder Org genau ihre Haelfte.
    # NICHT "vereinheitlichen", sonst sieht eine Seite gar nichts mehr.
    "mdqpr-sgb-xi-36-pflegerische-betreuungsmassnahmen-als-inhalt-der-p": ("pflegeplanung", "betreuungsverlaufsdokumentation"),
    "mdqpr-1b-sgb-xi-36-36-abs-2-satz-3-nr-2-sgb-xi-legaldefinition-der-pf": ("betreuungsplanung_1b", "betreuungsverlaufsdokumentation"),
    "mdqpr-1b-mug-mug-ambulant-teil-1b-betreuungsdienste-3-1-3-erfassen-vo": ("betreuungsplanung_1b",),
    "verhinderungspflege-abrechnung-39": ("leistungsnachweis",),
    "pflegerische-leistungserbringung-leistungskomplexe": ("leistungsnachweis",),

    # — Expertenstandards (Anwendung + passende Doku-Vorlage) —
    "sgb-xi-§113a": ("leitlinien_nutzungsnachweis",),
    "mdqpr-sgb-xi-113a-gotcha-negativ-befund-113a-sgb-xi-expertenstanda": ("leitlinien_nutzungsnachweis",),
    # 1b-Pflicht → 1b-faehiges Template! leitlinien_nutzungsnachweis ist 1a-only und
    # wuerde fuer die Zielgruppe weggefiltert = leere Anzeige (Audit 2026-06-12, #3).
    "mdqpr-1b-dnqp-aktueller-stand-des-wissens-expertenstandards-empfehlun": ("betreuungsplanung_1b",),
    "mdqpr-dnqp-expertenstandard-erhaltung-und-foerderung-der-mobilitae": ("leitlinien_nutzungsnachweis",),
    "expertenstandard-sturzprophylaxe-dnqp": ("risikoassessment_bogen", "sturzprotokoll", "leitlinien_nutzungsnachweis"),
    "expertenstandard-dekubitusprophylaxe-dnqp": ("risikoassessment_bogen", "hautbefund_verlaufsbogen", "leitlinien_nutzungsnachweis"),
    "expertenstandard-schmerzmanagement-dnqp": ("schmerzprotokoll", "leitlinien_nutzungsnachweis"),
    # Atlas-Duplikat-Pflichten (gleicher Standard, zwei IDs) bekommen identische
    # Template-Sets — sonst wirken sie im UI unterschiedlich "gut versorgt".
    "dnqp-expertenstandard-schmerz-akut": ("schmerzprotokoll", "leitlinien_nutzungsnachweis"),
    "dnqp-expertenstandard-schmerz-chronisch": ("schmerzprotokoll", "leitlinien_nutzungsnachweis"),
    "expertenstandard-ernaehrungsmanagement-dnqp": ("risikoassessment_bogen", "leitlinien_nutzungsnachweis"),
    "expertenstandard-ernaehrung": ("risikoassessment_bogen", "leitlinien_nutzungsnachweis"),
    "expertenstandard-chronische-wunden-dnqp": ("wunddokumentation", "leitlinien_nutzungsnachweis"),
    "expertenstandard-wunde": ("wunddokumentation", "leitlinien_nutzungsnachweis"),
    "expertenstandard-mobilitaet": ("leitlinien_nutzungsnachweis",),
    "expertenstandard-erhaltung-mobilitaet-dnqp": ("leitlinien_nutzungsnachweis",),
    "expertenstandard-kontinenz": ("leitlinien_nutzungsnachweis",),
    "expertenstandard-kontinenzfoerderung-dnqp": ("leitlinien_nutzungsnachweis",),
    "expertenstandard-beziehungsgestaltung-demenz": ("leitlinien_nutzungsnachweis",),
    "expertenstandard-beziehungsgestaltung-demenz-dnqp": ("leitlinien_nutzungsnachweis",),
    # Pflichtkern = Ueberleitungs-/Schnittstellen-KONZEPT (wie Schwester-Pflicht
    # kurzzeitpflege-uebergangsmanagement) → SOP zuerst, Nutzungsnachweis dahinter.
    "expertenstandard-entlassungsmanagement-dnqp": ("verfahrensanweisung_sop", "leitlinien_nutzungsnachweis"),

    # — FEM / Grundrechte —
    "freiheitsentziehende-massnahmen-fem": ("fem_dokumentation", "verfahrensanweisung_sop"),
    "mdqpr-bgb-1831-freiheitsentziehende-massnahmen-genehmigungspflicht": ("fem_dokumentation",),

    # — Arzneimittel / BtM —
    "arzneimittel-richten-stellen": ("verfahrensanweisung_sop", "medikamentenplan"),
    # BtM verlangt Bestands-/Restmengenfuehrung (Zugang/Abgang/Verbleib) — der
    # Medikamentenplan (nur Gabe-Abzeichnung) allein waere Schein-Compliance
    # (Audit 2026-06-12, #5-8). Bestandsblatt zuerst, Plan als Ergaenzung.
    "btm-dokumentation-haeuslich": ("btm_bestandsblatt", "medikamentenplan"),
    "btm-dokumentation-laufend": ("btm_bestandsblatt", "medikamentenplan"),
    "btmvv-aufbewahrung-dokumentation": ("btm_bestandsblatt", "medikamentenplan"),
    "btmvv-§14-nachweisfuehrung-ambulant": ("btm_bestandsblatt", "medikamentenplan"),

    # — Arzt-Kommunikation / HKP —
    "mdqpr-sgb-v-7-zusammenarbeit-pflegedienst-verordnender-arzt-berich": ("arzt_kommunikationsblatt", "hkp_kommunikationslog"),
    "mdqpr-haeusliche-krankenpflege-5a-persoenlicher-arzt-patienten-kon": ("hkp_kommunikationslog",),
    "mdqpr-sgb-v-zusammenarbeit-kontaktaufnahme-mit-weiteren-an-der-ver": ("arzt_kommunikationsblatt",),
    "mdqpr-1b-qpr-qpr-teil-1b-verortung-des-items-qb2-1-zusammenarbeit-mit": ("angehoerigen_kommunikationsprotokoll",),
    # "durch GEEIGNETE Pflegekraefte" = Eignungs-/Qualifikationsnachweis zuerst;
    # der Leistungsnachweis belegt nur die Durchfuehrung.
    "mdqpr-sgb-v-37-37-abs-1-satz-1-sgb-v-haeusliche-krankenpflege-durc": ("qualifikationsmatrix", "behandlungspflege_leistungsnachweis"),
    # Pflichtkern lt. YAML: pHKP-Behandlungsplan (HKP-RL Nr. 27a) → Aufnahmedoku zuerst.
    "mdqpr-sgb-v-92-haeusliche-krankenpflege-richtlinie-hkp-rl-des-g-ba": ("phkp_aufnahmedokumentation", "behandlungspflege_leistungsnachweis", "leitlinien_checkliste_hkp"),

    # — Angehörige / Anleitung —
    "mdqpr-haeusliche-krankenpflege-4-einbeziehung-und-anleitung-releva": ("anleitungsplan_angehoerige", "angehoerigen_kommunikationsprotokoll"),
    "mdqpr-sgb-xi-45-gesetzliche-anspruchsgrundlage-der-anleitung-schul": ("anleitungsplan_angehoerige",),
    "mdqpr-1b-sgb-xi-8-8-abs-2-sgb-xi-gemeinsame-verantwortung-einbeziehun": ("angehoerigen_kommunikationsprotokoll",),

    # — AKI / pHKP —
    "mdqpr-aki-rl-g-ba-ausserklinische-intensivpflege-richtlinie-aki-rl": ("aki_aufnahmedokumentation", "aki_risikoplan"),
    # Kernnachweis der 1:1-Versorgung ist die lueckenlose Besetzung (Dienstplan)
    # plus Qualifikation; der Risikoplan deckt nur den Notfallkonzept-Teil.
    "digab-empfehlung-1-zu-1-aki": ("dienst_tourenplan", "qualifikationsmatrix", "aki_risikoplan"),
    "mdqpr-richtlinie-ueber-die-vero-hkp-richtlinie-nr-27a-psychiatrisc": ("phkp_aufnahmedokumentation", "phkp_krisenplan"),
    "mdqpr-rahmenvertrag-75-5-bundeseinheitliche-rahmenempfehlung-zur-p": ("phkp_aufnahmedokumentation", "fallbesprechungsprotokoll_phkp"),
    # Kernleistung lt. Pflicht = Krisenbewaeltigung → Krisenplan an Position 1.
    "mdqpr-sgb-v-4-hkp-richtlinie-leistungsverzeichnis-nr-27a-psychiatr": ("phkp_krisenplan", "phkp_aufnahmedokumentation"),
    "mdqpr-sgb-v-3-aerztliche-verordnung-der-phkp-inkl-behandlungsplan": ("phkp_aufnahmedokumentation",),

    # — Personal / Fortbildung / Rollen-Dokumente —
    "pflichtfortbildung-fachkraefte": ("fortbildungsplan", "fortbildungsnachweis_register"),
    "rolle-pdl-fortbildung": ("fortbildungsplan",),
    "dguv-v1-unterweisung-jaehrlich": ("fortbildungsnachweis_register",),
    "sgb-xi-§71-pdl-qualifikation-bestellung": ("stellenbeschreibung", "organigramm"),
    "pdl-stellvertretung-dauerhaft": ("stellenbeschreibung",),
    "rolle-pdl-stellvertretung": ("stellenbeschreibung",),
    "sgb-xi-§71-pdl-vertretung": ("stellenbeschreibung",),
    "rolle-pdl-anwesenheit": ("dienst_tourenplan",),
    "mdqpr-1b-sgb-xi-71-staendige-verantwortung-einer-ausgebildeten-pflege": ("organigramm", "dienst_tourenplan"),
    "mdqpr-sgb-xi-71-staendige-verantwortung-einer-ausgebildeten-pflege": ("organigramm", "dienst_tourenplan"),
    "pflbg-vorbehaltene-taetigkeiten-§4": ("qualifikationsmatrix",),
    "rolle-pflegefachkraft-vorbehaltene-taetigkeiten-§4-pflbg": ("qualifikationsmatrix",),
    # Pflicht = schriftliche Regelungen fuer NOTFAELLE → Notfall-/Eskalationsplan
    # zuerst; qualifikationsmatrix war themenfremd (Audit 2026-06-12, #15).
    "mdqpr-rahmenvertrag-75-10-schriftliche-regelungen-fuer-den-umgang": ("notfallplan", "verfahrensanweisung_sop"),

    # — Arbeitsschutz-SOPs (intern dokumentierbar) —
    "gefstoffv-verzeichnis-betriebsanweisung": ("verfahrensanweisung_sop",),
    "trba-250-nsv-protokoll": ("verfahrensanweisung_sop", "cirs_meldebogen"),
    "sgbix-bem-§167": ("verfahrensanweisung_sop",),
    "hinschg-interne-meldestelle": ("verfahrensanweisung_sop",),
    "eau-arbeitgeber-abruf-sgb-iv-109": ("verfahrensanweisung_sop",),
    "kurzzeitpflege-uebergangsmanagement": ("verfahrensanweisung_sop",),

    # — Meldewege (interne SOP, Meldung selbst geht an Behörde) —
    "ifsg-meldepflicht-§6": ("verfahrensanweisung_sop",),
    "ifsg-meldepflicht-§§6-8": ("verfahrensanweisung_sop",),
    "ifsg-meldepflichten-pflege": ("verfahrensanweisung_sop",),
    "ifsg-meldung-vorfall": ("verfahrensanweisung_sop",),

    # — Compliance / Abrechnung —
    "abrechnungsbetrug-strafrecht": ("risikomanagement_konzept", "verfahrensanweisung_sop"),

    # — Tagespflege / Betreuung 1b —
    # Tagespflege laeuft als Pruefteil 1a — die frueheren ONLY_1B-Templates wurden
    # fuer genau diese Orgs weggefiltert (leere Anzeige) und waren zudem § 36 statt
    # § 43b (Audit 2026-06-12, #4). SOP = Aktivierungskonzept, Nachweis = Tagesdoku.
    "tagespflege-bewegungs-und-beschaeftigungsangebot": ("verfahrensanweisung_sop", "leistungsnachweis"),
    "mdqpr-1b-sgb-xi-2-2-sgb-xi-selbstbestimmung-wuensche-zur-gestaltung-d": ("betreuungsplanung_1b",),
    "mdqpr-sgb-xi-2-2-sgb-xi-selbstbestimmung-wuensche-zur-gestaltung-d": ("pflegeplanung",),
    "mdqpr-1b-sgb-xi-11-wertgrundlage-humane-aktivierende-pflege-selbstbes": ("betreuungsplanung_1b",),
    "mdqpr-sgb-xi-11-qualitaetsgrundsatz-humane-und-aktivierende-pflege": ("pflegeplanung",),

    # — Personalbemessung —
    # Verbandsempfehlung nennt ein vorzuhaltendes Konzept → als SOP dokumentierbar;
    # stand vorher inkonsistent auf nicht-sinnvoll ("kein Dokument noetig").
    "dgsmp-pebem-personalbemessung": ("verfahrensanweisung_sop",),
}

# ── Pflichten ohne interne Vorlage: extern beschaffen oder kein Dokument ─────
BESCHAFFUNG: dict[str, Beschaffung] = {
    # Externe Prüf-/Sachverständigen-Nachweise
    "betrsichv-pruefung-arbeitsmittel": "extern",
    "dguv-v3-pruefung-ortsfest": "extern",
    "dguv-v3-pruefung-ortsveraenderlich": "extern",
    "rolle-pruefungspflicht-elektrik-dguv-v3": "extern",
    "dguv-v70-uvv-fahrzeugpruefung-jaehrlich": "extern",
    "brandschutz-feuerloescher-pruefung": "extern",
    "mpbetreibv-stk-mtk-§11": "extern",

    # Extern auszustellende Ausbildungen/Qualifikationen (vgl. A6-Sperre)
    "dguv-v1-erste-hilfe-organisation": "extern",
    "dguv-v1-ersthelfer-fortbildung-2j": "extern",
    "dguv-v1-ersthelfer-quote": "extern",
    "dguv-v1-ersthelfer-§26": "extern",
    "erste-hilfe-ausbildung-periodisch": "extern",
    "rolle-ersthelfer-quote-dguv-v1-§26": "extern",
    "asr-a22-brandschutzhelfer-ausbildung": "extern",
    "dguv-i-205-023-brandschutzhelfer-quote": "extern",
    "rolle-brandschutzhelfer-asr-a2-2": "extern",
    "icw-wundexperten-zertifikat": "extern",
    "kinderkrankenpflege-fachweiterbildung-paediatrie": "extern",
    "bhk-standards-kinderintensivpflege": "extern",
    "sapv-team-strukturqualitaet": "extern",
    "aki-leitende-pflegefachkraft-qualifikation": "extern",
    "aki-24-7-pflegefachkraft-praesenz": "extern",
    "hospiz-ambulant-koordinator-foerderung": "extern",
    "palliativ-versorgung-aapv-sapv-dgp": "extern",

    # Personen-Nachweise Dritter (Zeugnisse, Behörden, Impfungen)
    "masernschutz-nachweis-pflege": "extern",
    # Kammer-/Behoerden-Nachweise: Mitgliedsbescheinigung, Punkte-Zertifikate,
    # Meldebestaetigungen stellt die Kammer aus — ein interner Fortbildungsplan
    # belegt nichts davon (Audit 2026-06-12, #9-11).
    "pflegekammer-mitgliedschaft-fortbildung-rlp": "extern",
    "berufsordnung-pflege-kammer": "extern",
    # Traegerakte = Fuehrungszeugnis, Unbedenklichkeits-/Bonitaetsbescheinigungen
    # (alles Dritte); ein Organigramm suggeriert nur Erledigung.
    "rolle-inhaber-traegerverantwortung": "extern",
    # § 37.3-Nachweis ist der bundeseinheitliche GKV-SV-Beratungsbogen — ein
    # internes Protokoll akzeptieren Kasse/MD nicht (Audit 2026-06-12, #2).
    "pflegeberatung-37-3-sgbxi": "extern",
    "erweitertes-fuehrungszeugnis-§72a": "extern",
    "fuehrungszeugnis-einsicht": "extern",
    "ausland-pflegekraefte-anerkennungsverfahren": "extern",
    "ausland-pflegekraefte-sprachnachweis-b2": "extern",
    "ausland-pflegekraefte-aufenthalt-arbeitserlaubnis": "extern",
    "pflbg-berufsbezeichnung-erlaubnis": "extern",

    # Betriebsärztliche/arbeitsmedizinische Leistungen
    "arbmedvv-pflichtvorsorge-pflege": "extern",
    "arbmedvv-vorsorge-pflicht-hepatitis-b": "extern",
    "dguv-i-215-410-bildschirmarbeit-sehtest": "extern",
    "dguv-i-250-010-eignungsuntersuchung-fahren": "extern",
    "dguv-i-250-014-hep-b-impfangebot": "extern",
    "dguv-v2-betriebsaerztliche-betreuung": "extern",

    # Behörden-/Kassen-/Vertragsvorgänge
    "bgw-anmeldung-gruendung": "extern",
    "dguv-arbeitsunfall-anzeige-3tage": "extern",
    "dguv-bk-verdachtsanzeige": "extern",
    "medizinprodukt-vorkommnis": "extern",
    "mpbetreibv-vorkommnis-meldung-bfarm": "extern",
    "ik-nummer-beantragen": "extern",
    "ik-stelle-aenderungsmeldung": "extern",
    "versorgungsvertrag-72-sgbxi": "extern",
    "sgbv-rahmenempfehlung-§132a": "extern",
    "aki-versorgungsvertrag-132l": "extern",
    "aki-uebergangsfrist-rezertifizierung-2026": "extern",
    "mdqpr-sgb-v-132l-versorgungsvertraege-aki-vertragliche-qualifikati": "extern",
    "mdqpr-sgb-v-132a-132a-abs-4-sgb-v-versorgungsvertraege-ueber-haeus": "extern",
    "mdqpr-rahmenvertrag-75-132a-rahmenempfehlungen-nach-132a-abs-1-sgb": "extern",
    "mdqpr-rahmenvertrag-75-132l-vertragliche-qualitaets-qualifikations": "extern",
    "mdqpr-rahmenvertrag-75-9-rahmenempfehlung-nach-132l-abs-1-sgb-v-9": "extern",
    "mdqpr-rahmenvertrag-75-75-landesrahmenvertrag-konkrete-ausgestaltu": "extern",
    "mdqpr-1b-rahmenvertrag-75-75-sozialversicherungspflichtiges-in-der-re": "extern",
    "entlastungsbetrag-45b-anbieteranerkennung": "extern",
    "haftungsversicherung-betriebshaftpflicht-pflege": "extern",
    "tariftreue-nachweis-72-sgbxi": "extern",
    "pflegemindestlohn-pflegekommission": "extern",
    "bundespflegestatistik-meldepflicht": "extern",
    "sgb-xi-§72-strukturmeldung": "extern",
    "muschg-mitteilung-aufsicht-§27": "extern",
    "heimaufsicht-bei-pflege-wg": "extern",
    "ti-anbindung-ambulanter-pflegedienst": "extern",
    "epa-ti-anbindung-zugriff-ambulante-pflege": "extern",
    "bfsg-barrierefreiheit-digitale-dienste": "extern",
    "abrechnung-302-sgbv-datentraegeraustausch": "extern",
    "wtg-wg-anzeigepflicht": "extern",
    "wtg-regulaerer-dienst-nicht-erfasst": "nicht-sinnvoll",
    "wtg-wg-anbieterverantwortet-bb": "extern",
    "wtg-wg-anbieterverantwortet-be": "extern",
    "wtg-wg-anbieterverantwortet-bw": "extern",
    "wtg-wg-anbieterverantwortet-by": "extern",
    "wtg-wg-anbieterverantwortet-hb": "extern",
    "wtg-wg-anbieterverantwortet-he": "extern",
    "wtg-wg-anbieterverantwortet-hh": "extern",
    "wtg-wg-anbieterverantwortet-mv": "extern",
    "wtg-wg-anbieterverantwortet-ni": "extern",
    "wtg-wg-anbieterverantwortet-nw": "extern",
    "wtg-wg-anbieterverantwortet-rp": "extern",
    "wtg-wg-anbieterverantwortet-sh": "extern",
    "wtg-wg-anbieterverantwortet-sl": "extern",
    "wtg-wg-anbieterverantwortet-sn": "extern",
    "wtg-wg-anbieterverantwortet-st": "extern",
    "wtg-wg-anbieterverantwortet-th": "extern",
    "vf-verantwortliche-fachkraft-75-bb": "extern",
    "vf-verantwortliche-fachkraft-75-be": "extern",
    "vf-verantwortliche-fachkraft-75-bw": "extern",
    "vf-verantwortliche-fachkraft-75-by": "extern",
    "vf-verantwortliche-fachkraft-75-hb": "extern",
    "vf-verantwortliche-fachkraft-75-he": "extern",
    "vf-verantwortliche-fachkraft-75-hh": "extern",
    "vf-verantwortliche-fachkraft-75-mv": "extern",
    "vf-verantwortliche-fachkraft-75-ni": "extern",
    "vf-verantwortliche-fachkraft-75-nw": "extern",
    "vf-verantwortliche-fachkraft-75-rp": "extern",
    "vf-verantwortliche-fachkraft-75-sh": "extern",
    "vf-verantwortliche-fachkraft-75-sl": "extern",
    "vf-verantwortliche-fachkraft-75-sn": "extern",
    "vf-verantwortliche-fachkraft-75-st": "extern",
    "vf-verantwortliche-fachkraft-75-th": "extern",

    # Rechtsgrundlagen-/Prüfnorm-Wissen ohne eigenes vorzuhaltendes Dokument
    "qpr-mdk-pruefung-anlasslos": "nicht-sinnvoll",
    "indikatorenerhebung-stationaer-nicht": "nicht-sinnvoll",
    "mdqpr-sgb-xi-114-sanktionskette-der-md-qualitaetspruefung": "nicht-sinnvoll",
    "mdqpr-sgb-xi-114a-pruefauftrag-grundlage-des-md-114a-abs-7-sgb-xi": "nicht-sinnvoll",
    "mdqpr-sgb-xi-115-sanktionskette-bei-festgestellten-qualitaetsmaeng": "nicht-sinnvoll",
    "mdqpr-1b-sgb-xi-114-pruef-und-sanktionsnorm-qualitaetspruefung-durch": "nicht-sinnvoll",
    "mdqpr-1b-sgb-xi-115-versorgungsvertrags-baseline-und-sanktionsnorm-du": "nicht-sinnvoll",
    "mdqpr-1b-sgb-xi-112a-112a-sgb-xi-statutarische-grundlage-des-qpr-teil": "nicht-sinnvoll",
    "mdqpr-sgb-v-275b-275b-sgb-v-qualitaets-und-abrechnungspruefung-der": "nicht-sinnvoll",
    "mdqpr-sgb-v-37c-statutarische-grundlage-des-aki-anspruchs-und-verw": "nicht-sinnvoll",
    "mdqpr-1b-sgb-xi-72-zulassungs-versorgungsvertrags-kette-baseline-kein": "nicht-sinnvoll",
    "mdqpr-sgb-xi-72-versorgungsvertrags-baseline-gewaehr-fuer-eine-lei": "nicht-sinnvoll",
    "mdqpr-sgb-xi-75-versorgungsvertrags-baseline-landesrahmenvertrag-i": "nicht-sinnvoll",
    "mdqpr-sgb-xi-14-definitionsgrundlage-der-relevanten-verhaltensweis": "nicht-sinnvoll",
    "mdqpr-sgb-xi-17-begutachtungs-richtlinie-bri-sgb-xi-modul-3-verhal": "nicht-sinnvoll",
    "mdqpr-sgb-xi-begutachtungs-richtlinie-bri-modul-3-definition-der-r": "nicht-sinnvoll",
    "mdqpr-1b-bgb-323c-reale-handlungs-backstops-bei-tatsaechlicher-gefaeh": "nicht-sinnvoll",
    "mdqpr-bgb-323c-straf-zivilrechtliche-backstops-bei-tatsaechlicher": "nicht-sinnvoll",
    "mdqpr-1b-sozialgesetzbuch-sgb-e-11-pflicht-zu-pflege-nach-allgemein-a": "nicht-sinnvoll",
    "mdqpr-sgb-xi-37-37-abs-3-3a-sgb-xi-beratungsbesuch-verwandt-aber-n": "nicht-sinnvoll",
    "mdqpr-sgb-v-33-33-sgb-v-hilfsmittel-versorgungsanspruch-inkl-ausbi": "nicht-sinnvoll",
    "ethik-kodex-icn-dbfk": "nicht-sinnvoll",
    "mdqpr-qpr-qpr-richtlinie-teil-1a-pruefbogen-a-qualitaetsaspekt-2-6": "nicht-sinnvoll",
    # Negativ-Befund (§ 23 IfSG ambulant nicht einschlaegig) — wie die
    # §114/§115-Geschwister reines Rechtsgrundlagen-Wissen; ein Hygieneplan-
    # Template suggerierte Handlungsbedarf, den die Pflicht gerade verneint.
    "mdqpr-1b-ifsg-23-infektionshygiene-nach-stand-der-medizinischen-wisse": "nicht-sinnvoll",
}


def generator_template_ids_for(pflicht_id: str) -> tuple[str, ...]:
    """Generator-Template-Keys, deren Erzeugnis diese Pflicht (mit) belegt."""
    return GENERATOR_VORLAGEN.get(pflicht_id, ())


def beschaffung_for(pflicht_id: str) -> Beschaffung | None:
    """``extern`` / ``nicht-sinnvoll`` / None (None = Vorlage vorhanden oder Lücke)."""
    return BESCHAFFUNG.get(pflicht_id)


def coverage_stats(atlas_pflicht_ids: set[str]) -> dict[str, int]:
    """Kennzahlen fürs Monitoring: wie viele Pflichten sind abgedeckt/klassifiziert."""
    mit_vorlage = sum(1 for p in atlas_pflicht_ids if p in GENERATOR_VORLAGEN)
    extern = sum(1 for p in atlas_pflicht_ids if BESCHAFFUNG.get(p) == "extern")
    nicht_sinnvoll = sum(
        1 for p in atlas_pflicht_ids if BESCHAFFUNG.get(p) == "nicht-sinnvoll"
    )
    return {
        "mit_generator_vorlage": mit_vorlage,
        "extern": extern,
        "nicht_sinnvoll": nicht_sinnvoll,
        "fehlt": len(atlas_pflicht_ids) - mit_vorlage - extern - nicht_sinnvoll,
    }
