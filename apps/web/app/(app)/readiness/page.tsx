"use client";

import { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api";
import { ApiRequestError } from "@/lib/api";
import type { AssessmentListItem } from "@/lib/types";
import { friendlyError } from "@/lib/errors";

// ─── Helpers ──────────────────────────────────────────────────────────────────

function statusLabel(status: string) {
  if (status === "in_progress") return "In Bearbeitung";
  if (status === "completed") return "Abgeschlossen";
  if (status === "archived") return "Archiviert";
  return status;
}

function formatDate(iso: string) {
  return new Intl.DateTimeFormat("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(new Date(iso));
}

// ─── ActiveCheckCard ──────────────────────────────────────────────────────────

function ActiveCheckCard({
  assessment,
  onClick,
}: {
  assessment: AssessmentListItem;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="w-full text-left bg-[#eaf4fb] border border-[#2E86C1]/40 rounded-xl p-5 hover:border-[#2E86C1] hover:shadow-sm transition-all group"
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1 flex-wrap">
            <span className="text-xs font-semibold uppercase tracking-wide text-[#2E86C1]">
              Laufender Check
            </span>
            <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-blue-100 text-[#1A5276]">
              {statusLabel(assessment.status)}
            </span>
          </div>
          <p className="font-semibold text-gray-900 truncate group-hover:text-[#1A5276]">
            {assessment.title ?? `Readiness-Check #${assessment.id}`}
          </p>
          <p className="text-xs text-gray-500 mt-1">
            Erstellt: {formatDate(assessment.created_at)}
          </p>
        </div>
        <div className="shrink-0 flex items-center">
          <svg
            className="w-5 h-5 text-[#2E86C1] transition-colors"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={1.5}
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
          </svg>
        </div>
      </div>
    </button>
  );
}

// ─── HistoryCard ──────────────────────────────────────────────────────────────

function HistoryCard({
  assessment,
  onClick,
}: {
  assessment: AssessmentListItem;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="w-full text-left bg-white border border-gray-200 rounded-lg p-4 hover:border-[#2E86C1]/50 hover:shadow-sm transition-all group"
    >
      <div className="flex items-center justify-between gap-4">
        <div className="flex-1 min-w-0">
          <p className="font-medium text-gray-800 truncate group-hover:text-[#1A5276] text-sm">
            {assessment.title ?? `Readiness-Check #${assessment.id}`}
          </p>
          <div className="flex items-center gap-3 mt-1 flex-wrap">
            <span
              className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                assessment.status === "completed"
                  ? "bg-green-100 text-green-700"
                  : "bg-gray-100 text-gray-600"
              }`}
            >
              {statusLabel(assessment.status)}
            </span>
            <span className="text-xs text-gray-400">
              Erstellt: {formatDate(assessment.created_at)}
            </span>
            {assessment.completed_at && (
              <span className="text-xs text-gray-400">
                Abgeschlossen: {formatDate(assessment.completed_at)}
              </span>
            )}
          </div>
        </div>
        <svg
          className="w-4 h-4 text-gray-300 group-hover:text-[#2E86C1] transition-colors shrink-0"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={1.5}
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
        </svg>
      </div>
    </button>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function ReadinessPage() {
  const router = useRouter();
  const [assessments, setAssessments] = useState<AssessmentListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAssessments = useCallback(async () => {
    try {
      setError(null);
      const list = await apiFetch<AssessmentListItem[]>("/api/readiness/assessments");
      // Sort: in_progress first, then by updated_at descending
      const sorted = [...list].sort((a, b) => {
        if (a.status === "in_progress" && b.status !== "in_progress") return -1;
        if (b.status === "in_progress" && a.status !== "in_progress") return 1;
        return new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime();
      });
      setAssessments(sorted);
    } catch (e) {
      setError(
        e instanceof ApiRequestError
          ? e.detail
          : e instanceof Error
          ? e.message
          : "Fehler beim Laden der Assessments."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAssessments();
  }, [loadAssessments]);

  async function handleCreate() {
    setCreating(true);
    setError(null);
    try {
      const now = new Intl.DateTimeFormat("de-DE", {
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
      }).format(new Date());
      const created = await apiFetch<AssessmentListItem>("/api/readiness/assessments", {
        method: "POST",
        body: JSON.stringify({ title: `Readiness-Check ${now}` }),
      });
      router.push(`/readiness/${created.id}`);
    } catch (e) {
      setError(friendlyError(e, "Fehler beim Erstellen."));
      setCreating(false);
    }
  }

  // Derive in-progress and history assessments
  const inProgressAssessment = assessments.find((a) => a.status === "in_progress") ?? null;
  const historyAssessments = assessments.filter((a) => a.status !== "in_progress");
  const hasInProgress = inProgressAssessment !== null;

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* ── Header ────────────────────────────────────────────────────────── */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Readiness-Check</h1>
          <p className="text-sm text-gray-500 mt-1">
            Überprüfen Sie die Readiness Ihrer Einrichtung für die MD-Qualitätsprüfung.
          </p>
        </div>

        {hasInProgress ? (
          /* Disabled new-check button with explanation tooltip */
          <div className="shrink-0 flex flex-col items-end gap-1">
            <button
              type="button"
              disabled
              title="Es läuft bereits ein Check. Schließen Sie ihn ab, bevor Sie einen neuen starten."
              className="inline-flex items-center gap-2 px-4 py-2 bg-gray-100 text-gray-400 text-sm font-medium rounded-lg cursor-not-allowed shrink-0"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
              </svg>
              Neuen Check starten
            </button>
            <p className="text-xs text-gray-400 max-w-[220px] text-right leading-tight">
              Es läuft bereits ein Check. Schließen Sie ihn ab, bevor Sie einen neuen starten.
            </p>
          </div>
        ) : (
          <button
            type="button"
            onClick={handleCreate}
            disabled={creating || loading}
            className="inline-flex items-center gap-2 px-4 py-2 bg-[#1A5276] text-white text-sm font-medium rounded-lg hover:bg-[#144060] transition-colors disabled:opacity-60 disabled:cursor-not-allowed shrink-0"
          >
            {creating ? (
              <>
                <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                Wird erstellt…
              </>
            ) : (
              <>
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
                </svg>
                Neuen Readiness-Check starten
              </>
            )}
          </button>
        )}
      </div>

      {/* ── Error ─────────────────────────────────────────────────────────── */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* ── Loading ───────────────────────────────────────────────────────── */}
      {loading && (
        <div className="flex items-center justify-center h-48">
          <div className="w-8 h-8 border-4 border-[#2E86C1] border-t-transparent rounded-full animate-spin" />
        </div>
      )}

      {/* ── Empty state (no assessments at all) ───────────────────────────── */}
      {!loading && assessments.length === 0 && !error && (
        <div className="text-center py-16 bg-white border border-dashed border-gray-300 rounded-xl">
          <div className="w-12 h-12 rounded-full bg-[#eaf0f6] flex items-center justify-center mx-auto mb-4">
            <svg className="w-6 h-6 text-[#1A5276]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <p className="text-gray-700 font-semibold">Noch kein Readiness-Check vorhanden</p>
          <p className="text-gray-500 text-sm mt-1 mb-5">
            Starten Sie Ihren ersten Check, um die Readiness Ihrer Einrichtung zu ermitteln.
          </p>
          <button
            type="button"
            onClick={handleCreate}
            disabled={creating}
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-[#1A5276] text-white text-sm font-medium rounded-lg hover:bg-[#144060] transition-colors disabled:opacity-60"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
            </svg>
            Readiness-Check starten
          </button>
        </div>
      )}

      {/* ── Active (in_progress) check ────────────────────────────────────── */}
      {!loading && inProgressAssessment && (
        <section aria-labelledby="active-check-heading" className="space-y-3">
          <h2 id="active-check-heading" className="text-sm font-semibold text-gray-500 uppercase tracking-wide">
            Aktiver Check
          </h2>
          <ActiveCheckCard
            assessment={inProgressAssessment}
            onClick={() => router.push(`/readiness/${inProgressAssessment.id}`)}
          />
          <button
            type="button"
            onClick={() => router.push(`/readiness/${inProgressAssessment.id}`)}
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-[#1A5276] text-white text-sm font-medium rounded-lg hover:bg-[#144060] transition-colors"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M13 9l3 3m0 0l-3 3m3-3H8m13 0a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            Readiness-Check fortsetzen
          </button>
        </section>
      )}

      {/* ── History ───────────────────────────────────────────────────────── */}
      {!loading && historyAssessments.length > 0 && (
        <section aria-labelledby="history-heading" className="space-y-3">
          <h2 id="history-heading" className="text-sm font-semibold text-gray-500 uppercase tracking-wide">
            Verlauf
          </h2>
          <div className="space-y-2">
            {historyAssessments.map((a) => (
              <HistoryCard
                key={a.id}
                assessment={a}
                onClick={() => router.push(`/readiness/${a.id}`)}
              />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
