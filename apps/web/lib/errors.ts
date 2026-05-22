/**
 * Zentrale Fehlertext-Hilfsfunktionen für QPR-2026.
 *
 * friendlyError(err) gibt eine nutzerfreundliche Fehlermeldung zurück.
 * HTTP 402 → Demo-Zeitraum abgelaufen.
 * Alle anderen Fehler → generischer Text aus dem API-Fehler oder Fallback.
 */

export const TRIAL_EXPIRED_MESSAGE =
  "Ihr 7-Tage-Demo-Zeitraum ist abgelaufen. Bitte schalten Sie Ihren Zugang frei (Support).";

/**
 * Gibt eine nutzerfreundliche Fehlermeldung zurück.
 *
 * - HTTP 402 → Demo-Ablauf-Text
 * - HTTP 503 → weitergeleitet an Aufrufer (oder Fallback)
 * - Sonstige ApiRequestError → err.detail
 * - Andere Error → err.message
 * - Fallback → "Ein unbekannter Fehler ist aufgetreten."
 */
export function friendlyError(err: unknown, fallback = "Ein unbekannter Fehler ist aufgetreten."): string {
  // Duck-type against ApiRequestError (avoids import cycle if needed)
  const e = err as { status?: number; detail?: string; message?: string };
  if (e?.status === 402) {
    return TRIAL_EXPIRED_MESSAGE;
  }
  return e?.detail ?? e?.message ?? fallback;
}
