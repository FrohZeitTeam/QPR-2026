/**
 * API-Client + Typen für den KI-Fachgespräch-Simulator (Projekt P8).
 *
 * Dünner Wrapper über apiFetch. Alle Aufrufe sind org-scoped (Backend erzwingt
 * Tenant-Isolation). Der Übungs-Disclaimer wird in jeder Antwort mitgeliefert
 * und in der UI dauerhaft angezeigt.
 */

import { apiFetch } from "@/lib/api";

export type FgMode = "einfach" | "standard" | "streng";
export type FgBewertung =
  | "A"
  | "B"
  | "C"
  | "D"
  | "binaer_ja"
  | "binaer_nein"
  | "freitext"
  | "offen";

export interface FgQbOption {
  qb_key: string;
  qb_title: string;
  bewertungstyp: string;
}

export interface FgModeOption {
  key: FgMode;
  label: string;
}

export interface FgOptions {
  pruefteil: string;
  qbs: FgQbOption[];
  modes: FgModeOption[];
  disclaimer: string;
}

export interface FgFeedbackJson {
  luecken?: string[];
  staerken?: string[];
  quelle_item_code?: string | null;
  disclaimer?: string;
}

export interface FgTurn {
  id: number;
  seq: number;
  item_code: string | null;
  frage: string;
  antwort: string | null;
  bewertung: FgBewertung | null;
  feedback: string | null;
  feedback_json: FgFeedbackJson | null;
  created_at: string;
}

export interface FgSessionSummary {
  id: number;
  qb_key: string;
  pruefteil: string;
  mode: string;
  status: string;
  created_at: string;
  closed_at: string | null;
}

export interface FgSessionDetail extends FgSessionSummary {
  facts_snapshot: Record<string, unknown> | null;
  summary_json: Record<string, unknown> | null;
  turns: FgTurn[];
  disclaimer: string;
}

export interface FgStartResponse {
  session: FgSessionSummary;
  frage: FgTurn;
  disclaimer: string;
}

export interface FgAnswerResponse {
  bewerteter_turn: FgTurn;
  naechste_frage: FgTurn | null;
  abgeschlossen: boolean;
  disclaimer: string;
}

export interface FgFinishResponse {
  summary: Record<string, unknown>;
  disclaimer: string;
}

export function getOptions() {
  return apiFetch<FgOptions>("/api/fachgespraech/optionen");
}

export function startSession(qb_key: string, mode: FgMode) {
  return apiFetch<FgStartResponse>("/api/fachgespraech/sessions", {
    method: "POST",
    body: JSON.stringify({ qb_key, mode }),
  });
}

export function listSessions() {
  return apiFetch<FgSessionSummary[]>("/api/fachgespraech/sessions");
}

export function getSession(id: number) {
  return apiFetch<FgSessionDetail>(`/api/fachgespraech/sessions/${id}`);
}

export function submitAnswer(id: number, antwort: string) {
  return apiFetch<FgAnswerResponse>(`/api/fachgespraech/sessions/${id}/antwort`, {
    method: "POST",
    body: JSON.stringify({ antwort }),
  });
}

export function finishSession(id: number) {
  return apiFetch<FgFinishResponse>(`/api/fachgespraech/sessions/${id}/abschluss`, {
    method: "POST",
  });
}

export function deleteSession(id: number) {
  return apiFetch<void>(`/api/fachgespraech/sessions/${id}`, { method: "DELETE" });
}

// ─── Ampel-Mapping (Bewertung → Badge-Ton + Label) ──────────────────────────────

import type { BadgeTone } from "@/components/ui";

export function bewertungTone(b: FgBewertung | null): BadgeTone {
  switch (b) {
    case "A":
    case "binaer_ja":
      return "green";
    case "B":
      return "yellow";
    case "C":
      return "orange";
    case "D":
    case "binaer_nein":
      return "red";
    case "freitext":
      return "petrol";
    default:
      return "gray";
  }
}

/**
 * Kurz-Label für den Inline-Eval-Chip unter der Antwort (Mockup #120):
 * grün „sicher", gelb „teilweise", orange „lückenhaft", rot „unsicher".
 */
export function bewertungChipLabel(b: FgBewertung | null): string {
  switch (b) {
    case "A":
    case "binaer_ja":
      return "sicher beantwortet";
    case "B":
      return "teilweise";
    case "C":
      return "lückenhaft";
    case "D":
    case "binaer_nein":
      return "unsicher";
    case "freitext":
      return "qualitatives Feedback";
    default:
      return "offen";
  }
}

export function bewertungLabel(b: FgBewertung | null): string {
  switch (b) {
    case "A":
      return "A — keine Auffälligkeit";
    case "B":
      return "B — Auffälligkeit ohne Risiko";
    case "C":
      return "C — Defizit mit Risiko";
    case "D":
      return "D — Defizit mit Folgen";
    case "binaer_ja":
      return "nachgewiesen";
    case "binaer_nein":
      return "nicht nachgewiesen";
    case "freitext":
      return "qualitatives Feedback";
    case "offen":
      return "offen (nicht eingestuft)";
    default:
      return "—";
  }
}
