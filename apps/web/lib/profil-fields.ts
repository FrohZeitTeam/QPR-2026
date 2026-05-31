/**
 * Profil-Wizard Feld-Katalog (Issue #251).
 *
 * Statisches Pendant zu apps/backend/atlas/scope/profil-vocabulary.yaml und
 * services/profil_wizard_service.PROFIL_FIELD_MAP. Wartung: bei jedem neuen
 * Feld hier UND im Backend ergänzen.
 *
 * feld_pfad ist gleichzeitig der Server-Key im PUT-Body.
 */

export type ProfilFeldTyp = "bool" | "int" | "enum" | "enum_array" | "string";

export interface ProfilFeldDef {
  /** Pfad-Notation (Server-Key), z.B. 'org.btm_behandlung'. */
  feld_pfad: string;
  typ: ProfilFeldTyp;
  /** Erlaubte Werte für enum / enum_array. */
  werte?: readonly string[];
  ui_label: string;
  ui_hilfe?: string;
  /** Wizard-Schritt 1..6. */
  schritt: 1 | 2 | 3 | 4 | 5 | 6;
  /**
   * Express-Modus (Issue #256): Felder mit express:true werden im Express-
   * Wizard für die Morgen-Pruefung gezeigt — kleinster Satz an Stammdaten,
   * der die Inferenz fuer Tier-A-Sanktionspflichten ausreichend praezisiert.
   */
  express?: boolean;
}

// ─── Schritt 1: Org-Basis ──────────────────────────────────────────────────

const RECHTSFORMEN = [
  "GmbH", "GbR", "Einzelunternehmen", "eG", "gAG", "gGmbH",
  "UG", "AG", "OHG", "KG", "Verein", "Stiftung", "alle",
] as const;

const BUNDESLAENDER = [
  "BW", "BY", "BE", "BB", "HB", "HH", "HE", "MV",
  "NI", "NW", "RP", "SL", "SN", "ST", "SH", "TH", "alle",
] as const;

const BRANCHEN = [
  "pflege-ambulant", "pflege-stationaer", "tagespflege",
  "kurzzeitpflege", "intensivpflege-ambulant", "hospiz",
  "betreutes-wohnen", "pflege-wg-§38a",
] as const;

const LEISTUNGEN = [
  "sgb-xi", "sgb-v-haeusliche-krankenpflege", "sgb-v-haushaltshilfe",
  "private-zahler", "entlastungsleistungen-§45b", "tagespflege-§41",
  "verhinderungspflege-§39", "kurzzeitpflege-§42",
] as const;

