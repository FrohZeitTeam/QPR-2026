"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams } from "next/navigation";
import { apiFetch, apiBlob, ApiRequestError } from "@/lib/api";
import { GapList } from "@/components/readiness/GapList";
import { PageHeader, Card, CardBody, Badge, Alert, Spinner, ButtonLink, Button } from "@/components/ui";
import type { GapsResponse } from "@/lib/types";

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function LueckenPage() {
  const params = useParams();
  const assessmentRef = params.id ? String(params.id) : "";

  const [gaps, setGaps] = useState<GapsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const data = await apiFetch<GapsResponse>(
        `/api/readiness/assessments/${assessmentRef}/gaps`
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
  }, [assessmentRef]);

  useEffect(() => {
    load();
  }, [load]);

  const [csvBusy, setCsvBusy] = useState(false);
  async function downloadCsv() {
    setCsvBusy(true);
    try {
      const { blob, filename } = await apiBlob(
        `/api/readiness/assessments/${assessmentRef}/gaps.csv`
      );
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename || "qpr-luecken.csv";
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
    } catch {
      setError("CSV-Export fehlgeschlagen.");
    } finally {
      setCsvBusy(false);
    }
  }

  const backLink = (
    <ButtonLink
      href={`/readiness/${assessmentRef}`}
      variant="ghost"
      size="sm"
      leftIcon={
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
        </svg>
      }
      className="-ml-2"
    >
      Zurück zum Readiness-Check
    </ButtonLink>
  );

  return (
    <div className="max-w-3xl mx-auto">
      <PageHeader
        eyebrow={backLink}
        title="Lückenliste"
        description="Prüfpunkte mit Handlungsbedarf, gruppiert nach Qualitätsbereich. Unbeantwortete Punkte auftragsabhängiger Leistungen zählen nicht mit — erst Ihre aktive Bewertung macht daraus eine Lücke."
        actions={
          gaps ? (
            <div className="flex items-center gap-3">
              <Badge tone={gaps.total_gaps > 0 ? "red" : "green"}>
                {gaps.total_gaps} {gaps.total_gaps === 1 ? "Lücke" : "Lücken"}
              </Badge>
              {gaps.total_gaps > 0 && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={downloadCsv}
                  disabled={csvBusy}
                  leftIcon={
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M12 10v6m0 0l-3-3m3 3l3-3M3 17V7a2 2 0 012-2h6l2 2h6a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2z" />
                    </svg>
                  }
                >
                  {csvBusy ? "Export …" : "Als CSV (Excel)"}
                </Button>
              )}
            </div>
          ) : undefined
        }
      />

      <div className="space-y-5">
        {/* Error */}
        {gaps && (gaps.auftragsabhaengig_offen ?? 0) > 0 && (
        <Alert tone="info">
          {gaps.auftragsabhaengig_offen} Prüfpunkt
          {gaps.auftragsabhaengig_offen === 1 ? "" : "e"} zu auftragsabhängigen
          Leistungen {gaps.auftragsabhaengig_offen === 1 ? "wartet" : "warten"} noch auf Ihre
          Zuordnung: Bietet Ihr Dienst die Leistung an? Falls nicht, im Check als
          „entfällt“ markieren — falls ja, bewerten. Erst dann fließen sie hier ein.
        </Alert>
      )}

      {error && <Alert tone="error">{error}</Alert>}

        {/* Loading */}
        {loading && (
          <div className="flex items-center justify-center h-48 text-petrol-600">
            <Spinner size={32} />
          </div>
        )}

        {/* Dringlichkeits-Überblick (Design-Refresh #111): Kritisch/Wichtig/Hinweis */}
        {!loading && gaps && gaps.total_gaps > 0 && (() => {
          const all = Object.values(gaps.gaps_by_qb).flat();
          const kritisch = all.filter((g) => g.status === "D" || g.status === "nein").length;
          const wichtig = all.filter((g) => g.status === "C").length;
          const hinweis = all.length - kritisch - wichtig;
          const cards = [
            { n: kritisch, label: "Kritisch", sub: "D / nein · negative Folgen", cls: "border-l-ampel-rot", num: "bg-ampel-rot" },
            { n: wichtig, label: "Wichtig", sub: "C · Handlungsbedarf", cls: "border-l-ampel-orange", num: "bg-ampel-orange" },
            { n: hinweis, label: "Hinweis", sub: "B / teilweise / offen", cls: "border-l-ampel-gelb", num: "bg-ampel-gelb" },
          ];
          return (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              {cards.map((c) => (
                <div key={c.label} className={`flex items-center gap-3 rounded-xl border border-gray-200 ${c.cls} border-l-4 bg-white p-4`}>
                  <span className={`grid h-9 w-9 flex-none place-items-center rounded-lg text-sm font-extrabold text-white ${c.num}`}>
                    {c.n}
                  </span>
                  <div className="min-w-0">
                    <p className="text-sm font-bold text-gray-800">{c.label}</p>
                    <p className="text-xs text-gray-500">{c.sub}</p>
                  </div>
                </div>
              ))}
            </div>
          );
        })()}

        {/* Content */}
        {!loading && gaps && (
          <Card>
            <CardBody>
              <GapList
                gapsByQb={gaps.gaps_by_qb}
                totalGaps={gaps.total_gaps}
                assessmentId={gaps.assessment_id}
                assessmentRef={assessmentRef}
              />
            </CardBody>
          </Card>
        )}

        {/* Footer back link */}
        {!loading && (
          <ButtonLink
            href={`/readiness/${assessmentRef}`}
            variant="primary"
            leftIcon={
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
              </svg>
            }
          >
            Zur Bearbeitung
          </ButtonLink>
        )}
      </div>
    </div>
  );
}
