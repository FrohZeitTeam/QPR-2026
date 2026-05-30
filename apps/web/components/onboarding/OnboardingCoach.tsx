"use client";

/**
 * OnboardingCoach — leichtgewichtiger Walkthrough nach erstem Login (Issue #232).
 *
 * Heute sieht der/die Inhaber:in nach Registrierung eine volle App ohne
 * Anleitung — Abbruchrisiko in den ersten 90 Sekunden. Der Coach führt in
 * 4–5 Schritten mit Pointer/Tooltip an die zentralen UI-Elemente:
 *   1. „Diagnose starten" → Sidebar-Link /readiness
 *   2. „Dokumente hochladen / generieren" → Sidebar-Link /dokumente
 *   3. „Ihr Siegel" → Hinweis auf Konto-Tab „Siegel"
 *   4. „Mappe an MD versenden" (nur wenn aktuell auf /dokumente und Card im DOM)
 *   5. „Hilfe & Support" → Konto-Tab „Hilfe"
 *
 * State:
 *   - Schritt-Index in sessionStorage (überlebt Reload während des Walkthroughs).
 *   - Persistenter Dismiss in users.onboarding_coach_dismissed (Backend),
 *     gesetzt via POST /api/me/onboarding-coach/dismiss bei „Nicht mehr zeigen"
 *     oder Abschluss des letzten Schritts. „Skip" schließt nur die Session.
 *
 * Bewusst KEINE externe Tour-Library: weniger Bundle, weniger Abhängigkeiten,
 * stabilere Targets über data-coach-Attribute (kein CSS-Selector-Bingo).
 */

import { useCallback, useEffect, useLayoutEffect, useMemo, useState } from "react";
import { usePathname } from "next/navigation";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { User } from "@/lib/types";

// ─── Public API ───────────────────────────────────────────────────────────────

export interface OnboardingCoachProps {
  /** Aus dem Auth-Context (oder /api/me) — Flag aus dem Backend. */
  dismissed: boolean;
  /** Wird nach erfolgreichem Backend-Dismiss aufgerufen (z. B. refresh()). */
  onDismissed?: () => void;
}

// ─── Schritte ─────────────────────────────────────────────────────────────────

/** Kontext für die `showIf`-Bedingung eines Schritts. */
type CoachStepContext = {
  pathname: string;
  user: User | null;
};

type CoachStep = {
  id: string;
  title: string;
  body: string;
  /** CSS-Selector (data-coach-Attribut) — null = zentriert ohne Pointer. */
  selector: string | null;
  /**
   * Fallback-Selector für Mobile, wenn der Desktop-`selector` z. B. wegen
   * `hidden lg:flex` unsichtbar ist (Issue #244). Wird nur benutzt, wenn der
   * primäre Selector kein sichtbares Element findet.
   */
  mobileSelector?: string | null;
  /** Schritt nur zeigen, wenn diese Bedingung erfüllt ist (z. B. Pfad/Rolle). */
  showIf?: (ctx: CoachStepContext) => boolean;
};

const MOBILE_MENU_SELECTOR = '[data-coach="mobile-menu"]';

