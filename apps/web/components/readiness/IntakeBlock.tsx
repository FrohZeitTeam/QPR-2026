"use client";

/**
 * IntakeBlock — rendert EIN intake-Item (objektive Bestandsaufnahme): seine
 * Fragen mit fragenbezogenen, neutralen Antwortoptionen. Der Nutzer benotet sich
 * NICHT — er beschreibt den Ist-Stand; das System leitet daraus ein Signal ab und
 * schlägt bei Bedarf konkrete nächste Schritte (Vorlage/Prozess/Nachweis) vor.
 */

import { useMemo } from "react";
import { InfoTooltip } from "@/components/ui/InfoTooltip";
import { GapTemplateActions } from "@/components/readiness/GapTemplateActions";
import {
  aggregateSignals,
  SIGNAL_UI,
  type IntakeItem,
  type IntakeOption,
  type IntakeSignal,
} from "@/lib/intake";

export interface IntakeAnswerState {
  selected_option_ids: number[];
  freetext: string | null;
}

interface IntakeBlockProps {
  item: IntakeItem;
  qbKey: string;
  assessmentId: number;
  /** questionId → aktueller Antwortstand (aus dem Katalog/optimistic). */
  answers: Map<number, IntakeAnswerState>;
  disabled?: boolean;
  onAnswer: (questionId: number, optionIds: number[], freetext: string | null) => void;
}

export function IntakeBlock({
  item,
  qbKey,
  assessmentId,
  answers,
  disabled,
  onAnswer,
}: IntakeBlockProps) {
  // Item-Signal = strengstes Signal über alle gewählten Optionen aller Fragen.
  const itemSignal = useMemo<IntakeSignal | null>(() => {
    const signals: IntakeSignal[] = [];
    for (const q of item.questions) {
      const sel = answers.get(q.id)?.selected_option_ids ?? [];
      for (const oid of sel) {
        const opt = q.options.find((o) => o.id === oid);
        if (opt) signals.push(opt.signal);
      }
    }
    return aggregateSignals(signals);
  }, [item, answers]);

  // Empfohlene Schritte (Prozess/Nachweis) aus gewählten offen/teil-Optionen.
  const hints = useMemo(() => {
    const out: { kind: string; target: string }[] = [];
    const seen = new Set<string>();
    for (const q of item.questions) {
      const sel = answers.get(q.id)?.selected_option_ids ?? [];
      for (const oid of sel) {
        const opt = q.options.find((o) => o.id === oid);
        if (!opt || (opt.signal !== "offen" && opt.signal !== "teil")) continue;
        for (const a of opt.actions) {
          if (a.action_kind === "dokument") continue; // via GapTemplateActions
          const key = `${a.action_kind}:${a.target}`;
          if (!seen.has(key)) {
            seen.add(key);
            out.push({ kind: a.action_kind, target: a.target });
          }
        }
      }
    }
    return out;
  }, [item, answers]);

  // Progressive Disclosure: Ist die erste (Tor-)Frage mit „nicht angeboten"
  // (is_default_nz) beantwortet, entfallen die Folgefragen des Items.
  const firstQ = item.questions[0];
  const gatedOff = useMemo(() => {
    if (!firstQ) return false;
    const sel = answers.get(firstQ.id)?.selected_option_ids ?? [];
    return sel.some((oid) => firstQ.options.find((o) => o.id === oid)?.is_default_nz);
  }, [firstQ, answers]);
  const visibleQuestions = gatedOff ? item.questions.slice(0, 1) : item.questions;
  const hiddenCount = item.questions.length - visibleQuestions.length;

  const isGap = itemSignal === "offen" || itemSignal === "teil";
  const ui = itemSignal ? SIGNAL_UI[itemSignal] : null;

  return (
    <div id={`intake-item-${item.item_code}`} className="scroll-mt-4 rounded-lg border border-gray-200 bg-white">
      {/* Item-Kopf */}
      <div className="flex items-start gap-2 px-4 pt-3.5 pb-2">
        <span className="text-[11px] font-mono text-gray-400 bg-gray-100 px-1.5 py-0.5 rounded shrink-0 mt-0.5">
          {item.item_code}
        </span>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-gray-800 leading-snug">{item.text}</p>
          {item.help_text && (
            <p className="text-xs text-gray-500 mt-0.5 leading-relaxed">{item.help_text}</p>
          )}
        </div>
        {ui && (
          <span
            className={`shrink-0 inline-flex items-center gap-1.5 text-[11px] font-medium px-2 py-0.5 rounded-full border ${ui.chip}`}
            title="Vom System aus Ihren Angaben abgeleitet – keine Note."
          >
            <span className={`w-1.5 h-1.5 rounded-full ${ui.dot}`} aria-hidden />
            {ui.label}
          </span>
        )}
      </div>

      {/* Fragen */}
      <div className="px-4 pb-3 space-y-4">
        {visibleQuestions.map((q) => (
          <IntakeQuestionRow
            key={q.id}
            question={q}
            state={answers.get(q.id)}
            disabled={disabled}
            onAnswer={onAnswer}
          />
        ))}
        {hiddenCount > 0 && (
          <p className="text-xs text-gray-400 italic">
            {hiddenCount} weitere {hiddenCount === 1 ? "Frage entfällt" : "Fragen entfallen"}, da nicht angeboten.
          </p>
        )}
      </div>

      {/* Konkrete nächste Schritte bei Handlungsbedarf */}
      {isGap && (
        <div className="border-t border-gray-100 bg-gray-50/60 px-4 py-3 rounded-b-lg">
          {hints.length > 0 && (
            <ul className="mb-2 space-y-1">
              {hints.map((h, i) => (
                <li key={i} className="flex items-start gap-1.5 text-xs text-gray-600">
                  <svg className="w-3.5 h-3.5 mt-0.5 shrink-0 text-petrol-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                  </svg>
                  <span>
                    <span className="font-medium text-gray-700">
                      {h.kind === "nachweis" ? "Nachweis: " : "Empfehlung: "}
                    </span>
                    {h.target}
                  </span>
                </li>
              ))}
            </ul>
          )}
          {/* Passende Vorlagen (wiederverwendet aus der Lückenliste) */}
          <GapTemplateActions qbKey={qbKey} itemCode={item.item_code} assessmentId={assessmentId} />
        </div>
      )}
    </div>
  );
}

