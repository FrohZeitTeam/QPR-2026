/**
 * Rollen-Definitionen für das Atlas-Cockpit-Rollen-Filter (Issue #261).
 *
 * Die Werte (Keys) spiegeln EXAKT die `pflicht.verantwortlich`-Werte aus den
 * Atlas-YAMLs unter apps/backend/atlas/pflichten/ — wer hier umbenennt, bricht
 * den Filter still. Stand 2026-05-31 sind das genau 10 distinct Werte:
 *
 *   alle-mitarbeitende, betriebsarzt, datenschutzbeauftragte, ersthelfer,
 *   fachkraft-arbeitssicherheit, hygienebeauftragte, inhaber, pdl, qmb,
 *   sicherheitsbeauftragte
 *
 * Labels sind UI-Strings (Kurzform, damit Chips kompakt bleiben).
 *
 * Spezialwert `alle-mitarbeitende`: matcht JEDEN Rollen-Chip. Eine Pflicht,
 * die alle Mitarbeitenden betrifft, soll niemals durch einen Rollen-Filter
 * verschwinden — siehe matchesRollenFilter().
 */

export type RolleKey =
  | "inhaber"
  | "qmb"
  | "pdl"
  | "datenschutzbeauftragte"
  | "hygienebeauftragte"
  | "sicherheitsbeauftragte"
  | "ersthelfer"
  | "betriebsarzt"
  | "fachkraft-arbeitssicherheit"
  | "alle-mitarbeitende";

/** Anzeige-Label pro Rolle (Chip-Text + Tooltip-Subjekt). */
export const ROLLE_LABELS: Record<RolleKey, string> = {
  inhaber: "Inhaber",
  qmb: "QMB",
  pdl: "PDL",
  datenschutzbeauftragte: "DSB",
  hygienebeauftragte: "Hygienebeauftragte:r",
  sicherheitsbeauftragte: "Sib",
  ersthelfer: "Ersthelfer:in",
  betriebsarzt: "Betriebsarzt:in",
  "fachkraft-arbeitssicherheit": "Sifa",
  "alle-mitarbeitende": "Alle Mitarbeitenden",
};

/**
 * Stabile Reihenfolge der Chips. Hierarchisch grob nach Verantwortungsebene
 * (Leitung → Beauftragte → operative Rollen → alle). Wer hier umsortiert,
 * verschiebt die Chip-Bar im Dashboard.
 */
export const ROLLEN_ORDER: RolleKey[] = [
  "inhaber",
  "qmb",
  "pdl",
  "datenschutzbeauftragte",
  "hygienebeauftragte",
  "sicherheitsbeauftragte",
  "fachkraft-arbeitssicherheit",
  "betriebsarzt",
  "ersthelfer",
  "alle-mitarbeitende",
];

/** Spezialwert: Pflicht betrifft jeden Mitarbeitenden — niemals ausfiltern. */
export const ROLLE_ALLE = "alle-mitarbeitende" as const;

/**
 * Type-Guard: rohe YAML-Strings → bekannter RolleKey?
 * Unbekannte Werte (zukünftige YAML-Erweiterung) werden ignoriert, der Filter
 * crasht nicht — die Pflicht bleibt sichtbar, weil unbekannte Rollen nirgendwo
 * matchen (außer keine aktive Rolle gesetzt ist).
 */
export function isKnownRolle(value: string): value is RolleKey {
  // Object.prototype.hasOwnProperty statt 'in' — schützt gegen
  // Prototype-Properties (?rolle=toString würde sonst fälschlich true geben).
  return Object.prototype.hasOwnProperty.call(ROLLE_LABELS, value);
}

/**
 * Entscheidet, ob eine Pflicht bei aktuell aktiven Rollen-Chips sichtbar ist.
 *
 * Regeln:
 * - aktive == leer → IMMER sichtbar (kein Filter aktiv)
 * - "alle-mitarbeitende" in `pflichtRollen` → IMMER sichtbar (jeder sieht es)
 * - sonst OR-Match: mindestens eine aktive Rolle steckt in `pflichtRollen`
 *
 * Multi-Select ist bewusst OR (nicht AND). Beispiel: User klickt QMB + PDL,
 * dann sieht er Pflichten, die ENTWEDER QMB ODER PDL verantwortet — bei AND
 * wären das die Schnittmenge, was in der Realität fast leer ist (Pflichten
 * mit beiden Rollen sind selten).
 */
export function matchesRollenFilter(
  pflichtRollen: string[],
  aktive: ReadonlySet<RolleKey>,
): boolean {
  if (aktive.size === 0) return true;
  if (pflichtRollen.includes(ROLLE_ALLE)) return true;
  for (const r of pflichtRollen) {
    if (aktive.has(r as RolleKey)) return true;
  }
  return false;
}

/** URL-Query: "qmb,pdl" → Set{qmb, pdl}. Unbekannte Werte verworfen. */
export function parseRollenQuery(raw: string | null): Set<RolleKey> {
  if (!raw) return new Set();
  const out = new Set<RolleKey>();
  for (const part of raw.split(",")) {
    const v = part.trim();
    if (v && isKnownRolle(v)) out.add(v);
  }
  return out;
}

/**
 * Set{qmb, pdl} → "pdl,qmb". Sortiert in ROLLEN_ORDER — stabiler URL-String
 * (Reihenfolge ist deterministisch, kein History-Rauschen durch Re-Render).
 */
export function serializeRollenQuery(aktive: ReadonlySet<RolleKey>): string {
  return ROLLEN_ORDER.filter((r) => aktive.has(r)).join(",");
}
