"use client";

import { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api";
import { ApiRequestError } from "@/lib/api";
import type { AssessmentListItem, AssessmentDetail } from "@/lib/types";
import { friendlyError } from "@/lib/errors";
import { PageHeader, Button, Badge, Alert, Spinner, EmptyState } from "@/components/ui";
import { VerlaufTrend } from "@/components/readiness/VerlaufTrend";
import { ProgressRing } from "@/components/illustrations/ProgressRing";
import { GrowthPlant } from "@/components/illustrations/GrowthPlant";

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
  detail,
  onClick,
}: {
  assessment: AssessmentListItem;
  detail: AssessmentDetail | null;
  onClick: () => void;
}) {
  const pct =
    detail && detail.total_items > 0
      ? Math.round((detail.total_answered / detail.total_items) * 100)
      : null;
  return (
    <div className="rounded-2xl border border-petrol-200 bg-white p-6 shadow-sm">
      <div className="flex flex-col items-center gap-6 sm:flex-row sm:items-center">
        {pct !== null && <ProgressRing percent={pct} size={132} className="shrink-0" />}
        <div className="min-w-0 flex-1">
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <Badge tone="petrol" dot>{statusLabel(assessment.status)}</Badge>
            <Badge tone="gray">Prüfjahr {assessment.pruefjahr}</Badge>
          </div>
          <p className="text-lg font-bold text-petrol-900">
            {assessment.title ?? `Readiness-Check ${assessment.pruefjahr}`}
          </p>
          <p className="mt-1 text-xs text-gray-500">
            Erstellt: {formatDate(assessment.created_at)} · zuletzt bearbeitet:{" "}
            {formatDate(assessment.updated_at)}
            {detail && detail.total_items > 0
              ? ` · ${detail.total_answered} / ${detail.total_items} Prüfpunkte`
              : ""}
          </p>
          <Button
            onClick={onClick}
            className="mt-4"
            rightIcon={
              <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
              </svg>
            }
          >
            Readiness-Check fortsetzen
          </Button>
        </div>
        <div className="hidden shrink-0 self-end sm:block">
          <GrowthPlant progress={pct ?? 10} size={110} sway />
        </div>
      </div>
    </div>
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
  // Issue #107: Karte darf NICHT als „Fortsetzen"-CTA wirken — abgeschlossene
  // Checks sind read-only. Optisch gedämpfter Look + Tooltip auf der ganzen Karte.
  const isAbgeschlossen = assessment.status === "completed";
  const readOnlyTitle = isAbgeschlossen
    ? "Abgeschlossener Check — nur zum Ansehen (read-only). Für Änderungen bitte einen neuen Check starten."
    : "Archivierter Check — nur zum Ansehen (read-only).";
  return (
    <button
      type="button"
      onClick={onClick}
      title={readOnlyTitle}
      aria-label={`${assessment.title ?? `Readiness-Check ${assessment.pruefjahr}`} — ${readOnlyTitle}`}
      className="w-full text-left bg-gray-50 border border-gray-200 rounded-lg p-4 hover:border-petrol-300 hover:bg-white hover:shadow-sm transition-all group focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-1"
    >
      <div className="flex items-center gap-4">
        {/* Schloss: abgeschlossene/archivierte Checks sind nur ansehbar (read-only) */}
        <span
          className="grid h-9 w-9 flex-none place-items-center rounded-lg bg-gray-200 text-gray-500"
          title={readOnlyTitle}
        >
          <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.6}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 11v3m-6-3a2 2 0 012-2h8a2 2 0 012 2v6a2 2 0 01-2 2H8a2 2 0 01-2-2v-6zm2-2V7a4 4 0 118 0v2" />
          </svg>
        </span>
        <div className="flex-1 min-w-0">
          <p className="truncate text-sm font-semibold text-gray-700 group-hover:text-petrol-700">
            {assessment.title ?? `Readiness-Check ${assessment.pruefjahr}`}
          </p>
          <div className="mt-1.5 flex flex-wrap items-center gap-2">
            <Badge tone={isAbgeschlossen ? "green" : "gray"}>
              {statusLabel(assessment.status)}
            </Badge>
            <Badge tone="gray">Prüfjahr {assessment.pruefjahr}</Badge>
            <span
              className="inline-flex items-center gap-1 rounded-md bg-amber-50 px-1.5 py-0.5 text-xs font-medium text-amber-700 ring-1 ring-amber-200"
              title={readOnlyTitle}
            >
              <svg className="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 11v3m-6-3a2 2 0 012-2h8a2 2 0 012 2v6a2 2 0 01-2 2H8a2 2 0 01-2-2v-6zm2-2V7a4 4 0 118 0v2" />
              </svg>
              Nur Ansicht
            </span>
            <span className="text-xs text-gray-400">
              {assessment.completed_at
                ? `Abgeschlossen: ${formatDate(assessment.completed_at)}`
                : `Erstellt: ${formatDate(assessment.created_at)}`}
            </span>
          </div>
        </div>
        {/* Bewusst KEIN CTA-Look (keine Primärfarbe, kein „weiter"-Pfeil): „Ansehen" statt „Fortsetzen". */}
        <span
          className="flex shrink-0 items-center gap-1 text-sm font-medium text-gray-500 group-hover:text-petrol-700"
          title={readOnlyTitle}
        >
          <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
            <path strokeLinecap="round" strokeLinejoin="round" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
          </svg>
          Ansehen
        </span>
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
  const [checkTitle, setCheckTitle] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [year, setYear] = useState<number>(CURRENT_YEAR);
  const [activeDetail, setActiveDetail] = useState<AssessmentDetail | null>(null);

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

  // Detail des laufenden Checks für den Bearbeitungsstand-Ring im Aktiv-Karten-Hero.
  useEffect(() => {
    const active = assessments.find((a) => a.status === "in_progress");
    if (!active) {
      setActiveDetail(null);
      return;
    }
    let cancelled = false;
    apiFetch<AssessmentDetail>(`/api/readiness/assessments/${active.id}`)
      .then((d) => {
        if (!cancelled) setActiveDetail(d);
      })
      .catch(() => {
        if (!cancelled) setActiveDetail(null);
      });
    return () => {
      cancelled = true;
    };
  }, [assessments]);

  async function handleCreate() {
    setCreating(true);
    setError(null);
    try {
      const created = await apiFetch<AssessmentListItem>("/api/readiness/assessments", {
        method: "POST",
        body: JSON.stringify({
          title: checkTitle.trim() || `MD-Vorbereitung ${year}`,
          pruefjahr: year,
        }),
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
              <div className="flex flex-wrap items-center gap-2">
                <input
                  type="text"
                  value={checkTitle}
                  onChange={(e) => setCheckTitle(e.target.value)}
                  placeholder={`Bezeichnung, z. B. MD-Vorbereitung ${year}`}
                  maxLength={200}
                  aria-label="Bezeichnung des Checks"
                  className="w-56 rounded-md border border-gray-300 px-2.5 py-1.5 text-sm focus:border-cta focus:outline-none"
                />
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
              detail={activeDetail}
              onClick={() => router.push(`/readiness/${inProgressAssessment.public_token}`)}
            />
          </section>
        )}

        {/* ── Jahres-Verlauf / Trend (#Versionierung) ───────────────────────── */}
        {!loading && <VerlaufTrend />}

        {/* ── History (alle Checks) ─────────────────────────────────────────── */}
        {!loading && historyAssessments.length > 0 && (
          <section aria-labelledby="history-heading" className="space-y-3">
            <div className="flex items-center gap-2">
              <h2
                id="history-heading"
                className="text-sm font-semibold text-gray-500 uppercase tracking-wide"
                title="Abgeschlossene und archivierte Checks — nur zum Ansehen (read-only)."
              >
                Alle Checks
              </h2>
              <span
                className="inline-flex items-center gap-1 rounded-md bg-gray-100 px-1.5 py-0.5 text-[11px] font-medium text-gray-500"
                title="Diese Karten sind read-only. Zum Bearbeiten einen neuen Check starten."
              >
                <svg className="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 11v3m-6-3a2 2 0 012-2h8a2 2 0 012 2v6a2 2 0 01-2 2H8a2 2 0 01-2-2v-6zm2-2V7a4 4 0 118 0v2" />
                </svg>
                read-only
              </span>
            </div>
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
