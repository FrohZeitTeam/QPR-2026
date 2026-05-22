/**
 * Zentrale QB-Labels und Rollen-Labels für QPR-2026.
 * Einzige Quelle der Wahrheit — bitte keine separaten QB_LABELS-Maps anlegen.
 */

// ─── QB-Labels ────────────────────────────────────────────────────────────────

/** Korrekte QPR-Titel der fünf Qualitätsbereiche. */
export const QB_LABELS: Record<string, string> = {
  QB1: "QB 1 – Allgemeine und risikobezogene Aspekte",
  QB2: "QB 2 – Individuell vereinbarte Leistungen",
  QB3: "QB 3 – Ärztlich verordnete Maßnahmen",
  QB4: "QB 4 – Weitere personenbezogene Aspekte",
  QB5: "QB 5 – Organisatorische Aspekte",
};

/**
 * Gibt den vollständigen QB-Titel zurück.
 * Fällt auf den übergebenen Schlüssel zurück, wenn kein Eintrag gefunden wird.
 */
export function qbLabel(key: string): string {
  return QB_LABELS[key] ?? key;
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
export type StatusTone = "gruen" | "gelb" | "rot" | "grau";

/**
 * Ordnet einen rohen Status-Code (inkl. Altwerte) einer Ampel-Tönung zu.
 * A/ja/erfuellt → grün, B/teilweise → gelb, C/D/nein/offen → rot bzw. grau.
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
  rot: "bg-red-100 text-red-800",
  grau: "bg-gray-100 text-gray-600",
};

/** Tailwind-Klassen für die Kachelfärbung (Rahmen + Hintergrund) je Tönung. */
export const TONE_CARD_CLASS: Record<StatusTone, string> = {
  gruen: "border-green-300 bg-green-50/60",
  gelb: "border-yellow-300 bg-yellow-50/60",
  rot: "border-red-300 bg-red-50/60",
  grau: "border-gray-200 bg-white",
};
