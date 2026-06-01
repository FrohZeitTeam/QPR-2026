/**
 * Conversion-Tracking-Helper (Plausible Analytics).
 *
 * Wir nutzen Plausible (DSGVO-konform, kein Cookie, kein Banner-Trigger) ueber
 * das `data-domain`-Script in `app/layout.tsx`. Custom-Events werden ueber
 * window.plausible(...) feuert — strict SSR-safe, fehlertolerant.
 *
 * Self-Host-Alternative
 * ---------------------
 * Statt `plausible.io/js/script.js` kann man Plausible CE auf eigenem Hostnamen
 * deployen (Doc: https://plausible.io/docs/self-hosting). Setzt man dann den
 * <script src=…>-Pfad in layout.tsx auf z. B. `https://stats.froehlichdienste.de/js/script.js`
 * und passt PLAUSIBLE_API_HOST entsprechend, bleibt dieser Helper unveraendert.
 */

declare global {
  interface Window {
    plausible?: (
      event: string,
      options?: { props?: Record<string, string | number | boolean> },
    ) => void;
  }
}

type TrackProps = Record<string, string | number | boolean | null | undefined>;

/**
 * Feuert ein Plausible-Custom-Event.
 *
 * - SSR-safe (typeof window === "undefined" → no-op).
 * - Greift NUR, wenn `window.plausible` als Funktion vorliegt — d. h. wir
 *   crashen nicht, wenn das Plausible-Script (z. B. wegen Adblocker oder
 *   lokaler Dev-Umgebung) nicht geladen wurde.
 * - Props werden bereinigt: null/undefined raus, alles andere ueber String()
 *   gecastet, damit Plausible konsistente Strings empfaengt.
 */
export function track(eventName: string, props?: TrackProps): void {
  if (typeof window === "undefined") return;
  const plausible = window.plausible;
  if (typeof plausible !== "function") return;
  let cleanedProps: Record<string, string | number | boolean> | undefined;
  if (props) {
    const entries = Object.entries(props).filter(
      ([, v]) => v !== null && v !== undefined,
    );
    if (entries.length > 0) {
      cleanedProps = Object.fromEntries(entries) as Record<
        string,
        string | number | boolean
      >;
    }
  }
  try {
    plausible(eventName, cleanedProps ? { props: cleanedProps } : undefined);
  } catch {
    // Tracking darf NIE einen Render-Pfad killen. Silent-fail by design.
  }
}

// ─── Bekannte Event-Namen (Funnel-Stufen) ────────────────────────────────────
// Zentral gehalten, damit Renames an EINER Stelle passieren und nicht ueber
// die App verteilt. Plausible erlaubt freie Event-Namen — die Liste hier ist
// die Vertragsbasis fuer das Dashboard ("Goals" in Plausible-UI).
export const TRACK_EVENTS = {
  HERO_CTA_CLICK: "hero_cta_click",
  SEGMENT_LANDING_VIEW: "segment_landing_view",
  ONBOARDING_START: "onboarding_start",
  ONBOARDING_COMPLETE: "onboarding_complete",
  EXPRESS_MODUS_START: "express_modus_start",
  MD_SPRINT_START: "md_sprint_start",
  CHECKOUT_INITIATED: "checkout_initiated",
  SIGNUP_COMPLETED: "signup_completed",
  CHAT_FIRST_QUESTION: "chat_first_question",
  MAPPE_SNAPSHOT_CREATED: "mappe_snapshot_created",
} as const;
