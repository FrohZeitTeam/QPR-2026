/**
 * Glossar-Texte für QPR-2026.
 * Wird von InfoTooltip-Instanzen im gesamten App verwendet.
 */

export const GLOSSARY: Record<string, string> = {
  QPR:
    "Qualitätsprüfungs-Richtlinien (QPR): Bundeseinheitliche Prüfgrundlage des Medizinischen Dienstes (MD) zur Bewertung der Pflege- und Betreuungsqualität in ambulanten und stationären Einrichtungen.",

  QB:
    "Qualitätsbereich (QB): Die Prüfkriterien sind in fünf Qualitätsbereiche (QB 1–5) gegliedert, z. B. QB 1 – Allgemeine und risikobezogene Aspekte oder QB 5 – Organisatorische Aspekte.",

  Pruefteil1a:
    "Prüfteil 1a umfasst die personenbezogenen Qualitätsaspekte für ambulante Pflegedienste (individuelle Pflege- und Betreuungsleistungen bei Pflegebedürftigen in der eigenen Häuslichkeit).",

  Pruefteil1b:
    "Prüfteil 1b umfasst die personenbezogenen Qualitätsaspekte für ambulante Betreuungsdienste (Alltagsbegleitung und Betreuungsleistungen nach § 36 SGB XI bei Menschen in der eigenen Häuslichkeit).",

  Ampelbewertung:
    "A/B/C/D-Bewertung: Die vier Bewertungsstufen der MD-Qualitätsprüfung. A = sehr gut, B = gut, C = auffällig, D = mangelhaft. Die Gesamtnote ergibt sich aus den Ergebnissen der einzelnen Qualitätsbereiche.",

  MDPruefung:
    "MD-Qualitätsprüfung: Regelmäßige Qualitätsprüfung durch den Medizinischen Dienst (MD) auf Basis der QPR. Die Ergebnisse werden veröffentlicht und fließen in die Pflegetransparenz ein.",

  Readiness:
    "Readiness-Check: Interne Vorbereitung auf die MD-Qualitätsprüfung. Sie beantworten alle Prüfkriterien selbst und erkennen so Lücken, bevor der Prüfer kommt.",
};

export function glossaryText(key: keyof typeof GLOSSARY): string {
  return GLOSSARY[key] ?? "";
}

/**
 * Fachbegriffe, die in Readiness-Fragen vorkommen und für Quereinsteiger ohne
 * Pflege-Ausbildung erklärt werden (Persona-Befund 10). Werden im Fragetext
 * erkannt und als Tooltip-Chip angeboten.
 */
export const FACHBEGRIFFE: { label: string; pattern: RegExp; text: string }[] = [
  { label: "Dekubitus", pattern: /dekubitus\w*/i, text: "Druckgeschwür: Hautschädigung durch anhaltenden Druck (v. a. bei Immobilität). Vorbeugung = Dekubitusprophylaxe (DNQP-Expertenstandard)." },
  { label: "Kontraktur", pattern: /kontraktur\w*/i, text: "Dauerhafte Versteifung/Verkürzung von Gelenken oder Muskeln durch Bewegungsmangel; Vorbeugung durch Bewegungsförderung." },
  { label: "PEG", pattern: /\bPEG\b/, text: "Perkutane endoskopische Gastrostomie: künstlicher Ernährungszugang durch die Bauchdecke in den Magen." },
  { label: "HKP", pattern: /\bHKP\b/, text: "Häusliche Krankenpflege: ärztlich verordnete Behandlungspflege zu Hause (§ 37 SGB V), z. B. Wundversorgung, Injektionen, Medikamentengabe." },
  { label: "AKI", pattern: /\bAKI\b/, text: "Außerklinische Intensivpflege: Versorgung beatmeter/tracheotomierter Menschen zu Hause oder in WGs (§ 37c SGB V)." },
  { label: "pHKP", pattern: /\bpHKP\b/, text: "Psychiatrische häusliche Krankenpflege: ärztlich verordnete Pflege bei psychischen Erkrankungen (HKP-Richtlinie Nr. 27a)." },
  { label: "KRINKO", pattern: /\bKRINKO\b/, text: "Kommission für Krankenhaushygiene und Infektionsprävention am RKI — ihre Empfehlungen sind der Hygiene-Maßstab." },
  { label: "FEM", pattern: /\bFEM\b|freiheitsentziehend\w*/i, text: "Freiheitsentziehende Maßnahmen (z. B. Bettgitter, Fixierung): nur mit richterlicher Genehmigung zulässig (§ 1831 BGB)." },
  { label: "CIRS", pattern: /\bCIRS\b/, text: "Critical Incident Reporting System: anonymes, sanktionsfreies Melden kritischer Ereignisse/Beinahe-Fehler zum Lernen aus Fehlern." },
  { label: "DNQP", pattern: /\bDNQP\b/, text: "Deutsches Netzwerk für Qualitätsentwicklung in der Pflege — gibt die verbindlichen Expertenstandards heraus (Sturz, Dekubitus, Schmerz …)." },
  { label: "Expertenstandard", pattern: /expertenstandard\w*/i, text: "Wissenschaftlich fundierte, verbindliche Handlungsempfehlung für ein Pflegethema (vom DNQP)." },
  { label: "Sturzprophylaxe", pattern: /sturzprophylaxe\w*/i, text: "Maßnahmen zur Vermeidung von Stürzen (DNQP-Expertenstandard)." },
  { label: "Behandlungspflege", pattern: /behandlungspflege\w*/i, text: "Medizinische Pflege auf ärztliche Verordnung (Verbände, Injektionen, Medikamente) — Teil der HKP." },
  { label: "Kontinenz", pattern: /kontinenz\w*|inkontinenz\w*/i, text: "Fähigkeit, Ausscheidung kontrolliert zu steuern; Förderung = Kontinenzförderung (DNQP-Expertenstandard)." },
  { label: "Vitalwerte", pattern: /vitalwert\w*|vitalparameter\w*/i, text: "Messwerte wie Blutdruck, Puls, Temperatur, Sauerstoffsättigung, Blutzucker." },
  { label: "Verordnung", pattern: /verordnungstreu\w*/i, text: "Verordnungstreue: Durchführung der Maßnahmen genau gemäß ärztlicher Verordnung." },
];

/** Liefert die in einem Text vorkommenden Fachbegriffe (für Tooltip-Chips). */
export function detectFachbegriffe(...texts: (string | null | undefined)[]): { label: string; text: string }[] {
  const hay = texts.filter(Boolean).join(" ");
  const seen = new Set<string>();
  const out: { label: string; text: string }[] = [];
  for (const f of FACHBEGRIFFE) {
    if (!seen.has(f.label) && f.pattern.test(hay)) {
      seen.add(f.label);
      out.push({ label: f.label, text: f.text });
    }
  }
  return out;
}
