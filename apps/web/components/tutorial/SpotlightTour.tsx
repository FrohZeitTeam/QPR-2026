"use client";

/**
 * SpotlightTour — generischer, accessibler Tour-Stepper mit Spotlight-Highlight.
 *
 * Hebt ein DOM-Element (per CSS-Selector) durch einen abgedunkelten Backdrop mit
 * ausgespartem "Loch" hervor und zeigt daneben ein Popover mit Titel, Body und
 * Navigations-Buttons (Zurück / Weiter / Skip / Fertig). Ein kleiner Pfeil
 * zeigt vom Popover zum Target.
 *
 * Verhalten:
 * - Wenn target_selector nicht auflöst → Step wird automatisch übersprungen.
 * - Bounding-Box wird bei Scroll / Resize neu berechnet (rAF-throttled).
 * - ESC = Skip, Tab wird im Popover gefangen (Focus-Trap).
 * - Animiertes Border-Radius am Spotlight-Rand.
 */

import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";

export interface TourStep {
  /** CSS-Selector für das hervorzuhebende Element (document.querySelector). */
  target_selector: string;
  /** Überschrift im Popover. */
  title: string;
  /** Beschreibungstext im Popover. */
  body: string;
  /** Position des Popovers relativ zum Target. */
  position: "top" | "bottom" | "left" | "right";
  /** Optional: Route, auf der dieser Step lebt — Tour navigiert dorthin. */
  route?: string;
}

interface SpotlightTourProps {
  steps: TourStep[];
  /** Aktueller Schritt-Index (0-basiert), kontrolliert von außen. */
  currentStep: number;
  onNext: () => void;
  onPrev: () => void;
  onSkip: () => void;
  onComplete: () => void;
  /** Navigation zu einer Step-Route (router.push des Hosts). */
  onNavigate?: (route: string) => void;
}

interface Rect {
  top: number;
  left: number;
  width: number;
  height: number;
}

const PADDING = 8;
const POPOVER_GAP = 16;
const POPOVER_MAX_W = 384; // ≈ max-w-md
const ARROW_SIZE = 10;

