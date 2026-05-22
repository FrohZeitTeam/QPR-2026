"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, apiBlob, ApiRequestError } from "@/lib/api";
import { InfoTooltip } from "@/components/ui/InfoTooltip";
import type { AssessmentDetail, AssessmentListItem, GapsResponse, GapItem, QbScoreDetail } from "@/lib/types";
import { qbLabel, statusTone, statusShortLabel, TONE_CHIP_CLASS, type StatusTone } from "@/lib/qb-labels";
import { GLOSSARY } from "@/lib/glossary";

// ─── Quick-Link card ──────────────────────────────────────────────────────────

function QuickLink({
  href,
  title,
  description,
  icon,
}: {
  href: string;
  title: string;
  description: string;
  icon: React.ReactNode;
}) {
  return (
    <Link
      href={href}
      className="block bg-white rounded-lg border border-gray-200 p-5 hover:border-[#2E86C1] hover:shadow-sm transition-all group"
    >
      <div className="flex items-start gap-4">
        <div className="w-10 h-10 rounded-lg bg-[#eaf0f6] flex items-center justify-center text-[#1A5276] group-hover:bg-[#2E86C1] group-hover:text-white transition-colors flex-shrink-0">
          {icon}
        </div>
        <div>
          <p className="font-semibold text-gray-800 text-sm">{title}</p>
          <p className="text-xs text-gray-500 mt-0.5">{description}</p>
        </div>
      </div>
    </Link>
  );
}

// ─── QB Score card ────────────────────────────────────────────────────────────

const STATUS_DISPLAY_ORDER = [
  "A", "B", "C", "D",
  "ja", "nein", "tnz",
  "erfuellt", "teilweise", "nicht_zutreffend",
  "entfaellt", "offen",
];

function cardBorder(tone: StatusTone): string {
  return tone === "gruen"
    ? "border-green-300"
    : tone === "gelb"
    ? "border-yellow-300"
    : tone === "rot"
    ? "border-red-300"
    : "border-gray-200";
}

/** Kurz-Verteilungstext analog zu QbTabs. */
function distributionSummary(score: QbScoreDetail): string {
  const c = score.counts ?? {};
  const sum = (...keys: string[]) => keys.reduce((acc, k) => acc + (c[k] ?? 0), 0);

  if (score.bewertungstyp === "binaer") {
    const ja = sum("ja", "erfuellt");
    const relevant = score.items_total - sum("tnz", "nicht_zutreffend", "entfaellt");
    return relevant > 0 ? `${ja}/${relevant} ja` : "—";
  }
  if (score.bewertungstyp === "freitext") {
    return score.vollstaendig ? "bearbeitet" : "teils offen";
  }
  return "";
}

function QbCard({
  qbKey,
  score,
  assessmentId,
}: {
  qbKey: string;
  score: QbScoreDetail;
  assessmentId: number;
}) {
  const label = qbLabel(qbKey);
  const tone = statusTone(score.worst);
  const counts = score.counts ?? {};
  const chips = STATUS_DISPLAY_ORDER.filter((k) => counts[k]);
  const isUnscored = chips.length === 0;
  const summary = distributionSummary(score);

  return (
    <Link
      href={`/readiness/${assessmentId}?qb=${qbKey}`}
      className={`bg-white rounded-lg border p-4 flex flex-col gap-3 hover:border-[#2E86C1] hover:shadow-sm transition-all ${cardBorder(tone)}`}
    >
      <p className="text-sm font-medium text-gray-700 leading-snug">{label}</p>
      {isUnscored ? (
        <span className="text-xs text-gray-400">Noch nicht bewertet</span>
      ) : score.bewertungstyp === "ABCD" ? (
        <div className="flex flex-wrap gap-1">
          {chips.map((k) => (
            <span
              key={k}
              className={`inline-flex items-center text-[11px] font-medium px-1.5 py-0.5 rounded ${TONE_CHIP_CLASS[statusTone(k)]} ${
                k === score.worst ? "ring-1 ring-current" : ""
              }`}
            >
              {counts[k]}× {statusShortLabel(k)}
            </span>
          ))}
        </div>
      ) : (
        <div className="flex items-center justify-between">
          <span
            className={`inline-flex items-center gap-1.5 text-xs font-medium px-2 py-0.5 rounded ${TONE_CHIP_CLASS[tone]}`}
          >
            <span className={`w-2 h-2 rounded-full ${tone === "gruen" ? "bg-[#2E8B57]" : tone === "rot" ? "bg-[#B5341E]" : "bg-gray-400"}`} />
            {summary}
          </span>
        </div>
      )}
    </Link>
  );
}

