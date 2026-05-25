"use client";

/**
 * InfoTooltip — dezentes Fragezeichen-Icon mit Hover/Focus/Tap-Tooltip.
 *
 * Verwendung:
 *   <InfoTooltip text="Erklärtext hier …" />
 *   <InfoTooltip label="QPR" text="Qualitätsprüfung …" />
 *
 * Barrierefreiheit:
 * - role="tooltip" + aria-describedby für Screenreader
 * - Fokus-Trigger (Tastatur zugänglich)
 * - Touch: Tap öffnet/schließt (kein reines hover-only), min. 44×44px Trefferfläche
 * - Kontrast: weiß auf grau-900 (≥ 7:1)
 */

import { useId, useState, useCallback, useRef } from "react";

interface InfoTooltipProps {
  /** Der erklärende Text im Tooltip. */
  text: string;
  /**
   * Optional: sichtbares Kurzlabel vor dem ?-Icon, z. B. „QPR".
   * Wenn angegeben, wird es als klickbarer Inline-Badge gerendert.
   */
  label?: string;
  /** Zusätzliche CSS-Klassen für den Wrapper. */
  className?: string;
  /**
   * Position der Sprechblase relativ zum Icon. Default „top".
   * In der Topbar (ganz oben am Viewport) „bottom" wählen, sonst wird die
   * Blase über den oberen Bildschirmrand hinaus abgeschnitten.
   */
  placement?: "top" | "bottom";
}

export function InfoTooltip({
  text,
  label,
  className = "",
  placement = "top",
}: InfoTooltipProps) {
  const tooltipId = useId();
  // Tap-toggle state für Touch-Geräte (ergänzt hover/focus-within)
  const [tapOpen, setTapOpen] = useState(false);
  const btnRef = useRef<HTMLButtonElement>(null);

  const bubblePos =
    placement === "bottom"
      ? "top-full mt-2"
      : "bottom-full mb-2";
  const arrowPos =
    placement === "bottom"
      ? "bottom-full left-1/2 -translate-x-1/2 border-4 border-transparent border-b-gray-900"
      : "top-full left-1/2 -translate-x-1/2 border-4 border-transparent border-t-gray-900";

  // Schließt den Tap-Tooltip, wenn Fokus den Button verlässt
  const handleBlur = useCallback(() => {
    setTapOpen(false);
  }, []);

  const handleClick = useCallback(() => {
    setTapOpen((prev) => !prev);
  }, []);

  return (
    <span className={`relative inline-flex items-center gap-1 ${className}`}>
      {label && (
        <span className="text-inherit">{label}</span>
      )}
      {/*
        Wrapper mit 44×44 px-Mindest-Trefferfläche (WCAG 2.5.5).
        Das sichtbare ?-Icon bleibt 20×20 px, der unsichtbare Padding-Bereich
        rund herum stellt die Mindestgröße sicher.
      */}
      <span className="group relative inline-flex items-center justify-center min-w-[44px] min-h-[44px]">
        <button
          ref={btnRef}
          type="button"
          aria-describedby={tooltipId}
          aria-expanded={tapOpen}
          aria-label={label ? `Erklärung zu ${label}` : "Mehr Informationen"}
          onClick={handleClick}
          onBlur={handleBlur}
          className="inline-flex items-center justify-center w-5 h-5 rounded-full bg-gray-300 text-gray-700 hover:bg-cta hover:text-white focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-1 transition-colors text-[11px] font-bold leading-none cursor-help"
        >
          ?
        </button>

        {/* Tooltip bubble — sichtbar per hover, focus-within oder tap-toggle */}
        <span
          id={tooltipId}
          role="tooltip"
          className={`pointer-events-none absolute ${bubblePos} left-1/2 -translate-x-1/2 z-50 w-72 max-w-[calc(100vw-2rem)] rounded-lg bg-gray-900 text-white text-xs px-3 py-2.5 leading-relaxed shadow-xl transition-opacity ${
            tapOpen
              ? "opacity-100"
              : "opacity-0 group-hover:opacity-100 group-focus-within:opacity-100"
          }`}
        >
          {text}
          {/* Arrow */}
          <span
            aria-hidden="true"
            className={`absolute ${arrowPos}`}
          />
        </span>
      </span>
    </span>
  );
}
