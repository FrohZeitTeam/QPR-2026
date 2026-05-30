"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { apiFetch, apiBlob, ApiRequestError } from "@/lib/api";
import { friendlyError } from "@/lib/errors";
import { Alert, Spinner, Badge, Button, ButtonLink } from "@/components/ui";
import { IntakeBlock, type IntakeAnswerState } from "@/components/readiness/IntakeBlock";
import { MassnahmenPlan } from "@/components/readiness/MassnahmenPlan";
import {
  getIntakeCatalog,
  getIntakePlan,
  putIntakeResponse,
  type IntakeCatalog,
  type IntakePlan,
} from "@/lib/intake";
import { qbFriendly, qbInfo } from "@/lib/qb-labels";
import { useUnsavedChangesWarning } from "@/hooks/useUnsavedChangesWarning";

function isAnswered(st?: IntakeAnswerState): boolean {
  return (st?.selected_option_ids?.length ?? 0) > 0 || !!st?.freetext;
}

export default function BestandsaufnahmePage() {
  const params = useParams();
  const router = useRouter();
  const ref = params.id ? String(params.id) : "";

  const [catalog, setCatalog] = useState<IntakeCatalog | null>(null);
  const [plan, setPlan] = useState<IntakePlan | null>(null);
  const [answers, setAnswers] = useState<Map<number, IntakeAnswerState>>(new Map());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [status, setStatus] = useState<string>("in_progress");
  const [title, setTitle] = useState<string | null>(null);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [downloadingPlan, setDownloadingPlan] = useState(false);
  const [completing, setCompleting] = useState(false);
  const [completeConfirm, setCompleteConfirm] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [activeQb, setActiveQb] = useState<string | null>(null);

  // Issue #234: Schutz vor Datenverlust beim Verlassen der Seite.
  // `pendingSaves`  zählt laufende `putIntakeResponse`-Requests (optimistic
  // → bestätigt). `freetextDrafts` enthält questionIds mit getippten, noch
  // nicht via Blur gespeicherten Textarea-Entwürfen.
  const [pendingSaves, setPendingSaves] = useState(0);
  const [freetextDrafts, setFreetextDrafts] = useState<Set<number>>(() => new Set());
  const isDirty = pendingSaves > 0 || freetextDrafts.size > 0;
  const guard = useUnsavedChangesWarning(isDirty);

  const handleFreetextDraftChange = useCallback((questionId: number, pending: boolean) => {
    setFreetextDrafts((prev) => {
      const has = prev.has(questionId);
      if (pending === has) return prev;
      const next = new Set(prev);
      if (pending) next.add(questionId);
      else next.delete(questionId);
      return next;
    });
  }, []);

  const load = useCallback(async () => {
    setError(null);
    if (!ref) {
      setError("Ungültiger Link.");
      setLoading(false);
      return;
    }
    try {
      const [cat, pl, det] = await Promise.all([
        getIntakeCatalog(ref),
        getIntakePlan(ref),
        apiFetch<{ status: string; title: string | null }>(
          `/api/readiness/assessments/${ref}`
        ).catch(() => null),
      ]);
      setCatalog(cat);
      setPlan(pl);
      if (det) {
        setStatus(det.status);
        setTitle(det.title);
      }
      const map = new Map<number, IntakeAnswerState>();
      for (const r of cat.responses) {
        map.set(r.question_id, {
          selected_option_ids: r.selected_option_ids ?? [],
          freetext: r.freetext ?? null,
        });
      }
      setAnswers(map);
      setActiveQb((prev) => {
        if (prev) return prev;
        // Deep-Link aus dem Dashboard (#qb-QB3) hat Vorrang.
        if (typeof window !== "undefined") {
          const m = window.location.hash.match(/^#qb-(.+)$/);
          const key = m ? decodeURIComponent(m[1]) : null;
          if (key && cat.qbs.some((q) => q.qb_key === key)) return key;
        }
        const firstIncomplete = cat.qbs.find((qb) => {
          const qs = qb.items.flatMap((i) => i.questions);
          return qs.length > 0 && qs.some((q) => !isAnswered(map.get(q.id)));
        });
        return firstIncomplete?.qb_key ?? cat.qbs[0]?.qb_key ?? null;
      });
    } catch (e) {
      setError(
        e instanceof ApiRequestError ? e.detail : e instanceof Error ? e.message : "Fehler beim Laden."
      );
    } finally {
      setLoading(false);
    }
  }, [ref]);

  useEffect(() => {
    load();
  }, [load]);

  // Issue #41: hashchange-Listener — damit Browser-Back und direkte QB-Anker-Links
  // (#qb-QB2) auch nach dem ersten Laden noch den richtigen QB aktivieren.
  useEffect(() => {
    function onHashChange() {
      const m = window.location.hash.match(/^#qb-(.+)$/);
      if (!m) return;
      const key = decodeURIComponent(m[1]);
      setActiveQb((prev) => {
        // Nur wechseln, wenn der Key bekannt ist (catalog bereits geladen).
        // Wenn catalog noch nicht geladen ist, wird der Key in `load()` ausgelesen.
        if (prev === key) return prev;
        return key;
      });
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  // Plan-Refresh (entkoppelt, leicht entprellt) — die Auswertung folgt den Antworten.
  const planTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const refreshPlan = useCallback(() => {
    if (planTimer.current) clearTimeout(planTimer.current);
    planTimer.current = setTimeout(() => {
      getIntakePlan(ref).then(setPlan).catch(() => {});
    }, 350);
  }, [ref]);

  const handleAnswer = useCallback(
    (questionId: number, optionIds: number[], freetext: string | null) => {
      // Optimistisch setzen.
      let previous: IntakeAnswerState | undefined;
      setAnswers((prev) => {
        previous = prev.get(questionId);
        const next = new Map(prev);
        next.set(questionId, { selected_option_ids: optionIds, freetext });
        return next;
      });
      setSaveError(null);
      // Issue #234: Save-in-flight zählen → isDirty bis Server bestätigt hat.
      setPendingSaves((n) => n + 1);

      putIntakeResponse(ref, questionId, {
        selected_option_ids: optionIds,
        freetext,
      })
        .then(() => refreshPlan())
        .catch((e) => {
          // Rollback + Hinweis.
          setAnswers((prev) => {
            const next = new Map(prev);
            if (previous === undefined) next.delete(questionId);
            else next.set(questionId, previous);
            return next;
          });
          setSaveError(friendlyError(e, "Antwort konnte nicht gespeichert werden."));
        })
        .finally(() => {
          setPendingSaves((n) => Math.max(0, n - 1));
        });
    },
    [ref, refreshPlan]
  );

  async function downloadPdf(path: string, setBusy: (v: boolean) => void) {
    setBusy(true);
    setActionError(null);
    try {
      const { blob, filename } = await apiBlob(path);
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
      setBusy(false);
    }
  }

  const handleDownloadPdf = () =>
    downloadPdf(`/api/readiness/assessments/${ref}/report.pdf`, setDownloadingPdf);
  const handleDownloadPlan = () =>
    downloadPdf(`/api/intake/assessments/${ref}/plan.pdf`, setDownloadingPlan);

  async function handleComplete() {
    setCompleting(true);
    setActionError(null);
    try {
      await apiFetch(`/api/readiness/assessments/${ref}/complete`, { method: "POST" });
      await load();
      setCompleteConfirm(false);
    } catch (e) {
      setActionError(friendlyError(e, "Fehler beim Abschließen."));
    } finally {
      setCompleting(false);
    }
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
        {guard.modal}
        <Alert tone="error">{error}</Alert>
        <button
          className="text-sm text-petrol-700 hover:underline"
          onClick={() => guard.confirmNavigation(() => router.push("/readiness"))}
        >
          ← Zur Übersicht
        </button>
      </div>
    );
  }

  if (!catalog || !plan) return null;

  const pruefteil = catalog.pruefteil === "1b" ? "1b" : "1a";
  const hasContent = catalog.qbs.length > 0;
  const isCompleted = status === "completed";

  // Fortschritt je QB + gesamt (für Navigation, Ring und dezente Gamification).
  const qbStats = catalog.qbs.map((qb) => {
    const qs = qb.items.flatMap((i) => i.questions);
    const answered = qs.filter((q) => isAnswered(answers.get(q.id))).length;
    return { qb, total: qs.length, answered, complete: qs.length > 0 && answered >= qs.length };
  });
  const totalQ = qbStats.reduce((s, x) => s + x.total, 0);
  const answeredQ = qbStats.reduce((s, x) => s + x.answered, 0);
  const pct = totalQ > 0 ? Math.round((answeredQ / totalQ) * 100) : 0;
  const activeIdx = Math.max(0, qbStats.findIndex((x) => x.qb.qb_key === activeQb));
  const active = qbStats[activeIdx];
  const encouragement =
    pct >= 100 ? "Komplett – alle Fragen beantwortet. Stark!"
    : pct === 0 ? "Los geht's – Schritt für Schritt, alles wird gespeichert."
    : pct >= 50 ? `Stark – schon ${pct}% geschafft.`
    : `Schon ${pct}% – dranbleiben lohnt sich.`;

  function goToQb(key: string) {
    setActiveQb(key);
    if (typeof window !== "undefined") {
      // URL-Hash synchronisieren (pushState, kein Router-Reload) → Browser-Back bleibt stabil.
      history.pushState(null, "", `#qb-${encodeURIComponent(key)}`);
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  // Aus dem Maßnahmenplan zum Item springen: erst den QB aktivieren, dann scrollen.
  function jumpToItem(qbKey: string, itemCode: string) {
    setActiveQb(qbKey);
    if (typeof window !== "undefined") {
      setTimeout(() => {
        document
          .getElementById(`intake-item-${itemCode}`)
          ?.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 60);
    }
  }

  return (
    <div className="max-w-7xl mx-auto space-y-4">
      {guard.modal}
      <Link
        href="/readiness"
        className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-petrol-700 transition-colors"
      >
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
        </svg>
        Übersicht
      </Link>

      <div className="rounded-xl border border-gray-200 bg-white p-5">
        <div className="flex flex-col lg:flex-row lg:items-start gap-4">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap mb-1">
              <h1 className="text-lg font-bold text-gray-900 truncate">
                {title ?? "Readiness-Check (Bestandsaufnahme)"}
              </h1>
              <Badge tone={isCompleted ? "green" : "petrol"} dot>
                {isCompleted ? "Abgeschlossen" : "In Bearbeitung"}
              </Badge>
            </div>
            <p className="text-sm text-gray-600 max-w-2xl">
              Beantworten Sie sachliche Fragen zu Ihrem Ist-Stand – kein Selbst-Benoten. Aus Ihren
              Angaben leiten wir ab, was schon gut läuft und wo eine passende Vorlage oder ein
              Prozess-Hinweis konkret weiterhilft. Ihre Antworten fließen direkt in Ihren
              Readiness-Score, das Dashboard und den Report ein.
            </p>
          </div>
          <div className="shrink-0 flex flex-wrap gap-2 items-center">
            <ButtonLink href={`/readiness/${ref}/luecken`} variant="secondary" size="sm">
              Lückenliste
            </ButtonLink>
            <Button
              variant="secondary"
              size="sm"
              onClick={handleDownloadPlan}
              disabled={downloadingPlan}
              loading={downloadingPlan}
            >
              Maßnahmenplan (PDF)
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={handleDownloadPdf}
              disabled={downloadingPdf}
              loading={downloadingPdf}
            >
              Report (PDF)
            </Button>
            {!isCompleted &&
              (completeConfirm ? (
                <span className="flex gap-2 items-center">
                  <span className="text-xs text-gray-600">Wirklich abschließen?</span>
                  <Button
                    size="sm"
                    onClick={handleComplete}
                    disabled={completing}
                    loading={completing}
                    className="bg-ampel-gruen hover:brightness-110"
                  >
                    Ja
                  </Button>
                  <Button variant="secondary" size="sm" onClick={() => setCompleteConfirm(false)}>
                    Abbrechen
                  </Button>
                </span>
              ) : (
                <Button size="sm" onClick={() => setCompleteConfirm(true)}>
                  Abschließen
                </Button>
              ))}
          </div>
        </div>
        {actionError && (
          <div className="mt-3">
            <Alert tone="error">{actionError}</Alert>
          </div>
        )}
      </div>

      {saveError && <Alert tone="error">{saveError}</Alert>}

      {!hasContent ? (
        <Alert tone="info" title="Für diesen Prüfteil noch keine geführte Bestandsaufnahme">
          Nutzen Sie solange die{" "}
          <Link href={`/readiness/${ref}?klassisch=1`} className="underline font-medium">
            klassische Checkliste
          </Link>
          . Die geführte Bestandsaufnahme wird hier sukzessive je Qualitätsbereich freigeschaltet.
        </Alert>
      ) : (
        <>
          {/* Fortschritt + QB-Navigation (sticky) — Springen + dezente Gamification */}
          <div className="sticky top-0 z-20 bg-gray-50/95 backdrop-blur supports-[backdrop-filter]:bg-gray-50/80 rounded-xl border border-gray-200 p-3 space-y-2.5">
            <div className="flex items-center gap-3">
              <ProgressRing pct={pct} />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-gray-800">
                  {answeredQ} von {totalQ} Fragen beantwortet
                </p>
                <p className="text-xs text-gray-500">{encouragement}</p>
              </div>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {qbStats.map((x) => {
                const info = qbInfo(x.qb.qb_key, pruefteil);
                const isActive = x.qb.qb_key === activeQb;
                return (
                  <button
                    key={x.qb.qb_key}
                    type="button"
                    onClick={() => goToQb(x.qb.qb_key)}
                    aria-current={isActive ? "true" : undefined}
                    title={qbFriendly(x.qb.qb_key, pruefteil)}
                    className={`inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg border transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta ${
                      isActive
                        ? "border-cta bg-petrol-50 text-petrol-900 font-medium ring-1 ring-cta"
                        : "border-gray-200 bg-white text-gray-600 hover:border-petrol-300 hover:bg-white"
                    }`}
                  >
                    <span aria-hidden>{info.icon}</span>
                    <span>{x.qb.qb_key}</span>
                    {x.complete ? (
                      <svg className="w-3.5 h-3.5 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5} aria-label="vollständig">
                        <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                      </svg>
                    ) : (
                      <span className="text-gray-400 tabular-nums">{x.answered}/{x.total}</span>
                    )}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="flex flex-col lg:flex-row gap-5 items-start">
            {/* Aktiver Qualitätsbereich (einer nach dem anderen → weniger Scrollen) */}
            <div className="flex-1 min-w-0 space-y-3 w-full">
              {active && (
                <>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-lg leading-none" aria-hidden>
                      {qbInfo(active.qb.qb_key, pruefteil).icon}
                    </span>
                    <h2 className="text-sm font-bold text-gray-800">{active.qb.qb_key}</h2>
                    <span className="text-sm text-gray-500 truncate">
                      {qbFriendly(active.qb.qb_key, pruefteil)}
                    </span>
                    {/* Issue #51: QB-interner Fortschrittsbalken (besonders für QB2 mit ~47 Fragen) */}
                    <span className="ml-auto flex items-center gap-2 shrink-0">
                      <span className="text-xs tabular-nums text-gray-500">
                        {active.answered}/{active.total}
                      </span>
                      <span
                        className="inline-block w-24 h-1.5 rounded-full bg-gray-200 overflow-hidden"
                        aria-label={`${active.answered} von ${active.total} Fragen in diesem QB beantwortet`}
                      >
                        <span
                          className="block h-full rounded-full bg-petrol-500 transition-all duration-300"
                          style={{ width: active.total > 0 ? `${Math.round((active.answered / active.total) * 100)}%` : "0%" }}
                        />
                      </span>
                    </span>
                  </div>
                  <section id={`qb-${active.qb.qb_key}`} className="space-y-3 scroll-mt-24">
                    {active.qb.items.map((item) => (
                      <IntakeBlock
                        key={item.item_id}
                        item={item}
                        qbKey={active.qb.qb_key}
                        assessmentId={catalog.assessment_id}
                        answers={answers}
                        disabled={isCompleted}
                        onAnswer={handleAnswer}
                        onFreetextDraftChange={handleFreetextDraftChange}
                      />
                    ))}
                  </section>
                  <div className="flex items-center justify-between gap-2 pt-1">
                    <Button
                      variant="secondary"
                      size="sm"
                      disabled={activeIdx <= 0}
                      onClick={() => goToQb(qbStats[activeIdx - 1].qb.qb_key)}
                    >
                      ← Zurück
                    </Button>
                    {activeIdx < qbStats.length - 1 ? (
                      <Button size="sm" onClick={() => goToQb(qbStats[activeIdx + 1].qb.qb_key)}>
                        Weiter zu {qbStats[activeIdx + 1].qb.qb_key} →
                      </Button>
                    ) : (
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() =>
                          guard.confirmNavigation(() => router.push(`/readiness/${ref}/luecken`))
                        }
                      >
                        Zur Lückenliste →
                      </Button>
                    )}
                  </div>
                </>
              )}
            </div>

            {/* Auswertung (sticky auf Desktop) */}
            <aside className="w-full lg:w-96 shrink-0 lg:sticky lg:top-4">
              <MassnahmenPlan plan={plan} pruefteil={pruefteil} onJump={jumpToItem} />
            </aside>
          </div>
        </>
      )}
    </div>
  );
}

function ProgressRing({ pct }: { pct: number }) {
  const r = 18;
  const circ = 2 * Math.PI * r;
  const offset = circ * (1 - Math.min(100, Math.max(0, pct)) / 100);
  return (
    <div className="relative w-12 h-12 shrink-0" aria-label={`${pct}% beantwortet`}>
      <svg className="w-12 h-12 -rotate-90" viewBox="0 0 44 44">
        <circle cx="22" cy="22" r={r} fill="none" stroke="#e5e7eb" strokeWidth="4" />
        <circle
          cx="22" cy="22" r={r} fill="none" stroke="#1a5276" strokeWidth="4" strokeLinecap="round"
          strokeDasharray={circ} strokeDashoffset={offset} className="transition-all duration-500"
        />
      </svg>
      <span className="absolute inset-0 flex items-center justify-center text-[11px] font-bold tabular-nums text-gray-700">
        {pct}%
      </span>
    </div>
  );
}
