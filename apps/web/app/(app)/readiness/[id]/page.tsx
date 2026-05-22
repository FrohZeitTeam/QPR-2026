"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { apiFetch, apiBlob, ApiRequestError } from "@/lib/api";
import { friendlyError } from "@/lib/errors";
import { InfoTooltip } from "@/components/ui/InfoTooltip";
import { QbTabs } from "@/components/readiness/QbTabs";
import { ItemRow } from "@/components/readiness/ItemRow";
import type {
  CatalogTree,
  AssessmentDetail,
  AnswerStatus,
  AnswerResponse,
  CatalogAspect,
} from "@/lib/types";
import { GLOSSARY } from "@/lib/glossary";

// ─── Helpers ──────────────────────────────────────────────────────────────────

function statusLabel(status: string) {
  if (status === "in_progress") return "In Bearbeitung";
  if (status === "completed") return "Abgeschlossen";
  if (status === "archived") return "Archiviert";
  return status;
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function AssessmentDetailPage() {
  const params = useParams();
  const router = useRouter();
  const assessmentId = Number(params.id);

  // Data
  const [catalog, setCatalog] = useState<CatalogTree | null>(null);
  const [detail, setDetail] = useState<AssessmentDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // UI state
  const [activeQb, setActiveQb] = useState<string | null>(null);
  const [completing, setCompleting] = useState(false);
  const [completeConfirm, setCompleteConfirm] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  // Answer map: itemId → {id, status, note, negativeFolgen}
  const [answers, setAnswers] = useState<
    Map<number, { id: number; status: AnswerStatus; note: string; negativeFolgen: boolean | null }>
  >(new Map());

  // Load catalog + assessment detail
  const load = useCallback(async () => {
    setError(null);
    if (Number.isNaN(assessmentId)) {
      setError("Ungültige Assessment-ID.");
      setLoading(false);
      return;
    }
    try {
      const [cat, det] = await Promise.all([
        apiFetch<CatalogTree>("/api/catalog/active"),
        apiFetch<AssessmentDetail>(`/api/readiness/assessments/${assessmentId}`),
      ]);
      setCatalog(cat);
      setDetail(det);

      // Build answer map
      const map = new Map<
        number,
        { id: number; status: AnswerStatus; note: string; negativeFolgen: boolean | null }
      >();
      for (const ans of det.answers) {
        map.set(ans.item_id, {
          id: ans.id,
          status: ans.status as AnswerStatus,
          note: ans.note ?? "",
          negativeFolgen: ans.negative_folgen ?? null,
        });
      }
      setAnswers(map);

      // Set initial active QB
      if (cat.aspects.length > 0 && activeQb === null) {
        setActiveQb(cat.aspects[0].qb_key);
      }
    } catch (e) {
      setError(
        e instanceof ApiRequestError
          ? e.detail
          : e instanceof Error
          ? e.message
          : "Fehler beim Laden."
      );
    } finally {
      setLoading(false);
    }
  }, [assessmentId]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    load();
  }, [load]);

  // Build QB tabs
  const qbTabs = useCallback(() => {
    if (!catalog || !detail) return [];

    // Collect unique QBs in order
    const qbMap = new Map<string, { qbTitle: string; aspects: CatalogAspect[] }>();
    for (const aspect of catalog.aspects) {
      if (!qbMap.has(aspect.qb_key)) {
        qbMap.set(aspect.qb_key, { qbTitle: aspect.qb_title, aspects: [] });
      }
      qbMap.get(aspect.qb_key)!.aspects.push(aspect);
    }

    return Array.from(qbMap.entries()).map(([qbKey, { qbTitle, aspects }]) => {
      const allItems = aspects.flatMap((a) => a.items);
      const answeredCount = allItems.filter((item) => answers.has(item.id)).length;
      return {
        qbKey,
        qbTitle,
        score: detail.qb_scores[qbKey] ?? null,
        answeredCount,
        totalCount: allItems.length,
      };
    });
  }, [catalog, detail, answers]);

  // Get aspects for active QB
  const activeAspects = useCallback(() => {
    if (!catalog || !activeQb) return [];
    return catalog.aspects.filter((a) => a.qb_key === activeQb);
  }, [catalog, activeQb]);

  // Save answer
  const handleSave = useCallback(
    async (
      itemId: number,
      status: AnswerStatus,
      note: string,
      negativeFolgen: boolean | null
    ) => {
      // Optimistic update — merke den vorherigen Stand für Rollback bei Fehler.
      let previous:
        | { id: number; status: AnswerStatus; note: string; negativeFolgen: boolean | null }
        | undefined;
      setAnswers((prev) => {
        previous = prev.get(itemId);
        const next = new Map(prev);
        // Preserve existing answer id if available; will be updated after response
        next.set(itemId, { id: previous?.id ?? 0, status, note, negativeFolgen });
        return next;
      });

      try {
        const saved = await apiFetch<AnswerResponse>(
          `/api/readiness/assessments/${assessmentId}/answers/${itemId}`,
          {
            method: "PUT",
            body: JSON.stringify({
              status,
              note: note || null,
              negative_folgen: negativeFolgen,
            }),
          }
        );
        // Store the real answer id returned by the backend
        setAnswers((prev) => {
          const cur = prev.get(itemId);
          if (!cur) return prev;
          const next = new Map(prev);
          next.set(itemId, {
            id: saved.id,
            status: cur.status,
            note: cur.note,
            negativeFolgen: cur.negativeFolgen,
          });
          return next;
        });
      } catch (e) {
        // Rollback auf den persistierten Stand, damit UI und Backend nicht
        // auseinanderlaufen. Fehler weiterreichen, damit ItemRow ihn anzeigt.
        setAnswers((prev) => {
          const next = new Map(prev);
          if (previous === undefined) next.delete(itemId);
          else next.set(itemId, previous);
          return next;
        });
        throw e;
      }

      // Reload detail for updated scores (fire-and-forget, no spinner)
      apiFetch<AssessmentDetail>(
        `/api/readiness/assessments/${assessmentId}`
      ).then((det) => {
        setDetail(det);
      }).catch(() => {
        // ignore score-refresh errors
      });
    },
    [assessmentId]
  );

  // Complete assessment
  async function handleComplete() {
    setCompleting(true);
    setActionError(null);
    try {
      await apiFetch(`/api/readiness/assessments/${assessmentId}/complete`, {
        method: "POST",
      });
      // Reload
      await load();
      setCompleteConfirm(false);
    } catch (e) {
      setActionError(friendlyError(e, "Fehler beim Abschließen."));
    } finally {
      setCompleting(false);
    }
  }

  // Download PDF
  async function handleDownloadPdf() {
    setDownloadingPdf(true);
    setActionError(null);
    try {
      const { blob, filename } = await apiBlob(
        `/api/readiness/assessments/${assessmentId}/report.pdf`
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
      setActionError(friendlyError(e, "Fehler beim Download."));
    } finally {
      setDownloadingPdf(false);
    }
  }

  // ─── Render ───────────────────────────────────────────────────────────────

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-[#2E86C1] border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-2xl mx-auto pt-8 space-y-4">
        <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-sm text-red-700">
          {error}
        </div>
        <button
          type="button"
          onClick={() => router.push("/readiness")}
          className="text-sm text-[#2E86C1] hover:underline"
        >
          ← Zurück zur Übersicht
        </button>
      </div>
    );
  }

  if (!catalog || !detail) return null;

  const tabs = qbTabs();
  const aspects = activeAspects();
  const isCompleted = detail.status === "completed";
  const completedCount = answers.size;
  const totalItems = catalog.aspects.flatMap((a) => a.items).length;
  // Fortschritt der Selbsteinschätzung (KEINE Qualitäts-/Erfüllungsnote).
  const progressPct =
    detail.overall_score !== null && detail.overall_score !== undefined
      ? Math.round(detail.overall_score * 100)
      : totalItems > 0
      ? Math.round((completedCount / totalItems) * 100)
      : 0;

  return (
    <div className="max-w-7xl mx-auto space-y-4">
      {/* Back link */}
      <Link
        href="/readiness"
        className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-[#1A5276] transition-colors"
      >
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
        </svg>
        Übersicht
      </Link>

      {/* Disclaimer — Selbsteinschätzung, keine verbindliche MD-Bewertung */}
      <div className="flex items-start gap-2.5 bg-amber-50 border border-amber-200 rounded-lg px-4 py-3">
        <svg className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <p className="text-xs text-amber-800 leading-relaxed">
          <span className="font-semibold">Selbsteinschätzung zur Vorbereitung.</span>{" "}
          Die verbindliche A–D-Bewertung erfolgt durch den Medizinischen Dienst über eine
          Personenstichprobe. Die hier gewählten Einstufungen dienen ausschließlich Ihrer
          internen Vorbereitung.
        </p>
      </div>

      {/* Header card */}
      <div className="bg-white border border-gray-200 rounded-xl p-5">
        <div className="flex flex-col lg:flex-row lg:items-center gap-5">
          {/* Selbsteinschätzungs-Fortschritt (KEINE Qualitätsnote) */}
          <div className="shrink-0 flex flex-col items-center gap-1">
            <div className="w-24 h-24 rounded-full border-4 border-[#2E86C1] flex items-center justify-center bg-[#eaf0f6]">
              <span className="text-2xl font-bold tabular-nums text-[#1A5276]">
                {progressPct}%
              </span>
            </div>
            <span className="text-xs font-medium text-gray-600 text-center max-w-[7rem] leading-tight">
              Selbsteinschätzungs-Fortschritt
            </span>
          </div>

          {/* Info */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1 flex-wrap">
              <h1 className="text-lg font-bold text-gray-900 truncate">
                {detail.title ?? `Readiness-Check #${detail.id}`}
              </h1>
              <span
                className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                  isCompleted
                    ? "bg-green-100 text-green-700"
                    : "bg-blue-100 text-[#1A5276]"
                }`}
              >
                {statusLabel(detail.status)}
              </span>
              <InfoTooltip text={GLOSSARY.Readiness} />
            </div>
            <p className="text-sm text-gray-500">
              {completedCount} von {totalItems} Prüfpunkten bearbeitet
            </p>
            {/* Overall progress bar */}
            <div className="mt-2 h-2 bg-gray-100 rounded-full overflow-hidden max-w-xs">
              <div
                className="h-full bg-[#2E86C1] rounded-full transition-all"
                style={{ width: `${progressPct}%` }}
              />
            </div>
          </div>

          {/* Action buttons */}
          <div className="shrink-0 flex flex-wrap gap-2 items-center">
            <Link
              href={`/readiness/${assessmentId}/luecken`}
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-white border border-gray-300 text-gray-700 text-sm font-medium rounded-lg hover:border-gray-400 hover:bg-gray-50 transition-colors"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
              </svg>
              Lückenliste
            </Link>

            <button
              type="button"
              onClick={handleDownloadPdf}
              disabled={downloadingPdf}
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-white border border-gray-300 text-gray-700 text-sm font-medium rounded-lg hover:border-gray-400 hover:bg-gray-50 transition-colors disabled:opacity-60"
            >
              {downloadingPdf ? (
                <span className="w-4 h-4 border-2 border-gray-400 border-t-transparent rounded-full animate-spin" />
              ) : (
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              )}
              Report (PDF)
            </button>

            {!isCompleted && (
              <>
                {completeConfirm ? (
                  <div className="flex gap-2 items-center">
                    <span className="text-xs text-gray-600">Wirklich abschließen?</span>
                    <button
                      type="button"
                      onClick={handleComplete}
                      disabled={completing}
                      className="px-3 py-1.5 bg-green-600 text-white text-xs font-medium rounded-lg hover:bg-green-700 transition-colors disabled:opacity-60"
                    >
                      {completing ? "…" : "Ja, abschließen"}
                    </button>
                    <button
                      type="button"
                      onClick={() => setCompleteConfirm(false)}
                      className="px-3 py-1.5 bg-white border border-gray-200 text-gray-600 text-xs font-medium rounded-lg hover:bg-gray-50"
                    >
                      Abbrechen
                    </button>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={() => setCompleteConfirm(true)}
                    className="inline-flex items-center gap-1.5 px-3 py-2 bg-[#1A5276] text-white text-sm font-medium rounded-lg hover:bg-[#144060] transition-colors"
                  >
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                    </svg>
                    Abschließen
                  </button>
                )}
              </>
            )}
          </div>
        </div>

        {/* Action error */}
        {actionError && (
          <div className="mt-3 bg-red-50 border border-red-200 rounded px-3 py-2 text-xs text-red-700">
            {actionError}
          </div>
        )}
      </div>

      {/* Main layout: sidebar + content */}
      {/* On mobile/tablet: horizontal tab strip on top, content below */}
      {/* On desktop (lg+): sidebar left, content right */}

      {/* Horizontal QB tabs — visible below lg */}
      <div className="lg:hidden bg-white border border-gray-200 rounded-xl px-4 py-3">
        <div className="flex items-center gap-2 mb-2">
          <p className="text-xs font-medium text-gray-400 uppercase tracking-wide">Qualitätsbereich auswählen</p>
          <InfoTooltip text={GLOSSARY.QB} />
        </div>
        <QbTabs
          tabs={tabs}
          activeQb={activeQb ?? ""}
          onSelect={setActiveQb}
          variant="horizontal"
        />
      </div>

      <div className="flex gap-5 items-start">
        {/* QB Tabs sidebar — visible on lg+ only */}
        <aside className="hidden lg:block w-64 shrink-0 sticky top-4">
          <QbTabs
            tabs={tabs}
            activeQb={activeQb ?? ""}
            onSelect={setActiveQb}
          />
        </aside>

        {/* Items content */}
        <div className="flex-1 min-w-0 space-y-6">
          {aspects.map((aspect) => (
            <section key={aspect.id}>
              {/* Aspect header */}
              <div className="mb-3 pb-2 border-b border-gray-200">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-xs font-mono text-gray-400 bg-gray-100 px-1.5 py-0.5 rounded">
                    {aspect.aspect_code}
                  </span>
                  <h2 className="text-sm font-semibold text-gray-700">
                    {aspect.aspect_title}
                  </h2>
                  {aspect.auftragsabhaengig && (
                    <span className="text-[11px] font-medium px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">
                      nur bei Auftragsbestandteil
                    </span>
                  )}
                </div>
                {/* filter_hinweis des Aspekts */}
                {aspect.filter_hinweis && (
                  <div className="mt-2 flex items-start gap-1.5 text-xs text-[#1A5276] bg-[#eaf0f6] border border-[#a1c3df]/60 rounded px-2.5 py-1.5">
                    <svg className="w-3.5 h-3.5 mt-0.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <span>{aspect.filter_hinweis}</span>
                  </div>
                )}
              </div>

              {/* Items */}
              <div className="space-y-3">
                {aspect.items.map((item) => {
                  const ans = answers.get(item.id);
                  return (
                    <ItemRow
                      key={item.id}
                      item={item}
                      bewertungstyp={aspect.bewertungstyp}
                      auftragsabhaengig={aspect.auftragsabhaengig}
                      currentStatus={ans?.status ?? null}
                      currentNote={ans?.note ?? null}
                      currentNegativeFolgen={ans?.negativeFolgen ?? null}
                      answerId={ans?.id && ans.id > 0 ? ans.id : null}
                      assessmentId={assessmentId}
                      qbKey={aspect.qb_key}
                      disabled={isCompleted}
                      onSave={handleSave}
                    />
                  );
                })}
              </div>
            </section>
          ))}

          {aspects.length === 0 && (
            <div className="text-center py-12 text-gray-400 text-sm">
              Keine Items für diesen Bereich.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
