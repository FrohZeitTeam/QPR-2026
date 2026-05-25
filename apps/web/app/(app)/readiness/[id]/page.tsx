"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { apiFetch, apiBlob, ApiRequestError } from "@/lib/api";
import { friendlyError } from "@/lib/errors";
import { InfoTooltip } from "@/components/ui/InfoTooltip";
import { Card, CardBody, Button, ButtonLink, Badge, Alert, Spinner } from "@/components/ui";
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
  const searchParams = useSearchParams();
  const assessmentRef = params.id ? String(params.id) : "";

  // Konsolidierung (Inhaber-Entscheidung): die geführte Bestandsaufnahme ist DER
  // Readiness-Check. Diese klassische ABCD-Ansicht wird nicht mehr angesteuert —
  // jeder Aufruf von /readiness/[id] leitet dorthin um (außer explizit ?klassisch=1).
  const klassisch = searchParams.get("klassisch") === "1";
  useEffect(() => {
    if (klassisch || !assessmentRef) return;
    const qb = searchParams.get("qb");
    router.replace(`/readiness/${assessmentRef}/bestandsaufnahme${qb ? `#qb-${qb}` : ""}`);
  }, [klassisch, assessmentRef, searchParams, router]);

  // Data
  const [catalog, setCatalog] = useState<CatalogTree | null>(null);
  const [detail, setDetail] = useState<AssessmentDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // UI state
  const [activeQb, setActiveQb] = useState<string | null>(null);
  // Eingeklappte Aspekte (Akkordeon): nur der gewählte Aspekt ist offen → kürzere Seite.
  const [openAspects, setOpenAspects] = useState<Set<number>>(new Set());
  function toggleAspect(id: number) {
    setOpenAspects((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }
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
    if (!assessmentRef) {
      setError("Ungültiger Link.");
      setLoading(false);
      return;
    }
    try {
      const [cat, det] = await Promise.all([
        apiFetch<CatalogTree>("/api/catalog/active"),
        apiFetch<AssessmentDetail>(`/api/readiness/assessments/${assessmentRef}`),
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
  }, [assessmentRef]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    load();
  }, [load]);

  // Beim QB-Wechsel den ersten Aspekt des Bereichs aufklappen, Rest einklappen.
  useEffect(() => {
    if (!activeQb || !catalog) return;
    const first = catalog.aspects.find((a) => a.qb_key === activeQb);
    setOpenAspects(first ? new Set([first.id]) : new Set());
  }, [activeQb, catalog]);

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
          `/api/readiness/assessments/${assessmentRef}/answers/${itemId}`,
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
        `/api/readiness/assessments/${assessmentRef}`
      ).then((det) => {
        setDetail(det);
      }).catch(() => {
        // ignore score-refresh errors
      });
    },
    [assessmentRef]
  );

  // Complete assessment
  async function handleComplete() {
    setCompleting(true);
    setActionError(null);
    try {
      await apiFetch(`/api/readiness/assessments/${assessmentRef}/complete`, {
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
        `/api/readiness/assessments/${assessmentRef}/report.pdf`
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

  // Standard: zur geführten Bestandsaufnahme umleiten (Spinner, kein ABCD-Aufblitzen).
  if (!klassisch) {
    return (
      <div className="flex items-center justify-center h-64 text-petrol-600">
        <Spinner size={32} />
      </div>
    );
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-petrol-600">
        <Spinner size={32} />
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-2xl mx-auto pt-8 space-y-4">
        <Alert tone="error">{error}</Alert>
        <Button variant="ghost" size="sm" onClick={() => router.push("/readiness")}>
          ← Zurück zur Übersicht
        </Button>
      </div>
    );
  }

  if (!catalog || !detail) return null;

  const tabs = qbTabs();
  const aspects = activeAspects();
  const isCompleted = detail.status === "completed";
  const completedCount = answers.size;
  const totalItems = catalog.aspects.flatMap((a) => a.items).length;

  // Zwischenerfolg („Early-Win"): aktueller QB vollständig beantwortet → motivieren
  // und zum nächsten Bereich führen, statt den langen Flow ohne Erfolgserlebnis zu lassen.
  const currentTabIdx = tabs.findIndex((t) => t.qbKey === activeQb);
  const currentTab = currentTabIdx >= 0 ? tabs[currentTabIdx] : null;
  const nextTab = currentTabIdx >= 0 ? tabs[currentTabIdx + 1] ?? null : null;
  const currentQbComplete =
    !!currentTab && currentTab.totalCount > 0 && currentTab.answeredCount >= currentTab.totalCount;
  const completedQbCount = tabs.filter((t) => t.totalCount > 0 && t.answeredCount >= t.totalCount).length;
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
        className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-petrol-700 transition-colors"
      >
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
        </svg>
        Übersicht
      </Link>

      {/* Freundlicher, entspannter Hinweis statt Warnton */}
      <Alert
        tone="info"
        title="Ganz entspannt – das ist Ihre Vorbereitung"
        icon={
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        }
      >
        Nehmen Sie sich Zeit: Jede Antwort bringt Sie Ihrer fertigen Prüfungsmappe näher, und
        alles wird automatisch gespeichert – Sie können jederzeit pausieren. Ihre Einschätzungen
        sind ganz für Sie; die verbindliche A–D-Bewertung trifft später der Medizinische Dienst
        direkt vor Ort anhand einzelner versorgter Personen.
      </Alert>

      {/* Header card */}
      <Card>
        <CardBody className="p-5">
          <div className="flex flex-col lg:flex-row lg:items-center gap-5">
            {/* Selbsteinschätzungs-Fortschritt (KEINE Qualitätsnote) */}
            <div className="shrink-0 flex flex-col items-center gap-1">
              <div className="w-24 h-24 rounded-full border-4 border-gray-300 flex items-center justify-center bg-gray-50">
                <span className="text-2xl font-bold tabular-nums text-gray-700">
                  {progressPct}%
                </span>
              </div>
              <span className="text-xs font-semibold text-gray-700 text-center max-w-[7rem] leading-tight">
                Bearbeitungsstand
              </span>
              <span className="text-[11px] text-gray-400 text-center max-w-[8rem] leading-tight">
                Anteil beantworteter Fragen – keine Qualitätsnote
              </span>
            </div>

            {/* Info */}
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-1 flex-wrap">
                <h1 className="text-lg font-bold text-gray-900 truncate">
                  {detail.title ?? `Readiness-Check #${detail.id}`}
                </h1>
                <Badge tone={isCompleted ? "green" : "petrol"} dot>
                  {statusLabel(detail.status)}
                </Badge>
                <InfoTooltip text={GLOSSARY.Readiness} />
              </div>
              <p className="text-sm text-gray-500">
                {completedCount} von {totalItems} Prüfpunkten bearbeitet
              </p>
              {/* Overall progress bar */}
              <div className="mt-2 h-2 bg-gray-100 rounded-full overflow-hidden max-w-xs">
                <div
                  className="h-full bg-petrol-500 rounded-full transition-all"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>

            {/* Action buttons */}
            <div className="shrink-0 flex flex-wrap gap-2 items-center">
              <ButtonLink
                href={`/readiness/${assessmentRef}/luecken`}
                variant="secondary"
                size="sm"
                leftIcon={
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                  </svg>
                }
              >
                Lückenliste
              </ButtonLink>

              <Button
                variant="secondary"
                size="sm"
                onClick={handleDownloadPdf}
                disabled={downloadingPdf}
                loading={downloadingPdf}
                leftIcon={
                  downloadingPdf ? undefined : (
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                  )
                }
              >
                Report (PDF)
              </Button>

              {!isCompleted && (
                <>
                  {completeConfirm ? (
                    <div className="flex gap-2 items-center">
                      <span className="text-xs text-gray-600">Wirklich abschließen?</span>
                      <Button
                        size="sm"
                        onClick={handleComplete}
                        disabled={completing}
                        loading={completing}
                        className="bg-ampel-gruen hover:brightness-110"
                      >
                        Ja, abschließen
                      </Button>
                      <Button variant="secondary" size="sm" onClick={() => setCompleteConfirm(false)}>
                        Abbrechen
                      </Button>
                    </div>
                  ) : (
                    <Button
                      size="sm"
                      onClick={() => setCompleteConfirm(true)}
                      leftIcon={
                        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                          <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                        </svg>
                      }
                    >
                      Abschließen
                    </Button>
                  )}
                </>
              )}
            </div>
          </div>

          {/* Action error */}
          {actionError && (
            <div className="mt-3">
              <Alert tone="error">{actionError}</Alert>
            </div>
          )}
        </CardBody>
      </Card>

      {/* Neu: Geführte Bestandsaufnahme (objektive Fragen → Maßnahmenplan + Vorlagen) */}
      <Link
        href={`/readiness/${assessmentRef}/bestandsaufnahme`}
        className="group block rounded-xl border border-petrol-200 bg-gradient-to-r from-petrol-50 to-white p-4 hover:border-petrol-300 hover:shadow-sm transition-all focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
      >
        <div className="flex items-center gap-3">
          <div className="shrink-0 w-10 h-10 rounded-lg bg-petrol-100 flex items-center justify-center">
            <svg className="w-5 h-5 text-petrol-700" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
            </svg>
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className="font-semibold text-gray-900">Geführte Bestandsaufnahme</span>
              {detail.total_answered === 0 && (
                <Badge tone="petrol" dot>Neu</Badge>
              )}
            </div>
            <p className="text-sm text-gray-600 mt-0.5">
              Sachliche Fragen statt Selbst-Benotung – das System leitet Stärken, Lücken und
              passende Vorlagen für Sie ab.
            </p>
          </div>
          <svg className="w-5 h-5 text-petrol-400 group-hover:translate-x-0.5 transition-transform shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
          </svg>
        </div>
      </Link>

      {/* Main layout: sidebar + content */}
      {/* On mobile/tablet: horizontal tab strip on top, content below */}
      {/* On desktop (lg+): sidebar left, content right */}

      {/* Horizontal QB tabs — visible below lg */}
      <div className="lg:hidden bg-white border border-gray-200 rounded-xl px-4 py-3">
        <div className="flex items-center gap-2 mb-2">
          <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">Qualitätsbereich auswählen</p>
          <InfoTooltip text={GLOSSARY.QB} />
          <span className="ml-auto text-[11px] text-gray-400">← wischen →</span>
        </div>
        {/* relative + rechter Fade = sichtbarer Scroll-Hinweis (mobil waren QB3–5 unsichtbar) */}
        <div className="relative">
          <QbTabs
            tabs={tabs}
            activeQb={activeQb ?? ""}
            onSelect={setActiveQb}
            pruefteil={catalog.version?.pruefteil === "1b" ? "1b" : "1a"}
            variant="horizontal"
          />
          <div aria-hidden className="pointer-events-none absolute inset-y-0 right-0 w-8 bg-gradient-to-l from-white to-transparent rounded-r-xl" />
        </div>
      </div>

      <div className="flex gap-5 items-start">
        {/* QB Tabs sidebar — visible on lg+ only */}
        <aside className="hidden lg:block w-64 shrink-0 sticky top-4">
          <QbTabs
            tabs={tabs}
            activeQb={activeQb ?? ""}
            onSelect={setActiveQb}
            pruefteil={catalog.version?.pruefteil === "1b" ? "1b" : "1a"}
          />
        </aside>

        {/* Items content */}
        <div className="flex-1 min-w-0 space-y-6">
          {aspects.map((aspect) => {
            const isOpen = openAspects.has(aspect.id);
            const total = aspect.items.length;
            const done = aspect.items.filter((it) => answers.has(it.id)).length;
            const complete = total > 0 && done >= total;
            return (
              <section key={aspect.id} className="border border-gray-200 rounded-lg overflow-hidden">
                {/* Aspect-Kopf = aufklappbarer Button */}
                <button
                  type="button"
                  onClick={() => toggleAspect(aspect.id)}
                  aria-expanded={isOpen}
                  className="w-full flex items-center gap-2 px-4 py-3 text-left hover:bg-gray-50 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
                >
                  <span className="text-xs font-mono text-gray-400 bg-gray-100 px-1.5 py-0.5 rounded shrink-0">
                    {aspect.aspect_code}
                  </span>
                  <span className="text-sm font-semibold text-gray-700 flex-1 min-w-0">
                    {aspect.aspect_title}
                  </span>
                  {aspect.auftragsabhaengig && (
                    <span className="hidden sm:inline text-[11px] font-medium px-1.5 py-0.5 rounded bg-gray-100 text-gray-500 shrink-0">
                      nur bei Auftragsbestandteil
                    </span>
                  )}
                  <span
                    className={`text-xs tabular-nums px-1.5 py-0.5 rounded shrink-0 ${
                      complete ? "text-green-700 bg-green-50" : "text-gray-500 bg-gray-100"
                    }`}
                  >
                    {done}/{total}
                  </span>
                  <svg
                    className={`w-4 h-4 text-gray-400 shrink-0 transition-transform ${isOpen ? "rotate-180" : ""}`}
                    fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
                  </svg>
                </button>

                {isOpen && (
                  <div className="px-4 pb-4 pt-1 border-t border-gray-100">
                    {aspect.filter_hinweis && (
                      <div className="mt-3 flex items-start gap-1.5 text-xs text-petrol-700 bg-petrol-50 border border-petrol-200 rounded px-2.5 py-1.5">
                        <svg className="w-3.5 h-3.5 mt-0.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                          <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                        </svg>
                        <span>{aspect.filter_hinweis}</span>
                      </div>
                    )}
                    <div className="space-y-3 mt-3">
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
                            assessmentId={detail.id}
                            qbKey={aspect.qb_key}
                            disabled={isCompleted}
                            onSave={handleSave}
                          />
                        );
                      })}
                    </div>
                  </div>
                )}
              </section>
            );
          })}

          {aspects.length === 0 && (
            <div className="text-center py-12 text-gray-400 text-sm">
              Keine Items für diesen Bereich.
            </div>
          )}

          {/* Zwischenerfolg nach vollständig bearbeitetem QB */}
          {!isCompleted && currentQbComplete && currentTab && (
            <div className="rounded-xl border border-green-200 bg-green-50 p-5 flex flex-col sm:flex-row sm:items-center gap-4">
              <div className="shrink-0 w-11 h-11 rounded-full bg-green-100 flex items-center justify-center">
                <svg className="w-6 h-6 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                </svg>
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-semibold text-green-900">
                  {currentTab.qbKey} vollständig bearbeitet – stark!
                </p>
                <p className="text-sm text-green-800 mt-0.5">
                  {completedQbCount} von {tabs.length} Qualitätsbereichen abgeschlossen.
                  {nextTab
                    ? " Machen Sie direkt mit dem nächsten weiter."
                    : " Sie haben alle Bereiche bearbeitet – prüfen Sie die Lückenliste und schließen Sie den Check ab."}
                </p>
              </div>
              {nextTab ? (
                <Button
                  className="shrink-0"
                  onClick={() => {
                    setActiveQb(nextTab.qbKey);
                    if (typeof window !== "undefined") window.scrollTo({ top: 0, behavior: "smooth" });
                  }}
                >
                  Weiter zu {nextTab.qbKey} →
                </Button>
              ) : (
                <Button className="shrink-0" variant="ghost" onClick={() => router.push(`/readiness/${detail.id}/luecken`)}>
                  Zur Lückenliste →
                </Button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
