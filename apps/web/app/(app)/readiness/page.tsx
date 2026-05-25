"use client";

import { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api";
import { ApiRequestError } from "@/lib/api";
import type { AssessmentListItem } from "@/lib/types";
import { friendlyError } from "@/lib/errors";
import { PageHeader, Button, Badge, Alert, Spinner, EmptyState } from "@/components/ui";
import { VerlaufTrend } from "@/components/readiness/VerlaufTrend";

const CURRENT_YEAR = new Date().getFullYear();
// Auswahl beim Anlegen: Vorjahr bis zwei Jahre voraus (vorausschauende Vorbereitung).
const YEAR_OPTIONS = [CURRENT_YEAR - 1, CURRENT_YEAR, CURRENT_YEAR + 1, CURRENT_YEAR + 2];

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
      className="w-full text-left bg-petrol-50 border border-petrol-300 rounded-xl p-5 hover:border-petrol-500 hover:shadow-sm transition-all group focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-1"
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1.5 flex-wrap">
            <span className="text-xs font-semibold uppercase tracking-wide text-petrol-600">
              Laufender Check
            </span>
            <Badge tone="petrol" dot>
              {statusLabel(assessment.status)}
            </Badge>
            <Badge tone="gray">Prüfjahr {assessment.pruefjahr}</Badge>
          </div>
          <p className="font-semibold text-gray-900 truncate group-hover:text-petrol-700">
            {assessment.title ?? `Readiness-Check #${assessment.id}`}
          </p>
          <p className="text-xs text-gray-500 mt-1">
            Erstellt: {formatDate(assessment.created_at)}
          </p>
        </div>
        <div className="shrink-0 flex items-center">
          <svg
            className="w-5 h-5 text-petrol-500 transition-colors"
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
      className="w-full text-left bg-white border border-gray-200 rounded-lg p-4 hover:border-petrol-300 hover:shadow-sm transition-all group focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-1"
    >
      <div className="flex items-center justify-between gap-4">
        <div className="flex-1 min-w-0">
          <p className="font-medium text-gray-800 truncate group-hover:text-petrol-700 text-sm">
            {assessment.title ?? `Readiness-Check #${assessment.id}`}
          </p>
          <div className="flex items-center gap-3 mt-1.5 flex-wrap">
            <Badge tone={assessment.status === "completed" ? "green" : "gray"}>
              {statusLabel(assessment.status)}
            </Badge>
            <Badge tone="gray">Prüfjahr {assessment.pruefjahr}</Badge>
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
          className="w-4 h-4 text-gray-300 group-hover:text-petrol-500 transition-colors shrink-0"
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
  const [year, setYear] = useState<number>(CURRENT_YEAR);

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
      const created = await apiFetch<AssessmentListItem>("/api/readiness/assessments", {
        method: "POST",
        body: JSON.stringify({ title: `Readiness-Check ${year}`, pruefjahr: year }),
      });
      router.push(`/readiness/${created.public_token}`);
    } catch (e) {
      setError(friendlyError(e, "Fehler beim Erstellen."));
      setCreating(false);
    }
  }

  // Derive in-progress and history assessments
  const inProgressAssessment = assessments.find((a) => a.status === "in_progress") ?? null;
  const historyAssessments = assessments.filter((a) => a.status !== "in_progress");
  const hasInProgress = inProgressAssessment !== null;

  const plusIcon = (
    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
    </svg>
  );

  return (
    <div className="max-w-3xl mx-auto">
      {/* ── Header ────────────────────────────────────────────────────────── */}
      <PageHeader
        title="Readiness-Check"
        description="Überprüfen Sie die Readiness Ihrer Einrichtung für die MD-Qualitätsprüfung."
        actions={
          hasInProgress ? (
            <div className="flex flex-col items-start sm:items-end gap-1">
              <Button
                disabled
                leftIcon={plusIcon}
                title="Es läuft bereits ein Check. Schließen Sie ihn ab, bevor Sie einen neuen starten."
              >
                Neuen Check starten
              </Button>
              <p className="text-xs text-gray-400 max-w-[220px] sm:text-right leading-tight">
                Es läuft bereits ein Check. Schließen Sie ihn ab, bevor Sie einen neuen starten.
              </p>
            </div>
          ) : (
            <div className="flex flex-col items-start sm:items-end gap-1.5">
              <div className="flex items-center gap-2">
                <label htmlFor="pruefjahr" className="text-xs font-medium text-gray-500">
                  Prüfjahr
                </label>
                <select
                  id="pruefjahr"
                  value={year}
                  onChange={(e) => setYear(Number(e.target.value))}
                  disabled={creating || loading}
                  className="text-sm border border-gray-300 rounded-md px-2 py-1.5 bg-white focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
                >
                  {YEAR_OPTIONS.map((y) => (
                    <option key={y} value={y}>
                      {y}
                    </option>
                  ))}
                </select>
                <Button
                  onClick={handleCreate}
                  disabled={creating || loading}
                  loading={creating}
                  leftIcon={creating ? undefined : plusIcon}
                >
                  {creating ? "Wird erstellt …" : "Check starten"}
                </Button>
              </div>
            </div>
          )
        }
      />

      <div className="space-y-6">
        {/* ── Error ─────────────────────────────────────────────────────────── */}
        {error && <Alert tone="error">{error}</Alert>}

        {/* ── Loading ───────────────────────────────────────────────────────── */}
        {loading && (
          <div className="flex items-center justify-center h-48 text-petrol-600">
            <Spinner size={32} />
          </div>
        )}

        {/* ── Empty state (no assessments at all) ───────────────────────────── */}
        {!loading && assessments.length === 0 && !error && (
          <EmptyState
            icon={
              <svg className="w-10 h-10" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            }
            title="Noch kein Readiness-Check vorhanden"
            description="Starten Sie Ihren ersten Check, um die Readiness Ihrer Einrichtung zu ermitteln."
            action={
              <Button onClick={handleCreate} disabled={creating} loading={creating} leftIcon={creating ? undefined : plusIcon}>
                Readiness-Check starten
              </Button>
            }
          />
        )}

        {/* ── Active (in_progress) check ────────────────────────────────────── */}
        {!loading && inProgressAssessment && (
          <section aria-labelledby="active-check-heading" className="space-y-3">
            <h2 id="active-check-heading" className="text-sm font-semibold text-gray-500 uppercase tracking-wide">
              Aktiver Check
            </h2>
            <ActiveCheckCard
              assessment={inProgressAssessment}
              onClick={() => router.push(`/readiness/${inProgressAssessment.public_token}`)}
            />
            <Button
              onClick={() => router.push(`/readiness/${inProgressAssessment.public_token}`)}
              leftIcon={
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M13 9l3 3m0 0l-3 3m3-3H8m13 0a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              }
            >
              Readiness-Check fortsetzen
            </Button>
          </section>
        )}

        {/* ── Jahres-Verlauf / Trend (#Versionierung) ───────────────────────── */}
        {!loading && <VerlaufTrend />}

        {/* ── History (alle Checks) ─────────────────────────────────────────── */}
        {!loading && historyAssessments.length > 0 && (
          <section aria-labelledby="history-heading" className="space-y-3">
            <h2 id="history-heading" className="text-sm font-semibold text-gray-500 uppercase tracking-wide">
              Alle Checks
            </h2>
            <div className="space-y-2">
              {historyAssessments.map((a) => (
                <HistoryCard
                  key={a.id}
                  assessment={a}
                  onClick={() => router.push(`/readiness/${a.public_token}`)}
                />
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
