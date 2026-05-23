/**
 * Zentrale Fehlertext-Hilfsfunktionen für QPR-2026.
 *
 * friendlyError(err) gibt eine nutzerfreundliche Fehlermeldung zurück.
 * HTTP 402 → Demo-Zeitraum abgelaufen.
 * Alle anderen Fehler → generischer Text aus dem API-Fehler oder Fallback.
 */

export const TRIAL_EXPIRED_MESSAGE =
  "Ihre Testphase ist abgelaufen. Bitte schalten Sie Ihren Vollzugang frei (info@froehlichdienste.de).";

/**
 * Gibt eine nutzerfreundliche Fehlermeldung zurück.
 *
 * - HTTP 402 → Demo-Ablauf-Text
 * - HTTP 403 → fehlende Berechtigung (Rolle)
 * - HTTP 409 → Konflikt mit aktuellem Status (z. B. Bearbeiten nur im Entwurf)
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
  if (e?.status === 403) {
    return e?.detail ?? "Diese Aktion ist Ihrer Rolle nicht gestattet. Nur Inhaber oder QMB dürfen freigeben, zurückweisen oder archivieren.";
  }
  if (e?.status === 409) {
    return e?.detail ?? "Diese Aktion ist im aktuellen Status nicht möglich.";
  }
  return e?.detail ?? e?.message ?? fallback;
}
