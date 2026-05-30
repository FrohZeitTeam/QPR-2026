"use client";

/**
 * Minimaler Toast-/Progress-Container ohne externe Abhängigkeit.
 *
 * Anwendungsfall (Issue #236): Langläufer wie Mappe-ZIP/PDF (oft 30 s+)
 * brauchen sichtbares Feedback, sonst klicken Inhaber:innen mehrfach
 * oder schließen den Tab. Die API hat (noch) kein Streaming-Progress;
 * deshalb zeigen wir wenigstens einen Elapsed-Timer „0:12 / etwa 0:30".
 *
 * Bewusst klein: kein Portal, kein Provider, kein Context — die einzelne
 * Seite verwaltet ihren Toast-State direkt. Wenn weitere Stellen Toasts
 * brauchen, kann später ein Provider hinzukommen.
 */

import type { ReactNode } from "react";
import { useEffect, useState } from "react";
import { cn } from "@/lib/cn";

export type ToastTone = "info" | "progress" | "success" | "error";

const TONE_CLASSES: Record<ToastTone, string> = {
  info: "bg-petrol-700 text-white",
  progress: "bg-petrol-700 text-white",
  success: "bg-green-600 text-white",
  error: "bg-red-600 text-white",
};

export interface ToastState {
  tone: ToastTone;
  /** Hauptzeile (z. B. „Mappe wird erstellt …"). */
  title: string;
  /** Optionaler Untertitel (z. B. „0:12 / etwa 0:30"). */
  detail?: string;
  /** Wenn gesetzt: Startzeit (ms, performance.now-Basis) für den Elapsed-Counter. */
  startedAt?: number;
  /** Erwartete Dauer in Sekunden für „/ etwa M:SS"-Anzeige. */
  estimatedSeconds?: number;
}

interface ToastProps {
  toast: ToastState | null;
  /** Wird vom Auto-Dismiss aufgerufen — Eltern setzen den State auf null. */
  onDismiss?: () => void;
  /** Auto-Dismiss-Dauer für success/error in ms (default 4000). */
  autoDismissMs?: number;
}

function formatMmSs(totalSeconds: number): string {
  const safe = Math.max(0, Math.floor(totalSeconds));
  const m = Math.floor(safe / 60);
  const s = safe % 60;
  return `${m}:${s.toString().padStart(2, "0")}`;
}

/**
 * Zeigt einen einzelnen Toast unten rechts.
 *
 * - tone="progress": kein Auto-Dismiss, zeigt Spinner + Elapsed/Estimated.
 * - tone="success"/"error"/"info": Auto-Dismiss nach autoDismissMs.
 */
export function Toast({ toast, onDismiss, autoDismissMs = 4000 }: ToastProps) {
  // Ticker rein für Elapsed-Anzeige — 1 Hz reicht.
  const [now, setNow] = useState<number>(() => (typeof performance !== "undefined" ? performance.now() : Date.now()));

  useEffect(() => {
    if (!toast || toast.tone !== "progress" || toast.startedAt == null) return;
    const id = window.setInterval(() => {
      setNow(typeof performance !== "undefined" ? performance.now() : Date.now());
    }, 1000);
    return () => window.clearInterval(id);
  }, [toast?.tone, toast?.startedAt]);

  useEffect(() => {
    if (!toast) return;
    if (toast.tone === "progress") return;
    if (!onDismiss) return;
    const id = window.setTimeout(() => onDismiss(), autoDismissMs);
    return () => window.clearTimeout(id);
  }, [toast, onDismiss, autoDismissMs]);

  if (!toast) return null;

  // Elapsed/Estimated zusammenbauen, falls progress-Toast.
  let detail: ReactNode = toast.detail;
  if (toast.tone === "progress" && toast.startedAt != null) {
    const elapsedSec = (now - toast.startedAt) / 1000;
    const elapsedStr = formatMmSs(elapsedSec);
    detail = toast.estimatedSeconds
      ? `${elapsedStr} / etwa ${formatMmSs(toast.estimatedSeconds)}`
      : elapsedStr;
  }

  return (
    <div
      className="fixed bottom-6 right-6 z-50 pointer-events-none"
      aria-live="polite"
      role="status"
      data-testid="toast-root"
    >
      <div
        className={cn(
          "pointer-events-auto rounded-lg shadow-lg px-4 py-3 min-w-[260px] max-w-sm flex items-start gap-3",
          TONE_CLASSES[toast.tone]
        )}
      >
        {toast.tone === "progress" ? (
          <svg
            className="w-5 h-5 animate-spin flex-shrink-0 mt-0.5"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth={2}
          >
            <circle cx="12" cy="12" r="9" strokeOpacity="0.25" />
            <path d="M21 12a9 9 0 0 0-9-9" strokeLinecap="round" />
          </svg>
        ) : toast.tone === "success" ? (
          <svg className="w-5 h-5 flex-shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        ) : toast.tone === "error" ? (
          <svg className="w-5 h-5 flex-shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
          </svg>
        ) : null}
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium">{toast.title}</p>
          {detail && <p className="text-xs opacity-90 mt-0.5 tabular-nums">{detail}</p>}
        </div>
        {toast.tone !== "progress" && onDismiss && (
          <button
            type="button"
            onClick={onDismiss}
            className="text-white/80 hover:text-white text-sm leading-none -mt-0.5"
            aria-label="Schließen"
          >
            ×
          </button>
        )}
      </div>
    </div>
  );
}