export function SpotlightTour({
  steps,
  currentStep,
  onNext,
  onPrev,
  onSkip,
  onComplete,
  onNavigate,
}: SpotlightTourProps) {
  const popoverRef = useRef<HTMLDivElement | null>(null);
  const previouslyFocused = useRef<HTMLElement | null>(null);
  // Wurde in dieser Tour je ein Target wirklich angezeigt? Ohne das darf eine
  // durchgerutschte Tour NIE als „completed" enden (R16-UX-P0: still
  // abgeschlossen, Angebot kam nie wieder).
  const shownAnyTarget = useRef(false);
  const [targetRect, setTargetRect] = useState<Rect | null>(null);
  const [viewport, setViewport] = useState<{ w: number; h: number }>({
    w: typeof window === "undefined" ? 0 : window.innerWidth,
    h: typeof window === "undefined" ? 0 : window.innerHeight,
  });

  const step = steps[currentStep];
  const isLast = currentStep >= steps.length - 1;
  const isFirst = currentStep <= 0;

  // Aktuelles Target via querySelector auflösen — null wenn nicht vorhanden.
  const resolveTarget = useCallback((): HTMLElement | null => {
    if (!step) return null;
    if (typeof document === "undefined") return null;
    try {
      return document.querySelector<HTMLElement>(step.target_selector);
    } catch {
      // Ungültiger Selector → wie nicht gefunden behandeln.
      return null;
    }
  }, [step]);

  // Bounding-Box des Targets messen.
  const measure = useCallback(() => {
    const el = resolveTarget();
    if (!el) {
      setTargetRect(null);
      return;
    }
    shownAnyTarget.current = true;
    const r = el.getBoundingClientRect();
    setTargetRect({ top: r.top, left: r.left, width: r.width, height: r.height });
  }, [resolveTarget]);

  // Step-Route: Tour navigiert zur Seite, auf der das Target lebt.
  useEffect(() => {
    if (step?.route && onNavigate) onNavigate(step.route);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentStep]);

  // Auto-Skip wenn Target fehlt — mit GEDULD: nach Navigation/Lazy-Render
  // braucht das Target Zeit. Erst nach ~3 s Polling weiterhuschen; eine Tour,
  // die NIE ein Target zeigen konnte, endet als Skip (nicht als „completed").
  useEffect(() => {
    if (!step) return;
    let cancelled = false;
    let attempts = 0;
    const MAX_ATTEMPTS = 12; // 12 × 250 ms = 3 s
    const poll = () => {
      if (cancelled) return;
      const el = resolveTarget();
      if (el) {
        measure();
        return;
      }
      attempts += 1;
      if (attempts < MAX_ATTEMPTS) {
        window.setTimeout(poll, 250);
        return;
      }
      // Target bleibt weg → weiterhuschen oder ehrlich beenden.
      if (!isLast) {
        onNext();
      } else if (shownAnyTarget.current) {
        onComplete();
      } else {
        onSkip();
      }
    };
    poll();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentStep]);

  // Bounding-Box initial + bei Scroll / Resize neu berechnen (rAF-gedrosselt).
  useLayoutEffect(() => {
    if (!step) return;
    measure();
    let raf = 0;
    const onChange = () => {
      if (raf) return;
      raf = window.requestAnimationFrame(() => {
        raf = 0;
        measure();
        setViewport({ w: window.innerWidth, h: window.innerHeight });
      });
    };
    window.addEventListener("scroll", onChange, true);
    window.addEventListener("resize", onChange);
    return () => {
      window.removeEventListener("scroll", onChange, true);
      window.removeEventListener("resize", onChange);
      if (raf) window.cancelAnimationFrame(raf);
    };
  }, [step, measure]);

  // ESC = Skip, vorherigen Fokus merken & nach Tour wiederherstellen.
  useEffect(() => {
    if (!step) return;
    previouslyFocused.current =
      typeof document !== "undefined"
        ? (document.activeElement as HTMLElement | null)
        : null;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onSkip();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      previouslyFocused.current?.focus?.();
    };
    // onSkip ist stabil genug — abhängige Effekte sollen nicht remounten.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [step]);

  // Initialfokus auf Popover.
  useEffect(() => {
    if (!step) return;
    popoverRef.current?.focus();
  }, [step, currentStep]);

  // Tab-Trap im Popover.
  const handlePopoverKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (e.key !== "Tab") return;
    const root = popoverRef.current;
    if (!root) return;
    const focusables = root.querySelectorAll<HTMLElement>(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])',
    );
    if (focusables.length === 0) {
      e.preventDefault();
      return;
    }
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    const active = document.activeElement as HTMLElement | null;
    if (e.shiftKey && active === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && active === last) {
      e.preventDefault();
      first.focus();
    }
  };

  // Popover-Position aus Target-Rect + Wunschseite berechnen.
  const popoverStyle = useMemo<React.CSSProperties>(() => {
    if (!targetRect || !step) return { visibility: "hidden" };

    const { top, left, width, height } = targetRect;
    let popTop = 0;
    let popLeft = 0;

    switch (step.position) {
      case "top":
        popTop = top - POPOVER_GAP;
        popLeft = left + width / 2;
        return clampPopover(
          { top: popTop, left: popLeft, transform: "translate(-50%, -100%)" },
          viewport,
        );
      case "bottom":
        popTop = top + height + POPOVER_GAP;
        popLeft = left + width / 2;
        return clampPopover(
          { top: popTop, left: popLeft, transform: "translate(-50%, 0)" },
          viewport,
        );
      case "left":
        popTop = top + height / 2;
        popLeft = left - POPOVER_GAP;
        return clampPopover(
          { top: popTop, left: popLeft, transform: "translate(-100%, -50%)" },
          viewport,
        );
      case "right":
      default:
        popTop = top + height / 2;
        popLeft = left + width + POPOVER_GAP;
        return clampPopover(
          { top: popTop, left: popLeft, transform: "translate(0, -50%)" },
          viewport,
        );
    }
  }, [targetRect, step, viewport]);

  // Pfeil-Position relativ zum Popover-Container (pointing TO target).
  const arrowStyle = useMemo<React.CSSProperties>(() => {
    if (!step) return {};
    const base: React.CSSProperties = {
      position: "absolute",
      width: 0,
      height: 0,
      borderStyle: "solid",
    };
    switch (step.position) {
      case "top":
        // Popover oberhalb Target → Pfeil zeigt nach unten.
        return {
          ...base,
          bottom: -ARROW_SIZE,
          left: "50%",
          transform: "translateX(-50%)",
          borderWidth: `${ARROW_SIZE}px ${ARROW_SIZE}px 0 ${ARROW_SIZE}px`,
          borderColor: "white transparent transparent transparent",
          filter: "drop-shadow(0 2px 1px rgba(0,0,0,0.06))",
        };
      case "bottom":
        return {
          ...base,
          top: -ARROW_SIZE,
          left: "50%",
          transform: "translateX(-50%)",
          borderWidth: `0 ${ARROW_SIZE}px ${ARROW_SIZE}px ${ARROW_SIZE}px`,
          borderColor: "transparent transparent white transparent",
          filter: "drop-shadow(0 -2px 1px rgba(0,0,0,0.06))",
        };
      case "left":
        return {
          ...base,
          right: -ARROW_SIZE,
          top: "50%",
          transform: "translateY(-50%)",
          borderWidth: `${ARROW_SIZE}px 0 ${ARROW_SIZE}px ${ARROW_SIZE}px`,
          borderColor: "transparent transparent transparent white",
          filter: "drop-shadow(2px 0 1px rgba(0,0,0,0.06))",
        };
      case "right":
      default:
        return {
          ...base,
          left: -ARROW_SIZE,
          top: "50%",
          transform: "translateY(-50%)",
          borderWidth: `${ARROW_SIZE}px ${ARROW_SIZE}px ${ARROW_SIZE}px 0`,
          borderColor: "transparent white transparent transparent",
          filter: "drop-shadow(-2px 0 1px rgba(0,0,0,0.06))",
        };
    }
  }, [step]);

  if (!step) return null;
  // Während wir das Target noch nicht messen konnten, lieber gar nichts rendern,
  // damit der Backdrop nicht ohne Loch aufflackert.
  if (!targetRect) return null;

  // Spotlight-Loch: 4 dunkle Rechtecke um die Target-Box herum.
  const hole = {
    top: Math.max(0, targetRect.top - PADDING),
    left: Math.max(0, targetRect.left - PADDING),
    width: targetRect.width + PADDING * 2,
    height: targetRect.height + PADDING * 2,
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="spotlight-tour-title"
      aria-describedby="spotlight-tour-body"
      className="fixed inset-0 z-50"
    >
      {/* Backdrop in 4 Teilen — lässt das Target-Loch frei und ist klick-blockierend. */}
      <div
        aria-hidden
        className="fixed bg-black/60"
        style={{ top: 0, left: 0, right: 0, height: hole.top }}
      />
      <div
        aria-hidden
        className="fixed bg-black/60"
        style={{
          top: hole.top + hole.height,
          left: 0,
          right: 0,
          bottom: 0,
        }}
      />
      <div
        aria-hidden
        className="fixed bg-black/60"
        style={{ top: hole.top, left: 0, width: hole.left, height: hole.height }}
      />
      <div
        aria-hidden
        className="fixed bg-black/60"
        style={{
          top: hole.top,
          left: hole.left + hole.width,
          right: 0,
          height: hole.height,
        }}
      />

      {/* Spotlight-Rahmen um das Target (rein optisch, mit animiertem Radius). */}
      <div
        aria-hidden
        className="fixed pointer-events-none ring-2 ring-white/70 transition-[border-radius] duration-300 ease-out"
        style={{
          top: hole.top,
          left: hole.left,
          width: hole.width,
          height: hole.height,
          borderRadius: 12,
          boxShadow: "0 0 0 9999px transparent",
        }}
      />

      {/* Popover */}
      <div
        ref={popoverRef}
        tabIndex={-1}
        onKeyDown={handlePopoverKeyDown}
        className="fixed bg-white rounded-xl shadow-xl outline-none focus-visible:ring-2 focus-visible:ring-cta"
        style={{
          ...popoverStyle,
          padding: 24,
          maxWidth: POPOVER_MAX_W,
          width: "calc(100vw - 32px)",
        }}
      >
        <span aria-hidden style={arrowStyle} />

        <p className="text-xs font-semibold uppercase tracking-wide text-gray-500">
          Schritt {currentStep + 1} / {steps.length}
        </p>
        <h2
          id="spotlight-tour-title"
          className="mt-1 text-lg font-semibold text-gray-900"
        >
          {step.title}
        </h2>
        <p
          id="spotlight-tour-body"
          className="mt-2 text-sm text-gray-600 leading-relaxed"
        >
          {step.body}
        </p>

        <div className="mt-5 flex items-center justify-between gap-3">
          <button
            type="button"
            onClick={onSkip}
            className="text-sm font-medium text-gray-500 hover:text-gray-700 hover:underline underline-offset-2 focus:outline-none focus-visible:ring-2 focus-visible:ring-cta rounded-md px-1 py-1"
          >
            Überspringen
          </button>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onPrev}
              disabled={isFirst}
              className="inline-flex items-center justify-center min-h-[40px] px-3 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-40 disabled:cursor-not-allowed focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
            >
              Zurück
            </button>
            {isLast ? (
              <button
                type="button"
                onClick={onComplete}
                className="inline-flex items-center justify-center min-h-[40px] px-4 text-sm font-semibold text-white bg-petrol-600 hover:bg-petrol-700 rounded-lg focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
              >
                Fertig
              </button>
            ) : (
              <button
                type="button"
                onClick={onNext}
                className="inline-flex items-center justify-center min-h-[40px] px-4 text-sm font-semibold text-white bg-petrol-600 hover:bg-petrol-700 rounded-lg focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
              >
                Weiter
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

/**
 * Klemmt das Popover ins Viewport. Wir lassen `transform` unverändert
 * (zentrierende Verschiebung), korrigieren aber top/left so, dass die
 * Box nicht aus dem Bild läuft.
 */
function clampPopover(
  style: { top: number; left: number; transform: string },
  viewport: { w: number; h: number },
): React.CSSProperties {
  const margin = 12;
  // Wir kennen die echte Boxgröße erst nach Mount; daher heuristisch klemmen
  // unter Annahme der maximalen Breite und einer plausiblen Höhe.
  const assumedW = POPOVER_MAX_W;
  const assumedH = 220;

  let { top, left } = style;
  const t = style.transform;

  // Horizontale Klemmung
  if (t.includes("translate(-50%")) {
    const halfW = assumedW / 2;
    if (left - halfW < margin) left = halfW + margin;
    if (left + halfW > viewport.w - margin) left = viewport.w - margin - halfW;
  } else if (t.includes("translate(-100%")) {
    if (left < assumedW + margin) left = assumedW + margin;
  } else if (t.startsWith("translate(0")) {
    if (left + assumedW > viewport.w - margin)
      left = viewport.w - margin - assumedW;
  }

  // Vertikale Klemmung
  if (t.includes("-100%)")) {
    if (top < assumedH + margin) top = assumedH + margin;
  } else if (t.includes("-50%)")) {
    const halfH = assumedH / 2;
    if (top - halfH < margin) top = halfH + margin;
    if (top + halfH > viewport.h - margin) top = viewport.h - margin - halfH;
  } else {
    if (top + assumedH > viewport.h - margin)
      top = viewport.h - margin - assumedH;
  }

  return { top, left, transform: style.transform, position: "fixed" };
}
