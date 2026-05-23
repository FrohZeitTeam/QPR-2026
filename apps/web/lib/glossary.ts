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
