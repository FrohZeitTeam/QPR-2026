"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams } from "next/navigation";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { GapList } from "@/components/readiness/GapList";
import { PageHeader, Card, CardBody, Badge, Alert, Spinner, ButtonLink } from "@/components/ui";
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
        description="Prüfpunkte mit Handlungsbedarf, gruppiert nach Qualitätsbereich."
        actions={
          gaps ? (
            <Badge tone={gaps.total_gaps > 0 ? "red" : "green"}>
              {gaps.total_gaps} {gaps.total_gaps === 1 ? "Lücke" : "Lücken"}
            </Badge>
          ) : undefined
        }
      />

      <div className="space-y-5">
        {/* Error */}
        {error && <Alert tone="error">{error}</Alert>}

        {/* Loading */}
        {loading && (
          <div className="flex items-center justify-center h-48 text-petrol-600">
            <Spinner size={32} />
          </div>
        )}

        {/* Content */}
        {!loading && gaps && (
          <Card>
            <CardBody>
              <GapList
                gapsByQb={gaps.gaps_by_qb}
                totalGaps={gaps.total_gaps}
                assessmentId={gaps.assessment_id}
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
