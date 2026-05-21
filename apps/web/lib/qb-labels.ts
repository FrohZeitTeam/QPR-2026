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
