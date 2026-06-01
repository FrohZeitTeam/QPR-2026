"use client";

/**
 * ToolCallPill — kompakte, ghost-Box mit Spinner-Dot + monospace-Text.
 *
 * Render-Form fuer Backend-Tool-Calls im Chat-Stream:
 *   "KI prueft: get_atlas_pflichten(filter=brandschutz)  3 Treffer"
 *
 * Visuell der Astro-Mockup-Pille (apps/marketing/.../cockpit-chat.astro)
 * nachempfunden — gestrichelter Rahmen, neutraler Hintergrund, animierter
 * Pulse-Dot. Die Pulse-Animation laeuft per inline-keyframes ueber
 * `animate-pulse` (Tailwind) — keine globalen CSS-Erweiterungen noetig.
 *
 * Status:
 *  - `loading=true`  → animierter Petrol-Dot, optionaler "..."-Suffix
 *  - `loading=false` → gruener Check + Result-Text
 */

import { cn } from "@/lib/cn";

interface ToolCallPillProps {
  /** Tool-Name, z.B. "get_atlas_pflichten" */
  tool: string;
  /** Input-Argumente kompakt, z.B. "filter=brandschutz" oder Objekt */
  input?: Record<string, unknown> | string;
  /** Result-Summary, z.B. "3 Treffer" */
  summary?: string;
  /** true wenn der Tool-Call gerade laeuft (Dot pulsiert, kein Check) */
  loading?: boolean;
}

function formatInput(input?: Record<string, unknown> | string): string {
  if (input === undefined) return "";
  if (typeof input === "string") return input;
  // Kompakt: key=val, kommagetrennt. Lange Strings werden gekuerzt.
  const parts = Object.entries(input).map(([k, v]) => {
    let val: string;
    if (v === null || v === undefined) {
      val = "null";
    } else if (typeof v === "string") {
      val = v.length > 24 ? `"${v.slice(0, 21)}..."` : `"${v}"`;
    } else if (typeof v === "object") {
      val = "{...}";
    } else {
      val = String(v);
    }
    return `${k}=${val}`;
  });
  return parts.join(", ");
}

export function ToolCallPill({
  tool,
  input,
  summary,
  loading = false,
}: ToolCallPillProps) {
  const argText = formatInput(input);
  return (
    <div
      className={cn(
        "inline-flex w-fit max-w-full items-center gap-2 rounded-full",
        "border border-dashed border-gray-300 bg-gray-100",
        "px-3 py-1.5 text-xs text-gray-600",
        "font-mono",
      )}
      role="status"
      aria-live="polite"
      aria-label={loading ? `Tool-Call laeuft: ${tool}` : `Tool-Call abgeschlossen: ${tool}`}
    >
      <span
        className={cn(
          "inline-block h-2.5 w-2.5 shrink-0 rounded-full",
          loading ? "bg-petrol-600 animate-pulse" : "bg-green-600",
        )}
        aria-hidden
      />
      <span className="text-gray-500">KI prueft:</span>
      <code className="truncate text-petrol-700">
        {tool}
        {argText ? `(${argText})` : "()"}
      </code>
      {!loading && summary && (
        <span className="ml-1 shrink-0 font-sans font-semibold text-green-700">
          {summary}
        </span>
      )}
    </div>
  );
}