const STEPS: CoachStep[] = [
  {
    id: "diagnose",
    title: "1 / 5 – Diagnose starten",
    body:
      "Beginnen Sie mit dem Readiness-Check: ehrliche Selbsteinschätzung in Ihrem Tempo. Sie können jederzeit pausieren und später weitermachen.",
    selector: '[data-coach-nav="/readiness"]',
    mobileSelector: MOBILE_MENU_SELECTOR,
  },
  {
    id: "dokumente",
    title: "2 / 5 – Dokumente hochladen oder generieren",
    body:
      `Unter „Dokumente & Mappe“ laden Sie bestehende Unterlagen hoch oder erzeugen fehlende per Klick aus geprüften Vorlagen.`,
    selector: '[data-coach-nav="/dokumente"]',
    mobileSelector: MOBILE_MENU_SELECTOR,
  },
  {
    id: "siegel",
    title: "3 / 5 – Ihr QM-Prüfsiegel",
    body:
      `Sobald Ihr Stand grün ist, schalten Sie im Konto-Tab „Siegel“ ein öffentliches QM-Prüfsiegel frei — vertrauensbildend für Kostenträger und Angehörige.`,
    selector: '[data-coach-nav="/konto"]',
    mobileSelector: MOBILE_MENU_SELECTOR,
  },
  {
    // Schritt 4 zeigt auf den Tab-Button „Alle Dokumente" — die MappeShareCard
    // selbst wird nur gerendert, wenn der Tab "alle" aktiv ist UND der Nutzer
    // Inhaber ist (siehe apps/web/app/(app)/dokumente/page.tsx). Direkt auf die
    // Card zu zeigen wäre also fragil; der Tab-Button ist immer im DOM, sobald
    // wir auf /dokumente sind. Der Body-Text leitet zur Card weiter (Issue #243).
    id: "md-versand",
    title: "4 / 5 – Mappe an den MD versenden",
    body:
      `Sobald Sie unten auf „Alle Dokumente" klicken, finden Sie dort die Karte „Mappe an MD versenden" — ein signierter 7-Tage-Link an den MD.`,
    selector: '[data-coach="dokumente-tab-alle"]',
    showIf: ({ pathname, user }) =>
      pathname.startsWith("/dokumente") && user?.role === "inhaber",
  },
  {
    id: "hilfe",
    title: "5 / 5 – Hilfe ist immer da",
    body:
      `Sie hängen fest? Im Konto-Tab „Hilfe & Support“ finden Sie Anleitungen, FAQ und unseren Kontakt. Wir lassen Sie nicht allein.`,
    selector: '[data-coach-nav="/konto"]',
    mobileSelector: MOBILE_MENU_SELECTOR,
  },
];

const STEP_STORAGE_KEY = "qpr_onboarding_coach_step";
const SKIPPED_SESSION_KEY = "qpr_onboarding_coach_skipped";

// ─── Hilfsfunktionen ──────────────────────────────────────────────────────────

function readSessionStep(): number {
  if (typeof window === "undefined") return 0;
  try {
    const raw = window.sessionStorage.getItem(STEP_STORAGE_KEY);
    if (raw == null) return 0;
    const n = parseInt(raw, 10);
    return Number.isFinite(n) && n >= 0 ? n : 0;
  } catch {
    return 0;
  }
}

function writeSessionStep(n: number): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.setItem(STEP_STORAGE_KEY, String(n));
  } catch {
    // Privatmodus o. Ä. — ignorieren, Coach läuft trotzdem (nicht persistent).
  }
}

function clearSessionState(): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.removeItem(STEP_STORAGE_KEY);
  } catch {
    /* ignore */
  }
}

function markSkippedThisSession(): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.setItem(SKIPPED_SESSION_KEY, "1");
  } catch {
    /* ignore */
  }
}

function wasSkippedThisSession(): boolean {
  if (typeof window === "undefined") return false;
  try {
    return window.sessionStorage.getItem(SKIPPED_SESSION_KEY) === "1";
  } catch {
    return false;
  }
}

/**
 * Findet das erste *sichtbare* Element für einen Selektor.
 *
 * Hintergrund Issue #244: Sidebar-Links existieren auf Mobile zwar im DOM
 * (z. B. via Drawer-Snippet), sind aber durch `hidden lg:flex` versteckt —
 * `getBoundingClientRect()` liefert dann `{0,0,0,0}`, der Coach setzt den
 * Tooltip ins Off-Screen-Nichts. Wir betrachten ein Element nur als „echt
 * vorhanden", wenn `offsetParent !== null` (kein `display:none` Vorfahre)
 * UND `getClientRects()` mindestens ein Rect mit Fläche liefert.
 *
 * Fallback: wenn kein sichtbares Element existiert, liefern wir das erste
 * überhaupt zurück (damit z. B. ein erst spät mountendes Element nicht
 * dauerhaft als „weg" gilt — die Polling-Schleife greift dann beim nächsten
 * Tick wieder).
 */
function findVisibleElement(selector: string): HTMLElement | null {
  const list = document.querySelectorAll<HTMLElement>(selector);
  if (list.length === 0) return null;
  for (const el of Array.from(list)) {
    if (el.offsetParent === null) continue;
    const r = el.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return el;
  }
  return list[0] ?? null;
}

/** Element gilt als „messbar sichtbar": hat Fläche UND ist nicht display:none. */
function isElementVisible(el: HTMLElement | null): boolean {
  if (!el) return false;
  if (el.offsetParent === null) return false;
  const r = el.getBoundingClientRect();
  return r.width > 0 && r.height > 0;
}

// ─── Komponente ───────────────────────────────────────────────────────────────

