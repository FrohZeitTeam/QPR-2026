"use client";

/**
 * InfoTooltip — dezentes Fragezeichen-Icon mit Hover/Focus-Tooltip.
 *
 * Verwendung:
 *   <InfoTooltip text="Erklärtext hier …" />
 *   <InfoTooltip label="QPR" text="Qualitätsprüfung …" />
 *
 * Barrierefreiheit:
 * - role="tooltip" + aria-describedby für Screenreader
 * - Fokus-Trigger (keyboard zugänglich)
 * - Kontrast: weiß auf grau-900 (≥ 7:1)
 */

import { useId } from "react";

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
}

export function InfoTooltip({ text, label, className = "" }: InfoTooltipProps) {
  const tooltipId = useId();

  return (
    <span className={`relative inline-flex items-center gap-1 ${className}`}>
      {label && (
        <span className="text-inherit">{label}</span>
      )}
      <span className="group relative inline-flex">
        <button
          type="button"
          aria-describedby={tooltipId}
          aria-label={label ? `Erklärung zu ${label}` : "Mehr Informationen"}
          className="inline-flex items-center justify-center w-5 h-5 rounded-full bg-gray-300 text-gray-700 hover:bg-cta hover:text-white focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-1 transition-colors text-[11px] font-bold leading-none cursor-help"
        >
          ?
        </button>

        {/* Tooltip bubble */}
        <span
          id={tooltipId}
          role="tooltip"
          className="pointer-events-none absolute bottom-full left-1/2 -translate-x-1/2 mb-2 z-50 w-72 rounded-lg bg-gray-900 text-white text-xs px-3 py-2.5 leading-relaxed shadow-xl opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity"
        >
          {text}
          {/* Arrow */}
          <span
            aria-hidden="true"
            className="absolute top-full left-1/2 -translate-x-1/2 border-4 border-transparent border-t-gray-900"
          />
        </span>
      </span>
    </span>
  );
}
