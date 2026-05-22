"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { GapList } from "@/components/readiness/GapList";
import type { GapsResponse } from "@/lib/types";

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function LueckenPage() {
  const params = useParams();
  const assessmentId = Number(params.id);

  const [gaps, setGaps] = useState<GapsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const data = await apiFetch<GapsResponse>(
        `/api/readiness/assessments/${assessmentId}/gaps`
      );
      setGaps(data);
    } catch (e) {
      setError(
        e instanceof ApiRequestError
          ? e.detail
          : e instanceof Error
          ? e.message
          : "Fehler beim Laden der Lückenliste."
      );
    } finally {
      setLoading(false);
    }
  }, [assessmentId]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="max-w-3xl mx-auto space-y-5">
      {/* Back */}
      <Link
        href={`/readiness/${assessmentId}`}
        className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-[#1A5276] transition-colors"
      >
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
        </svg>
        Zurück zum Readiness-Check
      </Link>

      {/* Header */}
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Lückenliste</h1>
          <p className="text-sm text-gray-500 mt-1">
            Prüfpunkte mit Handlungsbedarf, gruppiert nach Qualitätsbereich.
          </p>
        </div>
        {gaps && (
          <span className="shrink-0 bg-red-100 text-red-700 text-sm font-semibold px-3 py-1.5 rounded-full">
            {gaps.total_gaps} {gaps.total_gaps === 1 ? "Lücke" : "Lücken"}
          </span>
        )}
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="flex items-center justify-center h-48">
          <div className="w-8 h-8 border-4 border-[#2E86C1] border-t-transparent rounded-full animate-spin" />
        </div>
      )}

      {/* Content */}
      {!loading && gaps && (
        <div className="bg-white border border-gray-200 rounded-xl p-6">
          <GapList
            gapsByQb={gaps.gaps_by_qb}
            totalGaps={gaps.total_gaps}
            assessmentId={assessmentId}
          />
        </div>
      )}

      {/* Footer back link */}
      {!loading && (
        <Link
          href={`/readiness/${assessmentId}`}
          className="inline-flex items-center gap-2 px-4 py-2 bg-[#1A5276] text-white text-sm font-medium rounded-lg hover:bg-[#144060] transition-colors"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
          </svg>
          Zur Bearbeitung
        </Link>
      )}
    </div>
  );
}
