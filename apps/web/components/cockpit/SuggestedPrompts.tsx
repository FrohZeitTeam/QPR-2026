"use client";

/**
 * SuggestedPrompts — Chip-Buttons mit Vorschlaegen.
 *
 * UI-Refresh Phase B+ (Chat-UX):
 *   - Neue Default-Prompts (aktualisiert, naher am realen User-Mental-Model).
 *   - `variant="hero"` rendert grosse zentrierte Chips fuer den EmptyState;
 *     `variant="compact"` rendert eine schlanke Folgefrage-Zeile unter der
 *     letzten Antwort.
 *   - Senden bleibt im Parent (onPick triggert sofortiges Senden, damit der
 *     Chip ein One-Click-Trigger ist — siehe ChatWindow.pickSuggestion).
 */

import { cn } from "@/lib/cn";

interface SuggestedPromptsProps {
  /** Vorschlaege — max 4 werden gerendert, alle anderen ignoriert. */
  prompts: string[];
  onPick: (prompt: string) => void;
  /** Disable alle Chips (z.B. waehrend laufender Request) */
  disabled?: boolean;
  /** Headline (entfaellt in compact-Variante). */
  label?: string;
  /** Visuelle Variante. */
  variant?: "default" | "hero" | "compact";
}

/** Aktualisierte Default-Prompts (UI-Refresh Phase B+). */
export const DEFAULT_PROMPTS = [
  "Welche Pflichten gelten ab 10 Mitarbeitern?",
  "Was muss der Hygieneplan enthalten?",
  "Brandschutzhelfer bestellen — wie viele?",
  "Was prueft der MD bei Datenschutz?",
];

export function SuggestedPrompts({
  prompts,
  onPick,
  disabled = false,
  label = "Vorschlaege",
  variant = "default",
}: SuggestedPromptsProps) {
  const visible = prompts.slice(0, 4);
  if (visible.length === 0) return null;

  if (variant === "compact") {
    return (
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="text-[10px] uppercase tracking-wider text-gray-400">
          Folgefrage:
        </span>
        {visible.map((p) => (
          <button
            key={p}
            type="button"
            disabled={disabled}
            onClick={() => onPick(p)}
            className={cn(
              "rounded-full border border-petrol-200 bg-white px-2.5 py-1",
              "text-[11px] font-medium text-petrol-700",
              "transition-colors hover:bg-petrol-50 hover:border-petrol-300",
              "disabled:cursor-not-allowed disabled:opacity-50",
            )}
          >
            {p}
          </button>
        ))}
      </div>
    );
  }

  if (variant === "hero") {
    return (
      <div className="space-y-3">
        <div className="text-center text-xs font-semibold uppercase tracking-wider text-gray-500">
          {label}
        </div>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          {visible.map((p) => (
            <button
              key={p}
              type="button"
              disabled={disabled}
              onClick={() => onPick(p)}
              className={cn(
                "group flex items-center gap-3 rounded-xl border border-petrol-200 bg-white px-4 py-3",
                "text-left text-sm font-medium text-petrol-800 shadow-sm",
                "transition-all hover:bg-petrol-50 hover:border-petrol-400 hover:shadow",
                "disabled:cursor-not-allowed disabled:opacity-50",
              )}
            >
              <span
                aria-hidden
                className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-petrol-100 text-petrol-700 transition-colors group-hover:bg-petrol-200"
              >
                <svg
                  width="12"
                  height="12"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <line x1="5" y1="12" x2="19" y2="12" />
                  <polyline points="12 5 19 12 12 19" />
                </svg>
              </span>
              <span>{p}</span>
            </button>
          ))}
        </div>
      </div>
    );
  }

  // default — pill-row (Legacy-Variante, kompakt).
  return (
    <div className="space-y-2">
      <div className="text-[11px] font-semibold uppercase tracking-wider text-gray-400">
        {label}
      </div>
      <div className="flex flex-wrap gap-2">
        {visible.map((p) => (
          <button
            key={p}
            type="button"
            disabled={disabled}
            onClick={() => onPick(p)}
            className={cn(
              "rounded-full border border-petrol-200 bg-white px-3.5 py-2",
              "text-xs font-medium text-petrol-700",
              "transition-colors hover:bg-petrol-50 hover:border-petrol-300",
              "disabled:cursor-not-allowed disabled:opacity-50",
            )}
          >
            {p}
          </button>
        ))}
      </div>
    </div>
  );
}