// ─── Top-3-Lücken Mini-Liste ──────────────────────────────────────────────────

function TopGapItem({ gap, assessmentId }: { gap: GapItem; assessmentId: number }) {
  return (
    <Link
      href={`/readiness/${assessmentId}`}
      className="flex items-start gap-3 p-3 bg-white border border-gray-200 rounded-lg hover:border-[#2E86C1] hover:shadow-sm transition-all"
    >
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-0.5">
          <span className="text-xs font-mono text-gray-400 shrink-0">{gap.item_code}</span>
          <span className="inline-flex items-center px-1.5 py-0.5 rounded text-xs font-medium bg-[#eaf0f6] text-[#1A5276] shrink-0">
            {gap.item_code.split(".")[0]}
          </span>
        </div>
        <p className="text-sm text-gray-800 line-clamp-2 leading-snug">{gap.text}</p>
        {gap.evidence_hint && (
          <p className="text-xs text-amber-700 mt-1 line-clamp-1">
            <span className="font-medium">Nachweis:</span> {gap.evidence_hint}
          </p>
        )}
      </div>
      <svg
        className="w-4 h-4 text-gray-400 shrink-0 mt-0.5"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
        strokeWidth={2}
      >
        <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
      </svg>
    </Link>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function DashboardPage() {
  const [assessment, setAssessment] = useState<AssessmentDetail | null>(null);
  const [gaps, setGaps] = useState<GapsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [pdfError, setPdfError] = useState<string | null>(null);

  useEffect(() => {
    async function loadOrCreateAssessment() {
      try {
        // 1. Try to get existing assessments
        const list = await apiFetch<AssessmentListItem[]>(
          "/api/readiness/assessments"
        );

        let assessmentId: number;

        if (list.length > 0) {
          // Use the most recently updated in-progress assessment, or fallback to first
          const inProgress = list.filter((a) => a.status === "in_progress");
          const target = inProgress.length > 0 ? inProgress[0] : list[0];
          assessmentId = target.id;
        } else {
          // 2. No assessments exist — create one automatically
          const created = await apiFetch<AssessmentListItem>(
            "/api/readiness/assessments",
            {
              method: "POST",
              body: JSON.stringify({ title: "Readiness-Assessment" }),
            }
          );
          assessmentId = created.id;
        }

        // 3. Load full detail + gaps in parallel
        const [detail, gapsData] = await Promise.all([
          apiFetch<AssessmentDetail>(`/api/readiness/assessments/${assessmentId}`),
          apiFetch<GapsResponse>(`/api/readiness/assessments/${assessmentId}/gaps`).catch(() => null),
        ]);
        setAssessment(detail);
        setGaps(gapsData);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Fehler beim Laden.");
      } finally {
        setLoading(false);
      }
    }

    loadOrCreateAssessment();
  }, []);

  async function handleDownloadPdf() {
    if (!assessment) return;
    setDownloadingPdf(true);
    setPdfError(null);
    try {
      const { blob, filename } = await apiBlob(
        `/api/readiness/assessments/${assessment.id}/report.pdf`
      );
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (e) {
      setPdfError(
        e instanceof ApiRequestError
          ? e.detail
          : e instanceof Error
          ? e.message
          : "Fehler beim Download."
      );
    } finally {
      setDownloadingPdf(false);
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-[#2E86C1] border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-red-700 text-sm">
        {error}
      </div>
    );
  }

  const isFresh = assessment !== null && assessment.total_answered === 0;

  const qbEntries = assessment
    ? Object.entries(assessment.qb_scores).sort(([a], [b]) => a.localeCompare(b))
    : [];

  // Collect top-3 gaps (flat list across all QBs)
  const topGaps: GapItem[] = [];
  if (gaps && gaps.total_gaps > 0) {
    const allGaps = Object.values(gaps.gaps_by_qb).flat();
    topGaps.push(...allGaps.slice(0, 3));
  }

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      {/* Page header */}
      <div>
        <div className="flex items-center gap-2">
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <InfoTooltip text={GLOSSARY.QPR} className="text-gray-400" />
        </div>
        <div className="flex items-center gap-2 mt-1">
          <p className="text-sm text-gray-500">
            Übersicht Ihrer Readiness für die{" "}
            <span className="inline-flex items-center gap-1">
              MD-Qualitätsprüfung
              <InfoTooltip text={GLOSSARY.MDPruefung} />
            </span>
          </p>
        </div>
      </div>

      {/* ── Frisches Assessment: motivierende Leeransicht ── */}
      {isFresh && (
        <div className="bg-[#eaf0f6] rounded-xl border border-[#a1c3df] p-8 flex flex-col items-center text-center gap-4">
          <div className="w-14 h-14 rounded-full bg-white flex items-center justify-center shadow-sm">
            <svg className="w-7 h-7 text-[#1A5276]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <div>
            <p className="text-lg font-semibold text-[#1A5276]">
              Willkommen bei Ihrem Readiness-Check
            </p>
            <p className="text-sm text-[#1A5276]/80 mt-1 max-w-md">
              Starten Sie den Readiness-Check, um Ihren aktuellen Vorbereitungsstand für die
              MD-Qualitätsprüfung zu ermitteln und gezielt Lücken zu schließen.
            </p>
          </div>
          <Link
            href={`/readiness/${assessment!.id}`}
            className="inline-flex items-center gap-2 px-6 py-3 bg-[#1A5276] text-white text-sm font-semibold rounded-lg hover:bg-[#2E86C1] transition-colors"
          >
            Readiness-Check starten
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
            </svg>
          </Link>
        </div>
      )}

      {/* ── Assessments mit Daten: Score + Widgets ── */}
      {!isFresh && assessment && (
        <>
          {/* Overall progress — Selbsteinschätzungs-Fortschritt (KEINE Qualitätsnote) */}
          <div className="bg-white rounded-xl border border-gray-200 p-6">
            <div className="flex flex-col sm:flex-row items-start sm:items-center gap-6">
              <div className="shrink-0 flex flex-col items-center gap-2">
                <div className="w-24 h-24 rounded-full border-4 border-[#2E86C1] flex items-center justify-center bg-[#eaf0f6]">
                  <span className="text-2xl font-bold tabular-nums text-[#1A5276]">
                    {assessment.overall_score !== null && assessment.overall_score !== undefined
                      ? `${Math.round(assessment.overall_score * 100)}%`
                      : assessment.total_items > 0
                      ? `${Math.round((assessment.total_answered / assessment.total_items) * 100)}%`
                      : "0%"}
                  </span>
                </div>
                <span className="text-xs font-medium text-gray-600 text-center max-w-[7rem] leading-tight">
                  Selbsteinschätzungs-Fortschritt
                </span>
              </div>
              <div className="flex-1 grid grid-cols-2 sm:grid-cols-3 gap-4 text-sm">
                <div className="bg-gray-50 rounded-lg p-3">
                  <p className="text-xs text-gray-500 uppercase tracking-wide font-medium">
                    Fragen gesamt
                  </p>
                  <p className="text-xl font-bold text-gray-800 mt-1">
                    {assessment.total_items}
                  </p>
                </div>
                <div className="bg-gray-50 rounded-lg p-3">
                  <p className="text-xs text-gray-500 uppercase tracking-wide font-medium">
                    Beantwortet
                  </p>
                  <p className="text-xl font-bold text-gray-800 mt-1">
                    {assessment.total_answered}
                  </p>
                </div>
                <div className="bg-gray-50 rounded-lg p-3">
                  <p className="text-xs text-gray-500 uppercase tracking-wide font-medium">
                    Status
                  </p>
                  <p className="text-sm font-semibold text-gray-800 mt-1">
                    {assessment.status === "in_progress"
                      ? "In Bearbeitung"
                      : assessment.status === "completed"
                      ? "Abgeschlossen"
                      : "Archiviert"}
                  </p>
                </div>
              </div>
            </div>
            {/* Disclaimer — Selbsteinschätzung, keine verbindliche MD-Bewertung */}
            <p className="mt-4 text-xs text-gray-500 leading-relaxed border-t border-gray-100 pt-3">
              <span className="font-medium text-gray-600">Hinweis:</span> Dies ist eine
              Selbsteinschätzung zur Vorbereitung. Die verbindliche A–D-Bewertung erfolgt durch
              den Medizinischen Dienst über eine Personenstichprobe.
            </p>
          </div>

          {/* PDF-Download + Nächste Aktion / CTA */}
          <div className="bg-[#eaf0f6] rounded-xl border border-[#a1c3df] p-5">
            <div className="flex flex-col sm:flex-row sm:items-center gap-4">
              <div className="flex-1">
                <p className="text-sm font-semibold text-[#1A5276]">
                  {assessment.total_answered} von {assessment.total_items} Prüfpunkten bearbeitet
                </p>
                {assessment.total_items > 0 && (
                  <div className="mt-2 h-2 bg-white rounded-full overflow-hidden">
                    <div
                      className="h-full bg-[#2E86C1] rounded-full transition-all"
                      style={{
                        width: `${Math.round(
                          (assessment.total_answered / assessment.total_items) * 100
                        )}%`,
                      }}
                    />
                  </div>
                )}
                {gaps && gaps.total_gaps > 0 && (
                  <p className="text-xs text-[#1A5276] mt-1.5">
                    {gaps.total_gaps} {gaps.total_gaps === 1 ? "offene Lücke" : "offene Lücken"} identifiziert
                  </p>
                )}
              </div>
              <div className="shrink-0 flex flex-wrap gap-2">
                {/* PDF-Download */}
                <button
                  type="button"
                  onClick={handleDownloadPdf}
                  disabled={downloadingPdf}
                  className="inline-flex items-center gap-1.5 px-4 py-2.5 bg-white border border-[#a1c3df] text-[#1A5276] text-sm font-medium rounded-lg hover:border-[#2E86C1] hover:bg-[#f0f6fb] transition-colors disabled:opacity-60"
                >
                  {downloadingPdf ? (
                    <span className="w-4 h-4 border-2 border-[#2E86C1] border-t-transparent rounded-full animate-spin" />
                  ) : (
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                  )}
                  Readiness-Report (PDF)
                </button>
                {/* CTA */}
                <Link
                  href={`/readiness/${assessment.id}`}
                  className="shrink-0 inline-flex items-center gap-2 px-5 py-2.5 bg-[#1A5276] text-white text-sm font-semibold rounded-lg hover:bg-[#2E86C1] transition-colors"
                >
                  Readiness-Check fortsetzen
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                  </svg>
                </Link>
              </div>
            </div>
            {pdfError && (
              <p className="mt-3 text-xs text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2">
                {pdfError}
              </p>
            )}
          </div>

          {/* Top-3 offene Lücken */}
          {topGaps.length > 0 && (
            <div>
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-base font-semibold text-gray-700">
                  Dringendste Lücken
                </h2>
                <Link
                  href={`/readiness/${assessment.id}/luecken`}
                  className="text-xs text-[#2E86C1] hover:text-[#1A5276] underline underline-offset-2"
                >
                  Alle Lücken anzeigen →
                </Link>
              </div>
              <div className="space-y-2">
                {topGaps.map((gap) => (
                  <TopGapItem key={gap.item_id} gap={gap} assessmentId={assessment.id} />
                ))}
              </div>
            </div>
          )}

          {/* QB cards */}
          {qbEntries.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <h2 className="text-base font-semibold text-gray-700">
                  Qualitätsbereiche im Überblick
                </h2>
                <InfoTooltip text={GLOSSARY.QB} />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {qbEntries.map(([qbKey, detail]) => (
                  <QbCard
                    key={qbKey}
                    qbKey={qbKey}
                    score={detail}
                    assessmentId={assessment.id}
                  />
                ))}
              </div>
            </div>
          )}
        </>
      )}

      {/* Quick links — immer sichtbar */}
      <div>
        <h2 className="text-base font-semibold text-gray-700 mb-3">
          Schnellzugriff
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <QuickLink
            href="/readiness"
            title="Readiness-Check"
            description="Fragen beantworten und Ampelstatus ermitteln"
            icon={
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            }
          />
          <QuickLink
            href="/dokumente"
            title="Prüfungsmappe"
            description="Dokumente hochladen und verwalten"
            icon={
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
              </svg>
            }
          />
          <QuickLink
            href="/ereignisse"
            title="Ereignislog"
            description="Ereignisse und Maßnahmen dokumentieren"
            icon={
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
            }
          />
        </div>
      </div>
    </div>
  );
}