export const PROFIL_FIELDS: readonly ProfilFeldDef[] = [
  // Schritt 1: Org-Basis (Rechtsform / Bundesland / Größe)
  {
    feld_pfad: "rechtsform", typ: "enum", werte: RECHTSFORMEN, schritt: 1, express: true,
    ui_label: "Rechtsform Ihres Pflegedienstes",
    ui_hilfe: "Bei Trägerverbund: die Rechtsform der einzelnen Standort-Gesellschaft, nicht des Trägers",
  },
  {
    feld_pfad: "bundesland", typ: "enum_array", werte: BUNDESLAENDER, schritt: 1, express: true,
    ui_label: "In welchen Bundesländern haben Sie Standorte?",
    ui_hilfe: "Bei Trägerverbund alle Bundesländer angeben — Landesheim-, Brandschutz- und Hygiene-Verordnungen variieren",
  },
  {
    feld_pfad: "groesse.min_beschaeftigte", typ: "int", schritt: 1, express: true,
    ui_label: "Anzahl Beschäftigte gesamt",
    ui_hilfe: "Inkl. Honorarkräfte, Azubis, Minijobber, Praktikanten. Diese Zahl entscheidet z.B. ob Sicherheitsbeauftragte:r (ab 21) oder DSB (ab 20) Pflicht sind.",
  },
  {
    feld_pfad: "groesse.min_patienten", typ: "int", schritt: 1,
    ui_label: "Anzahl betreuter Klient:innen (Schnitt)",
    ui_hilfe: "Nur für Personalbemessungs-Pflichten relevant",
  },
  {
    feld_pfad: "org.standorte_anzahl", typ: "int", schritt: 1,
    ui_label: "Wie viele Standorte/Niederlassungen?",
    ui_hilfe: "Jeder Standort hat eigene Versorgungsvertrags-, IK-, Hygiene-Pflichten",
  },

  // Schritt 2: Leistungs-Mix
  {
    feld_pfad: "branche", typ: "enum_array", werte: BRANCHEN, schritt: 2, express: true,
    ui_label: "Welche Leistungs-Settings bieten Sie an?",
    ui_hilfe: "Mehrfachauswahl möglich — Dienst kann z.B. ambulante Pflege + Tagespflege parallel betreiben",
  },
  {
    feld_pfad: "leistung", typ: "enum_array", werte: LEISTUNGEN, schritt: 2, express: true,
    ui_label: "Welche Leistungen rechnen Sie ab?",
    ui_hilfe: "Mehrfachauswahl. Bestimmt Abrechnungs-, Versorgungsvertrags- und QM-Pflichten.",
  },

  // Schritt 3: Betrieblich (BtM / MP / Kfz / Software)
  {
    feld_pfad: "org.btm_behandlung", typ: "bool", schritt: 3, express: true,
    ui_label: "Versorgen Sie Patient:innen mit Betäubungsmitteln (BtM)?",
    ui_hilfe: "z.B. Morphin-Pumpe, Fentanyl-Pflaster — auch wenn das BtM beim Klienten bleibt",
  },
  {
    feld_pfad: "org.medizinprodukte_eigenbestand", typ: "bool", schritt: 3,
    ui_label: "Stellt der Dienst eigene Medizinprodukte (statt nur Sanitätshaus-Versorgung)?",
    ui_hilfe: "Beatmungsgeräte, Inhalatoren, eigene Pflegebetten/Lifter im Lager — nicht die Geräte des Klienten via Sani-Haus",
  },
  {
    feld_pfad: "org.dienst_kfz", typ: "bool", schritt: 3,
    ui_label: "Werden Dienst-Kfz im Außendienst eingesetzt?",
    ui_hilfe: "Pool-Kfz oder Mitarbeiter-Privat-Kfz mit dienstlicher Nutzung. Betrifft UVV-Fahrzeugprüfung, Versicherungs-Pflichten.",
  },
  {
    feld_pfad: "org.ausbildende_einrichtung", typ: "bool", schritt: 3,
    ui_label: "Bilden Sie Pflegekräfte aus (Pflegeschüler:innen)?",
    ui_hilfe: "JArbSchG, Praxisanleitung, PflBG-spezifische Pflichten kommen ins Spiel",
  },
  {
    feld_pfad: "org.auslandskraefte", typ: "bool", schritt: 3,
    ui_label: "Beschäftigen Sie ausländische Pflegekräfte mit Anerkennungsverfahren?",
    ui_hilfe: "Kräfte mit Defizitbescheid, im Anerkennungsverfahren, mit beruflicher Anerkennung aus dem EU/Drittland",
  },
  {
    feld_pfad: "org.pflegesoftware", typ: "string", schritt: 3,
    ui_label: "Welche Pflegesoftware nutzen Sie?",
    ui_hilfe: "Bestimmt DSGVO-Auftragsverarbeitungs-Pflichten, Stammdaten-Import-Möglichkeiten",
  },
  {
    feld_pfad: "org.cloud_pflegesoftware", typ: "bool", schritt: 3,
    ui_label: "Werden Pflegedaten in der Cloud verarbeitet?",
    ui_hilfe: "Cloud-Hosting durch Software-Anbieter oder eigenes Cloud-Setup → erhöhte TOM-Anforderungen DSGVO Art. 32",
  },

  // Schritt 4: Rollen (bestehende Benennungen)
  {
    feld_pfad: "org.bestehende_rollen.pdl", typ: "bool", schritt: 4,
    ui_label: "Haben Sie bereits eine PDL bestellt?",
  },
  {
    feld_pfad: "org.bestehende_rollen.stellv_pdl", typ: "bool", schritt: 4,
    ui_label: "Stellv. Pflegedienstleitung benannt?",
  },
  {
    feld_pfad: "org.bestehende_rollen.qmb", typ: "bool", schritt: 4,
    ui_label: "QM-Beauftragte:r benannt?",
  },
  {
    feld_pfad: "org.bestehende_rollen.dsb", typ: "bool", schritt: 4,
    ui_label: "Datenschutzbeauftragte:r (intern oder extern) benannt?",
  },
  {
    feld_pfad: "org.bestehende_rollen.hygienebeauftragte", typ: "bool", schritt: 4,
    ui_label: "Hygienebeauftragte:r benannt?",
  },
  {
    feld_pfad: "org.bestehende_rollen.sicherheitsbeauftragte", typ: "bool", schritt: 4,
    ui_label: "Sicherheitsbeauftragte:r (nach DGUV V1 §20, ab 21 MA) bestellt?",
  },
  {
    feld_pfad: "org.bestehende_rollen.brandschutzhelfer_anzahl", typ: "int", schritt: 4,
    ui_label: "Anzahl ausgebildete Brandschutzhelfer:innen",
  },
  {
    feld_pfad: "org.bestehende_rollen.betriebsarzt", typ: "bool", schritt: 4,
    ui_label: "Betriebsarzt bestellt (intern/extern/BGW-Unternehmermodell)?",
  },
  {
    feld_pfad: "org.bestehende_rollen.fasi", typ: "bool", schritt: 4,
    ui_label: "Fachkraft für Arbeitssicherheit (Sifa) bestellt?",
  },
  {
    feld_pfad: "org.bestehende_rollen.mp_beauftragte", typ: "bool", schritt: 4,
    ui_label: "Medizinprodukte-Beauftragte:r benannt (nur wenn eigener MP-Bestand)",
  },

  // Schritt 5: Anlass-Trigger (Personal / Räume / Spezialfälle)
  {
    feld_pfad: "org.beschaeftigte_unter_18", typ: "bool", schritt: 5,
    ui_label: "Beschäftigen Sie Azubis oder Mitarbeiter unter 18?",
    ui_hilfe: "Triggert JArbSchG-Pflichten (Arbeitszeitgrenzen, Untersuchungen)",
  },
  {
    feld_pfad: "org.schwangere_beschaeftigte", typ: "bool", schritt: 5,
    ui_label: "Aktuell schwangere oder stillende Beschäftigte?",
    ui_hilfe: "Triggert MuSchG-Gefährdungsbeurteilung (anlassbezogen) — kann jederzeit eintreten",
  },
  {
    feld_pfad: "org.schwerbehinderte_beschaeftigte", typ: "bool", schritt: 5,
    ui_label: "Schwerbehinderte Mitarbeitende beschäftigt?",
    ui_hilfe: "SGB IX BEM, Inklusionsbeauftragte:r ab 5% Quote / 5 Personen",
  },
  {
    feld_pfad: "org.tarifgebunden", typ: "bool", schritt: 5,
    ui_label: "Sind Sie an Tarifvertrag/kirchliches Arbeitsrecht gebunden?",
    ui_hilfe: "Wichtig für Tariftreue-Nachweis nach SGB XI §72 Abs. 3a",
  },
  {
    feld_pfad: "org.eigene_geschaeftsraeume", typ: "bool", schritt: 5,
    ui_label: "Haben Sie eigene Geschäftsräume (Büro/Stützpunkt)?",
    ui_hilfe: "Triggert ArbStättV-Pflichten (Beleuchtung, Sanitär, Brandschutz, Fluchtwege)",
  },
  {
    feld_pfad: "org.biostoffe_schutzstufe_3_4", typ: "bool", schritt: 5,
    ui_label: "Versorgen Sie aktuell Patient:innen mit Erregern Schutzstufe 3 oder 4?",
    ui_hilfe: "z.B. offene Tuberkulose. Triggert ArbMedVV Pflichtvorsorge (sonst nur Angebotsvorsorge)",
  },
  {
    feld_pfad: "org.alleinarbeit", typ: "bool", schritt: 5, express: true,
    ui_label: "Arbeiten Pflegekräfte alleine im Hausbesuch (kein 2-Personen-Standard)?",
    ui_hilfe: "Branchen-Default ja — triggert DGUV-Alleinarbeit-Maßnahmen",
  },
  {
    feld_pfad: "org.bargeldannahme", typ: "bool", schritt: 5,
    ui_label: "Nehmen Sie Bargeld von Klient:innen an (Treuhand-Kassen, Einkäufe)?",
    ui_hilfe: "Triggert GeldwG-Pflichten (selten, aber bei großen Trägern relevant)",
  },
  {
    feld_pfad: "org.eigene_lebensmittelabgabe", typ: "bool", schritt: 5,
    ui_label: "Wird im Dienst eigenes Essen zubereitet (Tagespflege, mobile Mahlzeiten)?",
    ui_hilfe: "Triggert LMHV/HACCP-Pflichten — meist Tagespflege",
  },
  {
    feld_pfad: "org.kfz_personenbefoerderung", typ: "bool", schritt: 5,
    ui_label: "Befördern Sie Klient:innen mit eigenen Fahrzeugen (Tagespflege-Fahrdienst)?",
    ui_hilfe: "Triggert P-Schein/Personenbeförderungs-Pflichten",
  },
  {
    feld_pfad: "org.handytelefonie_dienstlich", typ: "bool", schritt: 5,
    ui_label: "Werden Klient:innen-Informationen per Messenger / Mobiltelefon kommuniziert?",
    ui_hilfe: "DSGVO-Risiko bei privater Messenger-Nutzung (WhatsApp etc.) — eigene VVT-/TOM-Pflichten",
  },

  // Schritt 6 ist reiner Review-Schritt (keine eigenen Felder).
];

export const SCHRITT_TITEL: Record<1 | 2 | 3 | 4 | 5 | 6, string> = {
  1: "Organisation & Größe",
  2: "Leistungs-Mix",
  3: "Betrieb & IT",
  4: "Bestehende Rollen",
  5: "Anlass-Trigger",
  6: "Review & Inferenz starten",
};

export function fieldsForSchritt(schritt: 1 | 2 | 3 | 4 | 5 | 6): ProfilFeldDef[] {
  return PROFIL_FIELDS.filter((f) => f.schritt === schritt);
}

/**
 * Express-Modus (Issue #256): kleinster Satz Profil-Felder fuer die
 * Morgen-Pruefung — Inhaber soll in 5 Minuten genug Stammdaten setzen,
 * damit die Atlas-Inferenz Tier-A-Sanktionspflichten korrekt aufschluesselt.
 */
export const EXPRESS_FIELDS: readonly ProfilFeldDef[] = PROFIL_FIELDS.filter(
  (f) => f.express === true,
);
