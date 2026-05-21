"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import { AmpelBadge, AmpelScore } from "@/components/ui/Ampel";
import type { AssessmentDetail, AssessmentListItem, AmpelValue } from "@/lib/types";

// ─── QB display names ─────────────────────────────────────────────────────────

const QB_LABELS: Record<string, string> = {
  QB1: "QB 1 – Unterstützung bei der Mobilität",
  QB2: "QB 2 – Kognitiv / kommunikative Fähigkeiten",
  QB3: "QB 3 – Verhaltensauffälligkeiten",
  QB4: "QB 4 – Selbstversorgung",
  QB5: "QB 5 – Behandlungspflege",
};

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

function QbCard({
  qbKey,
  score,
  ampel,
}: {
  qbKey: string;
  score: number | null;
  ampel: AmpelValue;
}) {
  const label = QB_LABELS[qbKey] ?? qbKey;

  return (
    <div className="bg-white rounded-lg border border-gray-200 p-4 flex flex-col gap-3">
      <p className="text-sm font-medium text-gray-700 leading-snug">{label}</p>
      <div className="flex items-center justify-between">
        <AmpelBadge value={ampel} size="sm" showLabel />
        <span className="text-lg font-bold tabular-nums text-gray-700">
          {score !== null && score !== undefined ? `${Math.round(score)} %` : "–"}
        </span>
      </div>
    </div>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function DashboardPage() {
  const [assessment, setAssessment] = useState<AssessmentDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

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

        // 3. Load full detail
        const detail = await apiFetch<AssessmentDetail>(
          `/api/readiness/assessments/${assessmentId}`
        );
        setAssessment(detail);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Fehler beim Laden.");
      } finally {
        setLoading(false);
      }
    }

    loadOrCreateAssessment();
  }, []);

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

  const qbEntries = assessment
    ? Object.entries(assessment.qb_scores).sort(([a], [b]) => a.localeCompare(b))
    : [];

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      {/* Page header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-sm text-gray-500 mt-1">
          Übersicht Ihrer Readiness für die MD-Qualitätsprüfung
        </p>
      </div>

      {/* Overall score */}
      {assessment && (
        <div className="bg-white rounded-xl border border-gray-200 p-6">
          <div className="flex flex-col sm:flex-row items-start sm:items-center gap-6">
            <AmpelScore
              value={assessment.overall_ampel as AmpelValue}
              score={assessment.overall_score}
              label="Gesamt-Readiness"
            />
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
                <p className="text-sm font-semibold text-gray-800 mt-1 capitalize">
                  {assessment.status === "in_progress"
                    ? "In Bearbeitung"
                    : assessment.status === "completed"
                    ? "Abgeschlossen"
                    : "Archiviert"}
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* QB cards */}
      {qbEntries.length > 0 && (
        <div>
          <h2 className="text-base font-semibold text-gray-700 mb-3">
            Qualitätsbereiche im Überblick
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {qbEntries.map(([qbKey, detail]) => (
              <QbCard
                key={qbKey}
                qbKey={qbKey}
                score={detail.score}
                ampel={detail.ampel as AmpelValue}
              />
            ))}
          </div>
        </div>
      )}

      {/* Quick links */}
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
