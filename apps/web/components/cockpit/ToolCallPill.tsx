"use client";

/**
 * ToolCallPill — kompakte Pille fuer Backend-Tool-Calls im Chat-Stream.
 *
 * UI-Refresh Phase B+ (Chat-UX): klarere Status-Trennung, ruhigere Typografie.
 *
 * Render-Form:
 *   [● pulse]  get_atlas_pflichten(filter="brandschutz")
 *                tool 2/5 — pruefe pflicht_id
 *   [✓ done]   3 Treffer
 *
 * Status:
 *  - `loading=true`  → animierter Petrol-Dot mit pulse-Ring, optionale Sub-Zeile
 *                       mit Step-Info, dezente Hintergrund-Animation.
 *  - `loading=false` → gruener Check-Badge + Result-Summary.
 *
 * Visuell: weiches abgerundetes Rect (kein dashed-Border mehr), neutrale
 * Oberflaeche, Mono-Tool-Name, monospace nur fuer den Tool-Aufruf — Summary
 * bleibt Sans-Serif, gruen.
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
  /** Optionaler Schritt-Hinweis, z.B. "tool 2/5 — pruefe pflicht_id" */
  step?: string;
}

function formatInput(input?: Record<string, unknown> | string): string {
  if (input === undefined) return "";
  if (typeof input === "string") return input;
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
  step,
}: ToolCallPillProps) {
  const argText = formatInput(input);
  return (
    <div
      className={cn(
        "inline-flex w-fit max-w-full flex-col gap-0.5 rounded-lg",
        "border bg-white px-3 py-1.5 text-xs",
        loading
          ? "border-petrol-200 bg-petrol-50/40"
          : "border-gray-200",
      )}
      role="status"
      aria-live="polite"
      aria-label={
        loading ? `Tool-Call laeuft: ${tool}` : `Tool-Call abgeschlossen: ${tool}`
      }
    >
      <div className="flex items-center gap-2">
        {/* Status-Indicator: Pulse-Dot mit Ring (loading) oder gruener Check */}
        {loading ? (
          <span className="relative inline-flex h-2.5 w-2.5 shrink-0" aria-hidden>
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-petrol-400 opacity-70" />
            <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-petrol-600" />
          </span>
        ) : (
          <span
            className="inline-flex h-3.5 w-3.5 shrink-0 items-center justify-center rounded-full bg-green-100 text-[10px] font-bold text-green-700"
            aria-hidden
          >
            ✓
          </span>
        )}

        <span className="text-gray-500">{loading ? "KI prueft" : "Geprueft"}:</span>
        <code className="truncate font-mono text-petrol-700">
          {tool}
          {argText ? `(${argText})` : "()"}
        </code>
        {!loading && summary && (
          <span className="ml-1 shrink-0 font-semibold text-green-700">
            {summary}
          </span>
        )}
      </div>

      {loading && step && (
        <div className="pl-[18px] text-[10px] text-gray-500">{step}</div>
      )}
    </div>
  );
}
