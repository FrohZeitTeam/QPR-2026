"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import type { CatalogItem, AnswerStatus } from "@/lib/types";
import { StatusSelector } from "./StatusSelector";
import { ItemTemplateActions } from "./ItemTemplateActions";

// ─── Save indicator ───────────────────────────────────────────────────────────

type SaveState = "idle" | "saving" | "saved" | "error";

function SaveIndicator({ state }: { state: SaveState }) {
  if (state === "idle") return null;
  if (state === "saving")
    return (
      <span className="inline-flex items-center gap-1 text-xs text-gray-400">
        <span className="w-3 h-3 border-2 border-gray-300 border-t-transparent rounded-full animate-spin" />
        Speichern…
      </span>
    );
  if (state === "saved")
    return (
      <span className="inline-flex items-center gap-1 text-xs text-green-600">
        <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
        </svg>
        Gespeichert
      </span>
    );
  return (
    <span className="text-xs text-red-500">Fehler beim Speichern</span>
  );
}

// ─── Props ────────────────────────────────────────────────────────────────────

interface ItemRowProps {
  item: CatalogItem;
  currentStatus: AnswerStatus | null;
  currentNote: string | null;
  /** ID der gespeicherten Antwort (aus AssessmentDetail oder PUT-Response). */
  answerId?: number | null;
  /** Assessment-ID — wird an ItemTemplateActions weitergegeben. */
  assessmentId?: number;
  /** QB-Schlüssel des Aspekts — dient als Template-Filter. */
  qbKey?: string;
  disabled?: boolean;
  onSave: (itemId: number, status: AnswerStatus, note: string) => Promise<void>;
}

// ─── Component ────────────────────────────────────────────────────────────────

export function ItemRow({
  item,
  currentStatus,
  currentNote,
  answerId = null,
  assessmentId,
  qbKey,
  disabled,
  onSave,
}: ItemRowProps) {
  const [status, setStatus] = useState<AnswerStatus | null>(currentStatus);
  const [note, setNote] = useState<string>(currentNote ?? "");
  const [helpOpen, setHelpOpen] = useState(false);
  const [saveState, setSaveState] = useState<SaveState>("idle");
  const noteTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const latestSaveRef = useRef<number>(0);

  // Sync when parent resets props (e.g. QB switch)
  useEffect(() => {
    setStatus(currentStatus);
    setNote(currentNote ?? "");
  }, [currentStatus, currentNote]);

  const save = useCallback(
    async (newStatus: AnswerStatus, newNote: string) => {
      const seq = ++latestSaveRef.current;
      setSaveState("saving");
      try {
        await onSave(item.id, newStatus, newNote);
        if (seq === latestSaveRef.current) {
          setSaveState("saved");
          setTimeout(() => {
            if (seq === latestSaveRef.current) setSaveState("idle");
          }, 2000);
        }
      } catch {
        if (seq === latestSaveRef.current) setSaveState("error");
      }
    },
    [item.id, onSave]
  );

  function handleStatusChange(newStatus: AnswerStatus) {
    setStatus(newStatus);
    save(newStatus, note);
  }

  function handleNoteChange(e: React.ChangeEvent<HTMLTextAreaElement>) {
    const val = e.target.value;
    setNote(val);
    if (noteTimerRef.current) clearTimeout(noteTimerRef.current);
    if (status) {
      noteTimerRef.current = setTimeout(() => {
        save(status, val);
      }, 800);
    }
  }

  const hasAnswer = status !== null;
  // evidence_hint soll automatisch sichtbar sein, wenn der Status noch nicht erfüllt ist
  const showEvidenceInline =
    item.evidence_hint && (status === "offen" || status === "teilweise" || status === null);
  // Template-Aktion: nur bei offenem/teilweisem Status und wenn QB + Assessment bekannt
  const showTemplateActions =
    !disabled &&
    assessmentId !== undefined &&
    qbKey !== undefined &&
    (status === "offen" || status === "teilweise" || status === null);

  return (
    <div
      className={`border rounded-lg p-4 transition-colors ${
        hasAnswer ? "border-gray-200 bg-white" : "border-dashed border-gray-300 bg-gray-50/60"
      }`}
    >
      {/* Item header */}
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-mono text-gray-400 shrink-0">{item.item_code}</span>
            {item.help_text && (
              <button
                type="button"
                onClick={() => setHelpOpen((o) => !o)}
                className="text-[#2E86C1] hover:text-[#1A5276] transition-colors"
                title="Hinweis anzeigen"
                aria-expanded={helpOpen}
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </button>
            )}
          </div>
          <p className="text-sm text-gray-800 leading-snug">{item.text}</p>
        </div>
        <div className="shrink-0 flex items-center gap-2">
          <SaveIndicator state={saveState} />
        </div>
      </div>

      {/* help_text collapsible (nur per Icon) */}
      {helpOpen && item.help_text && (
        <div className="mb-3">
          <div className="bg-blue-50 border border-blue-100 rounded p-2.5">
            <p className="text-xs font-semibold text-blue-700 mb-1">Hinweis</p>
            <p className="text-xs text-blue-800 leading-relaxed">{item.help_text}</p>
          </div>
        </div>
      )}

      {/* Status selector */}
      <StatusSelector
        value={status}
        onChange={handleStatusChange}
        disabled={disabled}
      />

      {/* evidence_hint — automatisch sichtbar bei offenem/teilweisem Status */}
      {showEvidenceInline && (
        <div className="mt-2 bg-amber-50 border border-amber-100 rounded p-2.5">
          <p className="text-xs font-semibold text-amber-700 mb-0.5">Nachweis/Beleg</p>
          <p className="text-xs text-amber-800 leading-relaxed">{item.evidence_hint}</p>
        </div>
      )}

      {/* Note field — only show when status is set */}
      {status && (
        <div className="mt-3">
          <textarea
            value={note}
            onChange={handleNoteChange}
            disabled={disabled}
            placeholder="Interne Notiz (optional) …"
            rows={2}
            className="w-full text-xs text-gray-700 border border-gray-200 rounded px-2.5 py-1.5 resize-none focus:outline-none focus:ring-1 focus:ring-[#2E86C1] placeholder:text-gray-400 disabled:opacity-50"
          />
        </div>
      )}

      {/* Template-Aktionen: Entwurf als Nachweis erzeugen */}
      {showTemplateActions && (
        <ItemTemplateActions
          qbKey={qbKey!}
          assessmentId={assessmentId!}
          answerId={answerId}
        />
      )}
    </div>
  );
}
