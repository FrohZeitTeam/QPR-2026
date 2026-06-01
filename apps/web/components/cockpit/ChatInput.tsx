"use client";

/**
 * ChatInput — Textarea + Send-Button fuer den QM-Chat (Issue #255).
 *
 * UI-Refresh Phase B+ (Chat-UX): sticky bottom-fit (Container im Parent),
 * Send-Button mit Pfeil-Icon + Petrol-Filled, neuer beispiel-naher Placeholder,
 * dezente Hilfetext-Zeile "Enter senden · Shift+Enter neue Zeile".
 *
 * UX
 * --
 * - Auto-Grow zwischen 48px (min) und 200px (max), danach Scroll.
 * - Enter sendet, Shift+Enter macht Zeilenumbruch (Standard-Convention).
 * - Disabled, solange ein Request laeuft — Spinner im Button.
 */
import { useEffect, useRef } from "react";
import { Spinner } from "@/components/ui";
import { cn } from "@/lib/cn";
import { TRACK_EVENTS, track } from "@/lib/track";

interface ChatInputProps {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  disabled?: boolean;
  loading?: boolean;
  maxLength?: number;
}

const MIN_H = 48;
const MAX_H = 200;

export function ChatInput({
  value,
  onChange,
  onSend,
  disabled,
  loading,
  maxLength = 4000,
}: ChatInputProps) {
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const firstQuestionSent = useRef(false);
  const sendWithTracking = () => {
    if (!firstQuestionSent.current) {
      firstQuestionSent.current = true;
      track(TRACK_EVENTS.CHAT_FIRST_QUESTION);
    }
    onSend();
  };

  // Auto-Grow zwischen MIN_H und MAX_H px.
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    const h = Math.max(MIN_H, Math.min(el.scrollHeight, MAX_H));
    el.style.height = `${h}px`;
  }, [value]);

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (!disabled && value.trim().length > 0) {
        sendWithTracking();
      }
    }
  }

  const remaining = maxLength - value.length;
  const canSend = !disabled && value.trim().length > 0;

  return (
    <div
      className="border-t border-gray-200 bg-white px-1 pt-3 pb-1"
      data-tour="chat-input"
    >
      <div
        className={cn(
          "flex items-end gap-2 rounded-xl border bg-white px-2 py-2 shadow-sm transition-colors",
          "border-gray-300 focus-within:border-petrol-400 focus-within:ring-2 focus-within:ring-petrol-200",
        )}
      >
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => onChange(e.target.value.slice(0, maxLength))}
          onKeyDown={handleKeyDown}
          placeholder="Frag was zu deinen Pflichten — Beispiel: Welche Pflichten gelten ab 10 MA?"
          rows={1}
          disabled={disabled}
          style={{ minHeight: MIN_H, maxHeight: MAX_H }}
          className="flex-1 resize-none rounded-md border-0 bg-transparent px-2 py-2 text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none disabled:opacity-60"
          aria-label="Chat-Eingabe"
        />
        <button
          type="button"
          onClick={sendWithTracking}
          disabled={!canSend}
          aria-label="Senden"
          title="Senden (Enter)"
          className={cn(
            "inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg transition-all",
            canSend
              ? "bg-petrol-700 text-white hover:bg-petrol-800 shadow-sm hover:shadow"
              : "bg-gray-100 text-gray-400 cursor-not-allowed",
          )}
        >
          {loading ? (
            <Spinner size={16} className="text-white" />
          ) : (
            // Send-Pfeil (inline SVG, kein extra Package)
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden
            >
              <line x1="5" y1="12" x2="19" y2="12" />
              <polyline points="12 5 19 12 12 19" />
            </svg>
          )}
        </button>
      </div>
      <div className="mt-1.5 flex items-center justify-between px-1 text-[10px] text-gray-400">
        <span>
          <kbd className="rounded border border-gray-200 bg-gray-50 px-1 py-px font-mono">Enter</kbd>{" "}
          senden ·{" "}
          <kbd className="rounded border border-gray-200 bg-gray-50 px-1 py-px font-mono">Shift+Enter</kbd>{" "}
          neue Zeile
        </span>
        {remaining < 200 && (
          <span className={cn(remaining < 50 && "text-amber-600")}>
            Noch {remaining} Zeichen
          </span>
        )}
      </div>
    </div>
  );
}
