/**
 * Kalender-Fälligkeiten korrekt lesen (R16-UX-Befund „Chips vertauscht").
 *
 * Der Backend-Kalender (calendar_generator) emittiert pro Pflicht MEHRERE
 * Einträge — einen je Mahnstufe — und `faellig_am` ist dabei das MAHN-Datum
 * (echte Fälligkeit minus Offset), nicht die Fälligkeit selbst:
 *   mahn_typ "90tage"/"60tage"/"30tage" → faellig_am = Fälligkeit − 90/60/30 d
 *   mahn_typ "faellig"                  → faellig_am = Fälligkeit
 *
 * Die UI will fast immer: die ECHTE Fälligkeit, EINEN Eintrag pro Pflicht
 * und eine Restzeit ab heute. Genau das liefern diese Helfer.
 */

export interface KalenderEintrag {
  pflicht_id: string;
  titel: string;
  faellig_am: string; // ISO — Mahn-Datum (siehe oben)
  mahn_typ: string; // "faellig" | "30tage" | "60tage" | "90tage"
}

const MAHN_OFFSET_TAGE: Record<string, number> = {
  faellig: 0,
  "30tage": 30,
  "60tage": 60,
  "90tage": 90,
};

export interface AufgeloesteFaelligkeit {
  pflicht_id: string;
  titel: string;
  /** Echte Fälligkeit (ISO-Datum). */
  faellig_echt: string;
  /** Tage ab heute bis zur echten Fälligkeit — negativ = überfällig. */
  tage_rest: number;
}

function addDays(iso: string, days: number): Date {
  const d = new Date(iso);
  d.setDate(d.getDate() + days);
  return d;
}

function isoDate(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(
    d.getDate(),
  ).padStart(2, "0")}`;
}

/** Echte Fälligkeit + Restzeit eines einzelnen Eintrags. */
export function resolveFaelligkeit(e: KalenderEintrag): AufgeloesteFaelligkeit {
  const offset = MAHN_OFFSET_TAGE[e.mahn_typ] ?? 0;
  const echt = addDays(e.faellig_am, offset);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  echt.setHours(0, 0, 0, 0);
  const tage = Math.round((echt.getTime() - today.getTime()) / 86400000);
  return {
    pflicht_id: e.pflicht_id,
    titel: e.titel,
    faellig_echt: isoDate(echt),
    tage_rest: tage,
  };
}

/**
 * Pro Pflicht genau EIN Eintrag (alle Mahnstufen derselben Pflicht haben
 * dieselbe echte Fälligkeit), aufsteigend nach Dringlichkeit sortiert.
 */
export function dedupeFaelligkeiten(
  eintraege: KalenderEintrag[],
): AufgeloesteFaelligkeit[] {
  const byPflicht = new Map<string, AufgeloesteFaelligkeit>();
  for (const e of eintraege) {
    const r = resolveFaelligkeit(e);
    const prev = byPflicht.get(r.pflicht_id);
    if (!prev || r.tage_rest < prev.tage_rest) byPflicht.set(r.pflicht_id, r);
  }
  return Array.from(byPflicht.values()).sort((a, b) => a.tage_rest - b.tage_rest);
}

/** Deutsches Chip-Label zur Restzeit. */
export function restzeitLabel(tage: number): { text: string; tone: "red" | "yellow" } {
  if (tage < 0)
    return { text: `überfällig seit ${-tage} ${-tage === 1 ? "Tag" : "Tagen"}`, tone: "red" };
  if (tage === 0) return { text: "heute fällig", tone: "red" };
  if (tage <= 30) return { text: `in ${tage} ${tage === 1 ? "Tag" : "Tagen"}`, tone: "yellow" };
  return { text: `in ${tage} Tagen`, tone: "yellow" };
}
