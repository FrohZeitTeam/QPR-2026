"use client";

/**
 * IntakeBlock — rendert EIN intake-Item (objektive Bestandsaufnahme): seine
 * Fragen mit fragenbezogenen, neutralen Antwortoptionen. Der Nutzer benotet sich
 * NICHT — er beschreibt den Ist-Stand; das System leitet daraus ein Signal ab und
 * schlägt bei Bedarf konkrete nächste Schritte (Vorlage/Prozess/Nachweis) vor.
 */

import { useMemo, useState } from "react";
import { InfoTooltip } from "@/components/ui/InfoTooltip";
import { GapTemplateActions } from "@/components/readiness/GapTemplateActions";

// Deutsche Abkürzungen, deren Punkt KEIN Satzende ist (sonst Titel wie „… bzw.").
const _ABBR = new Set([
  "bzw", "ggf", "ggfs", "inkl", "etc", "ca", "evtl", "vgl", "sog", "insb",
  "max", "min", "Nr", "Abs", "Art", "Bsp", "z", "B", "d", "h", "u", "a", "o",
  "Ä", "i", "S", "Tel", "Dr", "ff", "bspw", "ggü", "u.U", "z.T",
]);

/** Kurzer, lesbarer Titel aus dem (langen, amtlichen) Item-Text.
 * Bevorzugt die erste echte Frage (?); Satzpunkt nur als Ende werten, wenn das
 * Wort davor KEINE Abkürzung ist und danach Großschreibung/Ende folgt. */
function shortTitle(text: string): string {
  const t = (text || "").trim();
  if (!t) return t;
  const qm = t.indexOf("?");
  let dotEnd = -1;
  for (let i = 0; i < t.length; i++) {
    if (t[i] !== ".") continue;
    const w = t.slice(0, i).match(/([A-Za-zÄÖÜäöüß]+)$/);
    if (w && _ABBR.has(w[1])) continue; // Abkürzung → kein Satzende
    const after = t.slice(i + 1);
    if (after === "" || /^\s+[A-ZÄÖÜ0-9]/.test(after)) {
      dotEnd = i;
      break;
    }
  }
  let end = -1;
  if (qm !== -1 && (dotEnd === -1 || qm < dotEnd)) end = qm;
  else if (dotEnd !== -1) end = dotEnd;
  let s = end !== -1 ? t.slice(0, end + 1) : t;
  if (s.length > 130) s = s.slice(0, 127).trimEnd() + "…";
  return s;
}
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
  /**
   * Issue #234: signalisiert Freetext-Tipp-Aktivität (ungespeicherter Entwurf
   * in einer Textarea). `pending=true` beim ersten Input, `false` bei Blur/Save.
   * Wird vom Parent für die "Unsaved Changes"-Warnung verwendet.
   */
  onFreetextDraftChange?: (questionId: number, pending: boolean) => void;
}

