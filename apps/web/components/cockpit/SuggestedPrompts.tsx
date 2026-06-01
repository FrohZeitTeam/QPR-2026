"use client";

/**
 * SuggestedPrompts — 4 Chip-Buttons mit Vorschlaegen ueber dem Chat-Input.
 *
 * Klick auf einen Chip ruft `onPick(prompt)` — typischerweise schiebt das
 * Parent das in den Input-State und sendet sofort. Wir senden bewusst NICHT
 * autonom, damit der User die Frage ggf. noch editieren kann.
 *
 * Visuell der Astro-Mockup-Variante nachgebaut (apps/marketing/.../cockpit-
 * chat.astro): pill-foermige weisse Buttons mit Petrol-Border und Hover.
 */

import { cn } from "@/lib/cn";

interface SuggestedPromptsProps {
  /** Vorschlaege — max 4 werden gerendert, alle anderen ignoriert. */
  prompts: string[];
  onPick: (prompt: string) => void;
  /** Disable alle Chips (z.B. waehrend laufender Request) */
  disabled?: boolean;
  /** Headline, default "Vorschlaege" */
  label?: string;
}

export function SuggestedPrompts({
  prompts,
  onPick,
  disabled = false,
  label = "Vorschlaege",
}: SuggestedPromptsProps) {
  const visible = prompts.slice(0, 4);
  if (visible.length === 0) return null;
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
              "transition-colors hover:bg-petrol-50",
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
