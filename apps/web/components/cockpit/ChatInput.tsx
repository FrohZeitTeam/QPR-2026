"use client";

/**
 * ChatInput — Textarea + Send-Button fuer den QM-Chat (Issue #255).
 *
 * UX
 * --
 * - Auto-Grow bis ca. 6 Zeilen, danach Scroll.
 * - Enter sendet, Shift+Enter macht Zeilenumbruch (Standard-Convention).
 * - Disabled, solange ein Request laeuft — Spinner im Button.
 */
import { useEffect, useRef } from "react";
import { Button } from "@/components/ui";
import { TRACK_EVENTS, track } from "@/lib/track";

interface ChatInputProps {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  disabled?: boolean;
  loading?: boolean;
  maxLength?: number;
}

export function ChatInput({
  value,
  onChange,
  onSend,
  disabled,
  loading,
  maxLength = 4000,
}: ChatInputProps) {
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  // Erste Chat-Frage pro Mount feuert genau einmal — wir wollen Funnel-
  // Conversion messen, nicht jede Folge-Frage. Bewusst NICHT in localStorage
  // gespeichert: pro Session reicht, sonst verlieren wir Re-Engagement-Signale.
  const firstQuestionSent = useRef(false);
  const sendWithTracking = () => {
    if (!firstQuestionSent.current) {
      firstQuestionSent.current = true;
      track(TRACK_EVENTS.CHAT_FIRST_QUESTION);
    }
    onSend();
  };

  // Auto-Grow: Hoehe an Inhalt anpassen (max 6 Zeilen ≈ 9rem).
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 144)}px`;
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

  return (
    <div className="border-t border-gray-200 bg-white px-4 py-3" data-tour="chat-input">
      <div className="flex gap-2 items-end">
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => onChange(e.target.value.slice(0, maxLength))}
          onKeyDown={handleKeyDown}
          placeholder='Frag den QM-Atlas, z.B. "Was muss ich fuer Brandschutz tun?"'
          rows={1}
          disabled={disabled}
          className="flex-1 resize-none rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cta disabled:bg-gray-50"
          aria-label="Chat-Eingabe"
        />
        <Button
          onClick={sendWithTracking}
          disabled={disabled || value.trim().length === 0}
          loading={loading}
          variant="primary"
          size="md"
        >
          Senden
        </Button>
      </div>
      {remaining < 200 && (
        <div className="mt-1 text-xs text-gray-500">
          Noch {remaining} Zeichen
        </div>
      )}
    </div>
  );
}
