"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { ApiRequestError } from "@/lib/api";
import { friendlyError } from "@/lib/errors";
import { Alert, Spinner, Badge } from "@/components/ui";
import { IntakeBlock, type IntakeAnswerState } from "@/components/readiness/IntakeBlock";
import { MassnahmenPlan } from "@/components/readiness/MassnahmenPlan";
import {
  getIntakeCatalog,
  getIntakePlan,
  putIntakeResponse,
  type IntakeCatalog,
  type IntakePlan,
} from "@/lib/intake";
import { qbFriendly } from "@/lib/qb-labels";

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

  const load = useCallback(async () => {
    setError(null);
    if (!ref) {
      setError("Ungültiger Link.");
      setLoading(false);
      return;
    }
    try {
      const [cat, pl] = await Promise.all([getIntakeCatalog(ref), getIntakePlan(ref)]);
      setCatalog(cat);
      setPlan(pl);
      const map = new Map<number, IntakeAnswerState>();
      for (const r of cat.responses) {
        map.set(r.question_id, {
          selected_option_ids: r.selected_option_ids ?? [],
          freetext: r.freetext ?? null,
        });
      }
      setAnswers(map);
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
        });
    },
    [ref, refreshPlan]
  );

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
        <button className="text-sm text-petrol-700 hover:underline" onClick={() => router.push(`/readiness/${ref}`)}>
          ← Zurück zum Check
        </button>
      </div>
    );
  }

  if (!catalog || !plan) return null;

  const pruefteil = catalog.pruefteil === "1b" ? "1b" : "1a";
  const hasContent = catalog.qbs.length > 0;

  return (
    <div className="max-w-7xl mx-auto space-y-4">
      <Link
        href={`/readiness/${ref}`}
        className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-petrol-700 transition-colors"
      >
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
        </svg>
        Zurück zum Check
      </Link>

      <div className="rounded-xl border border-gray-200 bg-white p-5">
        <div className="flex items-center gap-2 flex-wrap mb-1">
          <h1 className="text-lg font-bold text-gray-900">Geführte Bestandsaufnahme</h1>
          <Badge tone="petrol" dot>
            Neu
          </Badge>
        </div>
        <p className="text-sm text-gray-600 max-w-2xl">
          Beantworten Sie sachliche Fragen zu Ihrem Ist-Stand – kein Selbst-Benoten. Aus Ihren
          Angaben leiten wir ab, was schon gut läuft und wo eine passende Vorlage oder ein
          Prozess-Hinweis konkret weiterhilft. Ihre Antworten fließen direkt in Ihren
          Readiness-Score, das Dashboard und den Report ein.
        </p>
      </div>

      {saveError && <Alert tone="error">{saveError}</Alert>}

      {!hasContent ? (
        <Alert tone="info" title="Für diesen Prüfteil noch keine geführte Bestandsaufnahme">
          Nutzen Sie solange die{" "}
          <Link href={`/readiness/${ref}`} className="underline font-medium">
            klassische Checkliste
          </Link>
          . Die geführte Bestandsaufnahme wird hier sukzessive je Qualitätsbereich freigeschaltet.
        </Alert>
      ) : (
        <div className="flex flex-col lg:flex-row gap-5 items-start">
          {/* Fragen */}
          <div className="flex-1 min-w-0 space-y-6 w-full">
            {catalog.qbs.map((qb) => (
              <section key={qb.qb_key} className="space-y-2">
                <div className="flex items-baseline gap-2">
                  <h2 className="text-sm font-bold text-gray-800">{qb.qb_key}</h2>
                  <span className="text-sm text-gray-500">{qbFriendly(qb.qb_key, pruefteil)}</span>
                </div>
                <div className="space-y-3">
                  {qb.items.map((item) => (
                    <IntakeBlock
                      key={item.item_id}
                      item={item}
                      qbKey={qb.qb_key}
                      assessmentId={catalog.assessment_id}
                      answers={answers}
                      onAnswer={handleAnswer}
                    />
                  ))}
                </div>
              </section>
            ))}
          </div>

          {/* Auswertung (sticky auf Desktop) */}
          <aside className="w-full lg:w-96 shrink-0 lg:sticky lg:top-4">
            <MassnahmenPlan plan={plan} pruefteil={pruefteil} />
          </aside>
        </div>
      )}
    </div>
  );
}