// ─── Einzelne Frage ────────────────────────────────────────────────────────────

interface IntakeQuestionRowProps {
  question: IntakeItem["questions"][number];
  state?: IntakeAnswerState;
  disabled?: boolean;
  onAnswer: (questionId: number, optionIds: number[], freetext: string | null) => void;
}

function IntakeQuestionRow({ question, state, disabled, onAnswer }: IntakeQuestionRowProps) {
  const selected = state?.selected_option_ids ?? [];
  const isMulti = question.input_kind === "multi";
  const hasFreetext = question.input_kind === "freetext_struct";

  function toggle(opt: IntakeOption) {
    if (disabled) return;
    let next: number[];
    if (isMulti) {
      next = selected.includes(opt.id)
        ? selected.filter((id) => id !== opt.id)
        : [...selected, opt.id];
    } else {
      next = selected.includes(opt.id) ? [] : [opt.id];
    }
    onAnswer(question.id, next, state?.freetext ?? null);
  }

  return (
    <fieldset className="border-0 p-0 m-0">
      <legend className="text-sm text-gray-700 font-medium mb-1.5 flex items-start gap-1">
        <span>{question.prompt}</span>
        {question.help_text && <InfoTooltip text={question.help_text} />}
      </legend>

      {question.options.length > 0 && (
        <div className="flex flex-wrap gap-1.5" role={isMulti ? "group" : "radiogroup"}>
          {question.options.map((opt) => {
            const active = selected.includes(opt.id);
            return (
              <button
                key={opt.id}
                type="button"
                role={isMulti ? "checkbox" : "radio"}
                aria-checked={active}
                disabled={disabled}
                onClick={() => toggle(opt)}
                title={opt.helptext ?? undefined}
                className={`min-h-[40px] text-left text-sm px-3 py-1.5 rounded-lg border transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta disabled:opacity-60 disabled:cursor-not-allowed ${
                  active
                    ? "border-cta bg-petrol-50 text-petrol-900 font-medium ring-1 ring-cta"
                    : "border-gray-300 bg-white text-gray-700 hover:border-petrol-300 hover:bg-gray-50"
                }`}
              >
                <span className="inline-flex items-center gap-1.5">
                  <span
                    className={`w-3.5 h-3.5 border flex items-center justify-center shrink-0 ${
                      isMulti ? "rounded-[4px]" : "rounded-full"
                    } ${active ? "border-cta bg-cta" : "border-gray-400 bg-white"}`}
                    aria-hidden
                  >
                    {active && (
                      <svg className="w-2.5 h-2.5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                      </svg>
                    )}
                  </span>
                  {opt.label}
                </span>
              </button>
            );
          })}
        </div>
      )}

      {/* Selected option helptext (kontextueller Hinweis) */}
      {(() => {
        const sel = question.options.filter((o) => selected.includes(o.id) && o.helptext);
        if (sel.length === 0) return null;
        return (
          <p className="mt-1.5 text-xs text-gray-500 leading-relaxed">{sel[0].helptext}</p>
        );
      })()}

      {hasFreetext && (
        <textarea
          defaultValue={state?.freetext ?? ""}
          disabled={disabled}
          onBlur={(e) => {
            const val = e.target.value.trim();
            if ((state?.freetext ?? "") !== val) {
              onAnswer(question.id, selected, val || null);
            }
          }}
          rows={2}
          placeholder="Optional: kurze Beschreibung / Notiz …"
          className="mt-2 w-full border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-cta disabled:opacity-60"
        />
      )}
    </fieldset>
  );
}
