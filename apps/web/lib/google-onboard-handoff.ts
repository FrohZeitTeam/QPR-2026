/**
 * In-Memory-Handoff für Google-ID-Tokens zwischen Login → Onboarding (Issue fe-sec).
 *
 * Hintergrund: Wenn sich eine neue Nutzer:in via Google anmeldet, aber noch
 * kein Konto existiert, navigieren wir von /login nach /onboarding?google=1
 * und müssen das Google-ID-Token (credential) sowie die Identitätsdaten dort
 * weiterverwenden. Früher lag das credential in `sessionStorage` — das ist
 * unnötig persistent (lebt über Reloads, sichtbar in DevTools/von XSS lesbar).
 *
 * Stattdessen halten wir das credential nur im Modul-Scope (vergänglich,
 * in-memory, überlebt nur die Client-Side-Navigation innerhalb derselben
 * SPA-Session). Nach erfolgreichem Onboarding wird es per `clear()` gelöscht;
 * außerdem entfernt jedes `consume()` den Wert nach dem Auslesen
 * (Single-Use-Semantik).
 *
 * Persistenz: bewusst keine. Bei einem harten Reload geht der Handoff
 * verloren — die Nutzer:in startet den Google-Flow einfach erneut.
 */

import type { GoogleIdentity } from "./auth-context";

export interface GoogleOnboardHandoff extends GoogleIdentity {
  /** Google-ID-Token (JWT). Nur in-memory, niemals in Storage schreiben. */
  credential: string;
}

let pending: GoogleOnboardHandoff | null = null;

/** Token + Identität für den Onboarding-Schritt vormerken (überschreibt vorhandenes). */
export function setPendingGoogleOnboard(handoff: GoogleOnboardHandoff): void {
  pending = handoff;
}

/**
 * Liest und löscht den vorgemerkten Handoff (Single-Use).
 * Nach dem Aufruf ist `pending` null — auch wenn der Aufrufer den Wert
 * danach noch braucht, sollte er ihn in eigenem React-State halten.
 */
export function consumePendingGoogleOnboard(): GoogleOnboardHandoff | null {
  const value = pending;
  pending = null;
  return value;
}

/** Manuelles Löschen (z. B. wenn die Nutzer:in den Flow abbricht). */
export function clearPendingGoogleOnboard(): void {
  pending = null;
}

/** Nur für Tests / Debug-Zwecke: prüft, ob ein Handoff vorgemerkt ist. */
export function hasPendingGoogleOnboard(): boolean {
  return pending !== null;
}
