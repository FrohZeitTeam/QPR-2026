/**
 * Zentrale QB-Labels und Rollen-Labels für QPR-2026.
 * Einzige Quelle der Wahrheit — bitte keine separaten QB_LABELS-Maps anlegen.
 */

// ─── QB-Labels ────────────────────────────────────────────────────────────────

export type Pruefteil = "1a" | "1b";

export interface QbInfo {
  /** Warmer Klartext-Name (prominent in der UI). */
  friendly: string;
  /** Amtlicher QPR-Titel (kleine Unterzeile, für Nachvollziehbarkeit). */
  official: string;
  /** Emoji-Icon für die visuelle Wiedererkennung (Dashboard/Wizard). */
  icon: string;
}

/**
 * QB-Infos je Prüfteil: warmer Name + amtlicher Titel.
 * 1a hat QB1–QB5; 1b hat QB1, QB2, QB4, QB5 (kein QB3 – das sind die
 * ärztlich verordneten Maßnahmen, die es im Betreuungsdienst nicht gibt).
 */
export const QB_INFO: Record<Pruefteil, Record<string, QbInfo>> = {
  "1a": {
    QB1: { icon: "🛡️", friendly: "Sichere Versorgung & Risiken im Blick", official: "QB 1 – Allgemeine und risikobezogene Aspekte" },
    QB2: { icon: "🤝", friendly: "Was wir vereinbart haben",              official: "QB 2 – Individuell vereinbarte Leistungen" },
    QB3: { icon: "💊", friendly: "Ärztlich verordnete Behandlung",        official: "QB 3 – Ärztlich verordnete Maßnahmen" },
    QB4: { icon: "🏠", friendly: "Rund um die Versorgung",                official: "QB 4 – Weitere personenbezogene Aspekte" },
    QB5: { icon: "🗂️", friendly: "Gut organisiert (QM & Hygiene)",        official: "QB 5 – Organisatorische Aspekte" },
  },
  // Aktive 1b-Struktur (2026.2): QB1, QB2, QB3 (QB3 = QM & Hygiene). Kein QB4/QB5.
  "1b": {
    QB1: { icon: "🛡️", friendly: "Sichere & vereinbarte Betreuung", official: "QB 1 – Unabhängig und abhängig von vereinbarten Leistungen zu prüfende Qualitätsaspekte" },
    QB2: { icon: "🧩", friendly: "Weitere Qualitätsaspekte",        official: "QB 2 – Sonstige Qualitätsaspekte in der personenbezogenen Prüfung" },
    QB3: { icon: "🗂️", friendly: "Gut organisiert (QM & Hygiene)",  official: "QB 3 – Einrichtungsbezogene Qualitätsaspekte: QM und Hygiene" },
  },
};

/** Amtliche QPR-Titel (1a) — Rückwärtskompatibilität für Dropdowns/Badges. */
export const QB_LABELS: Record<string, string> = Object.fromEntries(
  Object.entries(QB_INFO["1a"]).map(([k, v]) => [k, v.official])
);

/** Liefert {friendly, official} für einen QB; fällt sicher auf den Schlüssel zurück. */
export function qbInfo(key: string, pruefteil: Pruefteil = "1a"): QbInfo {
  return (
    QB_INFO[pruefteil]?.[key] ??
    QB_INFO["1a"][key] ?? { friendly: key, official: key, icon: "📋" }
  );
}

/** Warmer Klartext-Name eines QB (für prominente Anzeige). */
export function qbFriendly(key: string, pruefteil: Pruefteil = "1a"): string {
  return qbInfo(key, pruefteil).friendly;
}

/**
 * Amtlicher QB-Titel. Prüfteil-bewusst (behebt 1b-Label-Fehler); Default 1a
 * für bestehende Aufrufer ohne Prüfteil-Kontext.
 */
export function qbLabel(key: string, pruefteil: Pruefteil = "1a"): string {
  return qbInfo(key, pruefteil).official;
}

// ─── Rollen-Labels ────────────────────────────────────────────────────────────

/** Lesbare Bezeichnungen für Benutzerrollen. */
export const ROLE_LABELS: Record<string, string> = {
  inhaber: "Inhaber/in",
  qmb: "QMB",
  pflegekraft: "Pflegekraft",
};

/**
 * Gibt die lesbare Rollenbezeichnung zurück.
 * Fällt auf den übergebenen Schlüssel zurück, wenn kein Eintrag gefunden wird.
 */
export function roleLabel(role: string): string {
  return ROLE_LABELS[role] ?? role;
}

// ─── Status-Tönung (QPR-Feinschliff) ──────────────────────────────────────────

/** Farbklasse für einen rohen Bewertungsstatus (A–D, ja/nein/tnz, offen …). */
export type StatusTone = "gruen" | "gelb" | "orange" | "rot" | "grau";

/**
 * Ordnet einen rohen Status-Code (inkl. Altwerte) einer Ampel-Tönung zu.
 * A/ja/erfuellt → grün, B/teilweise → gelb, C → orange (Defizit mit Risiko),
 * D/nein/offen → rot. Die 4-stufige A/B/C/D-Treue (C ≠ D) deckt sich mit dem
 * Readiness-Report-PDF; die aggregierte QB-Ampel (ampelTone) bleibt 3-stufig.
 */
export function statusTone(status: string | null | undefined): StatusTone {
  switch (status) {
    case "A":
    case "ja":
    case "erfuellt":
      return "gruen";
    case "B":
    case "teilweise":
      return "gelb";
    case "C":
      return "orange";
    case "D":
    case "nein":
    case "offen":
      return "rot";
    case "entfaellt":
    case "tnz":
    case "nicht_zutreffend":
      return "grau";
    default:
      return "grau";
  }
}

/** Backend-Ampel ("rot"/"gelb"/"gruen"/"n/a") → Tonalität. Single Source of Truth:
 * Karten/Bericht/Plan nutzen dieselbe (kanonische) Ampel statt eigener Ableitung. */
export function ampelTone(ampel: string | null | undefined): StatusTone {
  switch (ampel) {
    case "rot":
      return "rot";
    case "gelb":
      return "gelb";
    case "gruen":
      return "gruen";
    default:
      return "grau"; // "n/a"/"grau"/leer → neutral
  }
}

/** Kurzes Label für einen rohen Status-Code (für Verteilungs-Chips). */
export function statusShortLabel(status: string): string {
  const map: Record<string, string> = {
    A: "A",
    B: "B",
    C: "C",
    D: "D",
    ja: "ja",
    nein: "nein",
    tnz: "trifft nicht zu",
    entfaellt: "entfällt",
    offen: "offen",
    erfuellt: "erfüllt",
    teilweise: "teilw.",
    nicht_zutreffend: "n.z.",
  };
  return map[status] ?? status;
}

/** Tailwind-Klassen je Tönung für kleine Chips/Labels. */
export const TONE_CHIP_CLASS: Record<StatusTone, string> = {
  gruen: "bg-green-100 text-green-800",
  gelb: "bg-yellow-100 text-yellow-800",
  orange: "bg-orange-100 text-orange-800",
  rot: "bg-red-100 text-red-800",
  grau: "bg-gray-100 text-gray-600",
};

/** Tailwind-Klassen für die Kachelfärbung (Rahmen + Hintergrund) je Tönung. */
export const TONE_CARD_CLASS: Record<StatusTone, string> = {
  gruen: "border-green-300 bg-green-50/60",
  gelb: "border-yellow-300 bg-yellow-50/60",
  orange: "border-orange-300 bg-orange-50/60",
  rot: "border-red-300 bg-red-50/60",
  grau: "border-gray-200 bg-white",
};
