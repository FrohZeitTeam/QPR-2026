"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import type { CatalogItem, AnswerStatus, Bewertungstyp } from "@/lib/types";
import { StatusSelector, type StatusChange } from "./StatusSelector";
import { ItemTemplateActions } from "./ItemTemplateActions";
import { QualificationCheck, hasQualificationCheck } from "./QualificationCheck";
import { LibraryPanel, hasLibrary } from "./LibraryPanel";
import { InfoTooltip } from "@/components/ui/InfoTooltip";
import { detectFachbegriffe } from "@/lib/glossary";

// ─── Save indicator ───────────────────────────────────────────────────────────

type SaveState = "idle" | "saving" | "saved" | "error";

function SaveIndicator({ state }: { state: SaveState }) {
  if (state === "idle") return null;
  if (state === "saving")
    return (
      <span className="inline-flex items-center gap-1 text-xs text-gray-500">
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
  /** Eingabeart, vom Aspekt vererbt. */
  bewertungstyp: Bewertungstyp;
  /** Auftragsabhängig → „entfällt"/„trifft nicht zu" prominent. */
  auftragsabhaengig?: boolean;
  currentStatus: AnswerStatus | null;
  currentNote: string | null;
  /** Aktuelles negative_folgen-Flag (für ABCD-Rückmapping). */
  currentNegativeFolgen?: boolean | null;
  /** ID der gespeicherten Antwort (aus AssessmentDetail oder PUT-Response). */
  answerId?: number | null;
  /** Assessment-ID — wird an ItemTemplateActions weitergegeben. */
  assessmentId?: number;
  /** QB-Schlüssel des Aspekts — dient als Template-Filter. */
  qbKey?: string;
  disabled?: boolean;
  onSave: (
    itemId: number,
    status: AnswerStatus,
    note: string,
    negativeFolgen: boolean | null
  ) => Promise<void>;
}

// ─── Component ────────────────────────────────────────────────────────────────

export function ItemRow({
  item,
  bewertungstyp,
  auftragsabhaengig,
  currentStatus,
  currentNote,
  currentNegativeFolgen = null,
  answerId = null,
  assessmentId,
  qbKey,
  disabled,
  onSave,
}: ItemRowProps) {
  const [status, setStatus] = useState<AnswerStatus | null>(currentStatus);
  const [negativeFolgen, setNegativeFolgen] = useState<boolean | null>(currentNegativeFolgen);
  const [note, setNote] = useState<string>(currentNote ?? "");
  const [helpOpen, setHelpOpen] = useState(false);
  const [saveState, setSaveState] = useState<SaveState>("idle");
  const noteTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const latestSaveRef = useRef<number>(0);

  // Sync when parent resets props (e.g. QB switch)
  useEffect(() => {
    setStatus(currentStatus);
    setNegativeFolgen(currentNegativeFolgen);
    setNote(currentNote ?? "");
  }, [currentStatus, currentNote, currentNegativeFolgen]);

  const save = useCallback(
    async (newStatus: AnswerStatus, newNote: string, newFolgen: boolean | null) => {
      const seq = ++latestSaveRef.current;
      setSaveState("saving");
      try {
        await onSave(item.id, newStatus, newNote, newFolgen);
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

  function handleStatusChange(change: StatusChange) {
    setStatus(change.status);
    setNegativeFolgen(change.negative_folgen);
    save(change.status, note, change.negative_folgen);
  }

  function handleNoteChange(e: React.ChangeEvent<HTMLTextAreaElement>) {
    const val = e.target.value;
    setNote(val);
    if (noteTimerRef.current) clearTimeout(noteTimerRef.current);
    // Bei Freitext darf die Notiz auch ohne Status gespeichert werden.
    if (status || bewertungstyp === "freitext") {
      noteTimerRef.current = setTimeout(() => {
        save(status ?? "offen", val, negativeFolgen);
      }, 800);
    }
  }

  const hasAnswer = status !== null;
  // „handlungsbedürftige" Stati je Typ — steuern Evidence-Hint + Template-Aktionen.
  const isOpenLike =
    status === null ||
    status === "offen" ||
    status === "teilweise" ||
    status === "B" ||
    status === "C" ||
    status === "D" ||
    status === "nein";
  // evidence_hint soll automatisch sichtbar sein, solange noch nicht „erfüllt"
  const showEvidenceInline = item.evidence_hint && bewertungstyp !== "freitext" && isOpenLike;
  // Template-Aktion: bei offenem Status (ABCD/binär) bzw. immer bei Freitext
  // (beratungsorientierte QB4/QB2-Aspekte profitieren von einem passenden Entwurf,
  // z. B. Gewaltschutzkonzept / Meldeprotokoll).
  const showTemplateActions =
    !disabled &&
    assessmentId !== undefined &&
    qbKey !== undefined &&
    (bewertungstyp === "freitext" ? true : isOpenLike);
  // Freitext: Notiz immer sichtbar; sonst erst nach gesetztem Status.
  const showNote = bewertungstyp === "freitext" || status !== null;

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
            <span className="text-xs font-mono text-gray-500 shrink-0">{item.item_code}</span>
            {item.help_text && (
              <button
                type="button"
                onClick={() => setHelpOpen((o) => !o)}
                className="text-petrol-600 hover:text-petrol-800 transition-colors"
                title="Hinweis anzeigen"
                aria-label={`Hinweis zu ${item.item_code} anzeigen`}
                aria-expanded={helpOpen}
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </button>
            )}
            {/* Cross-Link Readiness → Chat (Phase A): "Frag KI"-Button
                praellfuelt eine Erklaerfrage zum konkreten Item und
                springt in den Cockpit-Chat. */}
            <a
              href={`/cockpit/chat?prompt=${encodeURIComponent(
                `Erklaer mir QB ${item.item_code}: ${item.text}`,
              )}`}
              className="inline-flex items-center gap-1 rounded-md border border-petrol-200 bg-petrol-50 px-1.5 py-0.5 text-[10px] font-semibold text-petrol-700 hover:bg-petrol-100"
              title={`KI-Erklaerung zu QB ${item.item_code} anfragen`}
              aria-label={`KI-Erklaerung zu QB ${item.item_code} anfragen`}
            >
              <svg
                aria-hidden
                className="w-3 h-3"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z"
                />
              </svg>
              Frag KI
            </a>
          </div>
          <p className="text-sm text-gray-800 leading-snug">{item.text}</p>
          {(() => {
            const terms = detectFachbegriffe(item.text, item.help_text);
            if (terms.length === 0) return null;
            return (
              <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                {terms.map((t) => (
                  <span
                    key={t.label}
                    className="inline-flex items-center gap-0.5 rounded bg-gray-100 px-1.5 py-0.5 text-[11px] text-gray-600"
                  >
                    {t.label}
                    <InfoTooltip text={t.text} />
                  </span>
                ))}
              </div>
            );
          })()}
        </div>
        <div className="shrink-0 flex items-center gap-2">
          <SaveIndicator state={saveState} />
        </div>
      </div>

      {/* help_text collapsible (nur per Icon) */}
      {helpOpen && item.help_text && (
        <div className="mb-3">
          <div className="bg-petrol-50 border border-petrol-200 rounded p-2.5">
            <p className="text-xs font-semibold text-petrol-700 mb-1">Hinweis</p>
            <p className="text-xs text-petrol-800 leading-relaxed">{item.help_text}</p>
          </div>
        </div>
      )}

      {/* Status selector — typ-bewusst */}
      <StatusSelector
        bewertungstyp={bewertungstyp}
        auftragsabhaengig={auftragsabhaengig}
        value={status}
        negativeFolgen={negativeFolgen}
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

      {/* Note field — bei Freitext immer, sonst nach gesetztem Status */}
      {showNote && (
        <div className="mt-3">
          <textarea
            value={note}
            onChange={handleNoteChange}
            disabled={disabled}
            placeholder={
              bewertungstyp === "freitext"
                ? "Ihre Angaben / Beschreibung …"
                : "Interne Notiz (optional) …"
            }
            rows={bewertungstyp === "freitext" ? 3 : 2}
            className="w-full text-xs text-gray-700 border border-gray-200 rounded px-2.5 py-1.5 resize-none focus:outline-none focus:ring-2 focus:ring-cta placeholder:text-gray-400 disabled:opacity-50"
          />
        </div>
      )}

      {/* Automatischer Mitarbeiter-Qualifikations-Check (QM-Prinzip 5) */}
      {hasQualificationCheck(item.item_code) && (
        <QualificationCheck itemCode={item.item_code} />
      )}

      {/* Passende Fachgrundlagen / Leitlinien-Bibliothek (QM-Prinzip 4) */}
      {hasLibrary(item.item_code) && <LibraryPanel itemCode={item.item_code} />}

      {/* Template-Aktionen: Entwurf als Nachweis erzeugen */}
      {showTemplateActions && (
        <ItemTemplateActions
          qbKey={qbKey!}
          itemCode={item.item_code}
          assessmentId={assessmentId!}
          answerId={answerId}
        />
      )}
    </div>
  );
}