export function IntakeBlock({
  item,
  qbKey,
  assessmentId,
  answers,
  disabled,
  onAnswer,
  onFreetextDraftChange,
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

  // Issue #59: Badge in eingeklappter Kopfzeile, wenn Freetext ("Eigener Weg / Beleg") gesetzt.
  const hasAnyFreetext = useMemo(
    () => item.questions.some((q) => !!answers.get(q.id)?.freetext),
    [item.questions, answers]
  );

  const answeredCount = useMemo(
    () =>
      visibleQuestions.filter((q) => {
        const st = answers.get(q.id);
        return (st?.selected_option_ids?.length ?? 0) > 0 || !!st?.freetext;
      }).length,
    [visibleQuestions, answers]
  );
  const fullyAnswered = visibleQuestions.length > 0 && answeredCount >= visibleQuestions.length;

  // „Fertig & gut" startet eingeklappt (weniger Scrollen); Lücken/Offenes bleiben offen.
  const [open, setOpen] = useState<boolean>(() => !fullyAnswered || isGap);
  const [showOfficial, setShowOfficial] = useState(false);

  const title = shortTitle(item.text);
  const officialText = [
    item.text,
    item.help_text,
    item.evidence_hint ? `Nachweis: ${item.evidence_hint}` : null,
  ]
    .filter(Boolean)
    .join("\n\n");

  return (
    <div id={`intake-item-${item.item_code}`} className="scroll-mt-24 rounded-lg border border-gray-200 bg-white">
      {/* Item-Kopf — klappbar (kurzer Titel statt amtlichem Textblock) */}
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        className="w-full flex items-center gap-2 px-4 py-3 text-left hover:bg-gray-50 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta rounded-lg"
      >
        <span className="text-[11px] font-mono text-gray-400 bg-gray-100 px-1.5 py-0.5 rounded shrink-0">
          {item.item_code}
        </span>
        <span className="flex-1 min-w-0 text-sm font-semibold text-gray-800 leading-snug">{title}</span>
        {/* Issue #59: Freetext-Badge ("Eigener Weg / Beleg" gesetzt) */}
        {hasAnyFreetext && (
          <span
            title="Eigener Weg / Beleg hinterlegt"
            aria-label="Eigener Weg / Beleg hinterlegt"
            className="shrink-0 inline-flex items-center gap-1 text-[11px] font-medium px-1.5 py-0.5 rounded-full bg-petrol-50 text-petrol-700 border border-petrol-200"
          >
            <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden>
              <path strokeLinecap="round" strokeLinejoin="round" d="M15.232 5.232l3.536 3.536M9 13l6.586-6.586a2 2 0 112.828 2.828L11.828 15.828A2 2 0 0111 16.414V19h2.586a2 2 0 001.414-.586l.828-.828" />
            </svg>
            <span className="hidden sm:inline">Beleg</span>
          </span>
        )}
        {ui && (
          <span
            className={`shrink-0 inline-flex items-center gap-1.5 text-[11px] font-medium px-2 py-0.5 rounded-full border ${ui.chip}`}
            title="Vom System aus Ihren Angaben abgeleitet – keine Note."
          >
            <span className={`w-1.5 h-1.5 rounded-full ${ui.dot}`} aria-hidden />
            <span className="hidden sm:inline">{ui.label}</span>
          </span>
        )}
        <svg
          className={`w-4 h-4 text-gray-400 shrink-0 transition-transform ${open ? "rotate-180" : ""}`}
          fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {open && (
        <div className="px-4 pb-3 pt-1 space-y-4 border-t border-gray-100">
          {/* Fragen (in einfacher Sprache) */}
          {visibleQuestions.map((q) => (
            <IntakeQuestionRow
              key={q.id}
              question={q}
              state={answers.get(q.id)}
              disabled={disabled}
              onAnswer={onAnswer}
              onFreetextDraftChange={onFreetextDraftChange}
            />
          ))}
          {hiddenCount > 0 && (
            <p className="text-xs text-gray-400 italic">
              {hiddenCount} weitere {hiddenCount === 1 ? "Frage entfällt" : "Fragen entfallen"}, da nicht angeboten.
            </p>
          )}

          {/* Amtlicher Prüftext nur auf Wunsch — entlastet die Ansicht */}
          <div>
            <button
              type="button"
              onClick={() => setShowOfficial((s) => !s)}
              className="inline-flex items-center gap-1 text-xs text-gray-400 hover:text-gray-600 transition-colors"
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              Amtlicher Prüftext {showOfficial ? "ausblenden" : "anzeigen"}
            </button>
            {showOfficial && (
              <p className="mt-1.5 text-xs text-gray-500 leading-relaxed whitespace-pre-line bg-gray-50 border border-gray-100 rounded-lg px-3 py-2">
                {officialText}
              </p>
            )}
          </div>

          {/* Konkrete nächste Schritte bei Handlungsbedarf */}
          {isGap && (
            <div className="border-t border-gray-100 bg-gray-50/60 -mx-4 px-4 py-3 -mb-3 rounded-b-lg">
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
              <GapTemplateActions qbKey={qbKey} itemCode={item.item_code} assessmentId={assessmentId} />
            </div>
          )}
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
  onFreetextDraftChange?: (questionId: number, pending: boolean) => void;
}

function IntakeQuestionRow({ question, state, disabled, onAnswer, onFreetextDraftChange }: IntakeQuestionRowProps) {
  const selected = state?.selected_option_ids ?? [];
  const isMulti = question.input_kind === "multi";
  const hasFreetext = question.input_kind === "freetext_struct";
  const [showSpecify, setShowSpecify] = useState<boolean>(!!state?.freetext);

  function saveFreetext(val: string) {
    const v = val.trim();
    // Entwurfs-Status zurücksetzen, sobald Blur stattgefunden hat.
    onFreetextDraftChange?.(question.id, false);
    if ((state?.freetext ?? "") !== v) onAnswer(question.id, selected, v || null);
  }

  function markDraft(val: string) {
    // Pending, wenn aktueller Wert vom gespeicherten Stand abweicht.
    const v = val;
    const saved = state?.freetext ?? "";
    onFreetextDraftChange?.(question.id, v !== saved);
  }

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
        <div className="space-y-1.5" role={isMulti ? "group" : "radiogroup"}>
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
                className={`w-full flex items-start gap-2 text-left text-sm px-3 py-2 rounded-lg border transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta disabled:opacity-60 disabled:cursor-not-allowed ${
                  active
                    ? "border-cta bg-petrol-50 text-petrol-900 font-medium ring-1 ring-cta"
                    : "border-gray-300 bg-white text-gray-700 hover:border-petrol-300 hover:bg-gray-50"
                }`}
              >
                <span
                  className={`mt-0.5 w-3.5 h-3.5 border flex items-center justify-center shrink-0 ${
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
                {/* Label umbricht vollständig — keine Abschneidung mehr bei langen Optionen */}
                <span className="flex-1 min-w-0 leading-snug">{opt.label}</span>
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

      {hasFreetext ? (
        <textarea
          defaultValue={state?.freetext ?? ""}
          disabled={disabled}
          onChange={(e) => markDraft(e.target.value)}
          onBlur={(e) => saveFreetext(e.target.value)}
          rows={2}
          placeholder="Optional: kurze Beschreibung / Notiz …"
          className="mt-2 w-full border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-cta disabled:opacity-60"
        />
      ) : (
        // Optional: konkreten Weg / Beleg angeben → individualisiert die Prüfungsmappe.
        <div className="mt-2">
          {showSpecify ? (
            <div>
              <label className="block text-[11px] text-gray-500 mb-1 leading-relaxed">
                Eigener Weg / Beleg (optional): z. B. eigenes Dokument, Ihre Pflegesoftware, eine
                QPR-Vorlage – oder warum es bei Ihnen anders gelöst ist. Fließt in Ihre individuelle Mappe ein.
              </label>
              <textarea
                defaultValue={state?.freetext ?? ""}
                disabled={disabled}
                autoFocus={!state?.freetext}
                onChange={(e) => markDraft(e.target.value)}
                onBlur={(e) => saveFreetext(e.target.value)}
                rows={2}
                placeholder="z. B. läuft über unsere Pflegesoftware … / eigenes Formular … / QPR-Vorlage genutzt"
                className="w-full border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-cta disabled:opacity-60"
              />
            </div>
          ) : (
            !disabled && (
              <button
                type="button"
                onClick={() => setShowSpecify(true)}
                className="inline-flex items-center gap-1 text-xs text-petrol-700 hover:underline"
              >
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
                </svg>
                Eigener Weg / Beleg angeben
              </button>
            )
          )}
        </div>
      )}
    </fieldset>
  );
}
