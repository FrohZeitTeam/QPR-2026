/**
 * Intake (objektive Bestandsaufnahme) — Typen + typisierte API-Helfer.
 *
 * Additiv neben der Legacy-Checkliste: objektive Fragen mit fragenbezogenen,
 * neutralen Antwortoptionen. Das System leitet aus den Antworten ein Signal ab
 * (stark/teil/offen/nz) und einen Maßnahmenplan mit konkreten nächsten Schritten
 * — der Nutzer benotet sich NICHT selbst.
 */

import { apiFetch } from "@/lib/api";

export type IntakeSignal = "stark" | "teil" | "offen" | "nz";
export type IntakeInputKind = "single" | "multi" | "scale" | "freetext_struct";
export type IntakeActionKind = "dokument" | "prozess" | "nachweis";

export interface IntakeAction {
  action_kind: IntakeActionKind;
  target: string;
}

export interface IntakeOption {
  id: number;
  option_key: string;
  label: string;
  signal: IntakeSignal;
  sort_order: number;
  is_default_nz: boolean;
  helptext: string | null;
  actions: IntakeAction[];
}

export interface IntakeQuestion {
  id: number;
  item_id: number;
  question_key: string;
  prompt: string;
  help_text: string | null;
  input_kind: IntakeInputKind;
  sort_order: number;
  fact_key: string | null;
  required: boolean;
  options: IntakeOption[];
}

export interface IntakeItem {
  item_id: number;
  item_code: string;
  text: string;
  help_text: string | null;
  evidence_hint: string | null;
  questions: IntakeQuestion[];
}

export interface IntakeQbGroup {
  qb_key: string;
  qb_title: string;
  bewertungstyp: string;
  scorable: boolean;
  items: IntakeItem[];
}

export interface IntakeResponse {
  id: number;
  question_id: number;
  selected_option_ids: number[];
  scale_value: number | null;
  freetext: string | null;
  derived_signal: string | null;
  answered_at: string | null;
}

export interface IntakeCatalog {
  assessment_id: number;
  pruefteil: string;
  qbs: IntakeQbGroup[];
  responses: IntakeResponse[];
  migrated_item_count: number;
  total_question_count: number;
}

export interface IntakeMassnahme {
  item_code: string;
  qb_key: string;
  text: string;
  prioritaet: number; // 0 = dringend, 1 = offen, 2 = im Aufbau
  actions: IntakeAction[];
}

/** Stärke mit lesbarem Item-Text (#37). */
export interface IntakeStaerke {
  item_code: string;
  qb_key: string;
  text: string;
}

export interface IntakePlan {
  assessment_id: number;
  qb_ampeln: Record<string, string>;
  overall_ampel: string;
  overall_ampel_reason?: string | null;
  massnahmen: IntakeMassnahme[];
  staerken: IntakeStaerke[];
  answered_questions: number;
  total_questions: number;
}

// ─── API ────────────────────────────────────────────────────────────────────

export function getIntakeCatalog(ref: string) {
  return apiFetch<IntakeCatalog>(`/api/intake/assessments/${ref}/catalog`);
}

export function putIntakeResponse(
  ref: string,
  questionId: number,
  body: { selected_option_ids: number[]; scale_value?: number | null; freetext?: string | null }
) {
  return apiFetch<IntakeResponse>(
    `/api/intake/assessments/${ref}/responses/${questionId}`,
    { method: "PUT", body: JSON.stringify(body) }
  );
}

export function getIntakePlan(ref: string) {
  return apiFetch<IntakePlan>(`/api/intake/assessments/${ref}/plan`);
}

// ─── Signal-Darstellung (konstruktiv, keine Benotung) ─────────────────────────

export const SIGNAL_UI: Record<
  IntakeSignal,
  { label: string; dot: string; chip: string }
> = {
  stark: {
    label: "Gut aufgestellt",
    dot: "bg-green-600",
    chip: "bg-green-50 text-green-800 border-green-200",
  },
  teil: {
    label: "Im Aufbau",
    dot: "bg-amber-500",
    chip: "bg-amber-50 text-amber-800 border-amber-200",
  },
  offen: {
    label: "Wir unterstützen Sie",
    dot: "bg-rose-500",
    chip: "bg-rose-50 text-rose-800 border-rose-200",
  },
  nz: {
    label: "Nicht relevant",
    dot: "bg-gray-300",
    chip: "bg-gray-50 text-gray-600 border-gray-200",
  },
};

const _RANK: Record<string, number> = { stark: 1, teil: 2, offen: 3 };

/** Strengstes Signal gewinnt; nz nur, wenn nichts Gewertetes dabei ist. */
export function aggregateSignals(signals: IntakeSignal[]): IntakeSignal | null {
  const scored = signals.filter((s) => s in _RANK);
  if (scored.length === 0) return signals.length ? "nz" : null;
  return scored.reduce((a, b) => (_RANK[b] > _RANK[a] ? b : a));
}

export const AMPEL_UI: Record<string, { label: string; dot: string; ring: string }> = {
  gruen: { label: "Gut aufgestellt", dot: "bg-green-600", ring: "border-green-300" },
  gelb: { label: "Im Aufbau", dot: "bg-amber-500", ring: "border-amber-300" },
  rot: { label: "Handlungsbedarf", dot: "bg-rose-500", ring: "border-rose-300" },
  grau: { label: "Beschreibend", dot: "bg-gray-300", ring: "border-gray-200" },
};