export function OnboardingCoach({ dismissed, onDismissed }: OnboardingCoachProps) {
  const pathname = usePathname() ?? "/";
  const { user } = useAuth();

  // Aktive Schritte: Schritt 4 hängt zusätzlich von der Inhaber-Rolle ab
  // (MappeShareCard erscheint sonst gar nicht — siehe dokumente/page.tsx).
  const activeSteps = useMemo(
    () => STEPS.filter((s) => !s.showIf || s.showIf({ pathname, user })),
    [pathname, user]
  );

  const [stepIndex, setStepIndex] = useState<number>(0);
  const [visible, setVisible] = useState(false);
  const [rect, setRect] = useState<DOMRect | null>(null);

  // Mount: entscheiden, ob Coach erscheint (sessionStorage → Skip beachten).
  useEffect(() => {
    if (dismissed) {
      setVisible(false);
      return;
    }
    if (wasSkippedThisSession()) {
      setVisible(false);
      return;
    }
    const initial = readSessionStep();
    setStepIndex(Math.min(initial, activeSteps.length - 1));
    setVisible(true);
  }, [dismissed, activeSteps.length]);

  // Persistiert den aktuellen Schritt-Index (Reload-fest).
  useEffect(() => {
    if (visible) writeSessionStep(stepIndex);
  }, [stepIndex, visible]);

  const currentStep = activeSteps[stepIndex] ?? null;

  // Target-Rect messen + bei Resize/Scroll aktualisieren.
  useLayoutEffect(() => {
    if (!visible || !currentStep) {
      setRect(null);
      return;
    }
    if (currentStep.selector == null) {
      setRect(null);
      return;
    }
    const primarySel = currentStep.selector;
    const fallbackSel = currentStep.mobileSelector ?? null;
    // Erinnert das letzte gescrollte Element, damit wir nicht bei jedem
    // 500 ms-Polling-Tick erneut scrollen (würde Coach + Body „zittern" lassen).
    let lastScrolled: HTMLElement | null = null;

    function measure() {
      // 1. Primär-Selektor versuchen (Desktop / dauerhaft sichtbares Target).
      let el = findVisibleElement(primarySel);

      // 2. Fallback auf Mobile-Selektor, wenn primär unsichtbar/abwesend.
      //    Das fängt genau den Issue-#244-Fall ab: `hidden lg:flex` →
      //    rect = {0,0,0,0} → wir schwenken auf den Hamburger-Button um.
      if (!isElementVisible(el) && fallbackSel) {
        const fb = findVisibleElement(fallbackSel);
        if (isElementVisible(fb)) el = fb;
      }

      if (!el || !isElementVisible(el)) {
        setRect(null);
        return;
      }

      // Sanftes Scrollen ins Viewport-Zentrum, bevor wir das Rect lesen.
      // Nur beim ersten Treffer (oder Target-Wechsel), nicht im 500 ms-Loop —
      // sonst „rüttelt" der Bildschirm.
      if (el !== lastScrolled) {
        lastScrolled = el;
        try {
          el.scrollIntoView({ behavior: "smooth", block: "center" });
        } catch {
          // Ältere Browser ignorieren das Options-Objekt — ignorieren.
        }
      }

      setRect(el.getBoundingClientRect());
    }

    measure();
    window.addEventListener("resize", measure);
    window.addEventListener("scroll", measure, true);
    // Polling-Fallback (z. B. wenn Sidebar verzögert mountet).
    const interval = window.setInterval(measure, 500);
    return () => {
      window.removeEventListener("resize", measure);
      window.removeEventListener("scroll", measure, true);
      window.clearInterval(interval);
    };
  }, [visible, currentStep]);

  const handleNext = useCallback(() => {
    if (!visible) return;
    if (stepIndex < activeSteps.length - 1) {
      setStepIndex((i) => i + 1);
    } else {
      // Letzter Schritt → dauerhaft dismissen (Backend).
      void persistDismiss(onDismissed);
      clearSessionState();
      setVisible(false);
    }
  }, [stepIndex, activeSteps.length, visible, onDismissed]);

  const handlePrev = useCallback(() => {
    setStepIndex((i) => Math.max(0, i - 1));
  }, []);

  const handleSkip = useCallback(() => {
    // „Skip" = nur diese Session ausblenden; beim nächsten Login erneut zeigen.
    markSkippedThisSession();
    clearSessionState();
    setVisible(false);
  }, []);

  const handleDismissForever = useCallback(() => {
    void persistDismiss(onDismissed);
    clearSessionState();
    setVisible(false);
  }, [onDismissed]);

  if (!visible || !currentStep) return null;

  const isLast = stepIndex === activeSteps.length - 1;

  // Tooltip-Position: unter dem Target (oder zentriert, wenn Target fehlt).
  const tooltipStyle: React.CSSProperties = (() => {
    if (!rect) {
      return {
        position: "fixed",
        top: "50%",
        left: "50%",
        transform: "translate(-50%, -50%)",
        maxWidth: "420px",
      };
    }
    const margin = 12;
    const tooltipWidth = 360;
    let left = rect.left + rect.width / 2 - tooltipWidth / 2;
    left = Math.max(margin, Math.min(left, window.innerWidth - tooltipWidth - margin));
    let top = rect.bottom + margin;
    // Wenn unten kein Platz, oberhalb anzeigen.
    if (top + 200 > window.innerHeight) {
      top = Math.max(margin, rect.top - 200 - margin);
    }
    return {
      position: "fixed",
      top: `${top}px`,
      left: `${left}px`,
      width: `${tooltipWidth}px`,
      maxWidth: "calc(100vw - 24px)",
    };
  })();

  // Pointer-Highlight (Outline-Box um Ziel).
  const highlightStyle: React.CSSProperties | null = rect
    ? {
        position: "fixed",
        top: rect.top - 4,
        left: rect.left - 4,
        width: rect.width + 8,
        height: rect.height + 8,
        borderRadius: "10px",
        boxShadow: "0 0 0 4px rgba(244,196,48,0.85), 0 0 0 9999px rgba(14,58,79,0.45)",
        pointerEvents: "none",
        transition: "all 200ms ease-out",
        zIndex: 9998,
      }
    : null;

  return (
    <div
      role="dialog"
      aria-modal="false"
      aria-labelledby="coach-title"
      data-testid="onboarding-coach"
    >
      {/* Backdrop (klickbar, schließt aber nicht — Nutzer muss aktiv entscheiden) */}
      {!rect && (
        <div
          aria-hidden
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(14,58,79,0.45)",
            zIndex: 9997,
          }}
        />
      )}

      {/* Pointer/Highlight */}
      {highlightStyle && <div aria-hidden style={highlightStyle} />}

      {/* Tooltip-Card */}
      <div
        style={{ ...tooltipStyle, zIndex: 9999 }}
        className="bg-white rounded-xl shadow-2xl border border-petrol-200 p-5"
      >
        <h3 id="coach-title" className="text-base font-semibold text-petrol-800">
          {currentStep.title}
        </h3>
        <p className="mt-2 text-sm text-gray-700 leading-snug">{currentStep.body}</p>

        <div className="mt-4 flex items-center justify-between gap-2 flex-wrap">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleSkip}
              className="text-xs font-medium text-gray-500 hover:text-gray-700 hover:underline"
            >
              Überspringen
            </button>
            <span aria-hidden className="text-gray-300">·</span>
            <button
              type="button"
              onClick={handleDismissForever}
              className="text-xs font-medium text-gray-500 hover:text-gray-700 hover:underline"
            >
              Nicht mehr zeigen
            </button>
          </div>

          <div className="flex items-center gap-2">
            {stepIndex > 0 && (
              <button
                type="button"
                onClick={handlePrev}
                className="inline-flex items-center justify-center min-h-[36px] px-3 rounded-md text-sm font-medium text-petrol-700 hover:bg-petrol-50 border border-petrol-200"
              >
                Zurück
              </button>
            )}
            <button
              type="button"
              onClick={handleNext}
              className="inline-flex items-center justify-center min-h-[36px] px-4 rounded-md text-sm font-semibold text-white bg-cta hover:opacity-90"
              autoFocus
            >
              {isLast ? "Fertig" : "Weiter"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Backend-Persistenz ───────────────────────────────────────────────────────

async function persistDismiss(onDismissed?: () => void): Promise<void> {
  try {
    await apiFetch("/api/me/onboarding-coach/dismiss", { method: "POST" });
    onDismissed?.();
  } catch {
    // Defensiv: Wenn der Endpoint kurzzeitig nicht erreichbar ist, bleibt der
    // Coach in dieser Session ausgeblendet (sessionStorage). Beim nächsten
    // Login retried der Nutzer implizit — kein harter Fehler im UI.
  }
}
