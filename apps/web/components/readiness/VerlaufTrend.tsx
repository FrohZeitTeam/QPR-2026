"use client";

/**
 * VerlaufTrend (#Versionierung) — Jahres-Verlauf der abgeschlossenen
 * Readiness-Checks: pro Prüfjahr der zuletzt abgeschlossene Stand mit
 * Gesamt-Ampel/Bearbeitungsstand, QB-Ampeln und der Veränderung zum Vorjahr,
 * damit Verbesserungen über die Jahre erkennbar werden.
 */

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api";
import type { AmpelValue, VerlaufJahr, VerlaufResponse } from "@/lib/types";
import { ampelTone, qbLabel, TONE_CHIP_CLASS } from "@/lib/qb-labels";
import { AmpelBadge } from "@/components/ui/Ampel";
import { Spinner } from "@/components/ui";

function fmtDate(iso: string | null): string {
  if (!iso) return "–";
  return new Intl.DateTimeFormat("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(new Date(iso));
}

/** Backend-Ampel ("grau"/"n/a"/…) auf den 4-Werte-Typ der AmpelBadge abbilden. */
function toAmpelValue(a: string): AmpelValue {
  if (a === "gruen" || a === "gelb" || a === "rot") return a;
  return "n/a";
}

const CHANGE_META: Record<string, { icon: string; cls: string; sr: string }> = {
  besser: { icon: "▲", cls: "text-ampel-gruen", sr: "verbessert" },
  schlechter: { icon: "▼", cls: "text-ampel-rot", sr: "verschlechtert" },
  gleich: { icon: "", cls: "text-gray-400", sr: "unverändert" },
};

function VerlaufRow({
  jahr,
  onOpen,
}: {
  jahr: VerlaufJahr;
  onOpen: () => void;
}) {
  const qbKeys = Object.keys(jahr.qb_ampeln).sort();
  const besser = Object.values(jahr.qb_changes).filter((c) => c === "besser").length;
  const schlechter = Object.values(jahr.qb_changes).filter((c) => c === "schlechter").length;
  const hasPrev = jahr.score_delta !== null || Object.keys(jahr.qb_changes).length > 0;

  return (
    <button
      type="button"
      onClick={onOpen}
      className="w-full text-left bg-white border border-gray-200 rounded-lg p-4 hover:border-petrol-300 hover:shadow-sm transition-all group focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-1"
    >
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div className="flex items-baseline gap-2">
          <span className="text-2xl font-bold text-petrol-800 tabular-nums">
            {jahr.pruefjahr}
          </span>
          <span className="text-xs text-gray-400">
            Stand {fmtDate(jahr.completed_at)}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <AmpelBadge value={toAmpelValue(jahr.overall_ampel)} score={jahr.overall_score} size="sm" />
        </div>
      </div>

      {/* Veränderung zum Vorjahr */}
      {hasPrev && (
        <div className="mt-2 flex items-center gap-3 text-xs flex-wrap">
          {besser > 0 && (
            <span className="inline-flex items-center gap-1 text-ampel-gruen font-medium">
              <span aria-hidden>▲</span> {besser} Bereich{besser === 1 ? "" : "e"} verbessert
            </span>
          )}
          {schlechter > 0 && (
            <span className="inline-flex items-center gap-1 text-ampel-rot font-medium">
              <span aria-hidden>▼</span> {schlechter} Bereich{schlechter === 1 ? "" : "e"} verschlechtert
            </span>
          )}
          {besser === 0 && schlechter === 0 && (
            <span className="text-gray-400">Ampeln unverändert ggü. Vorjahr</span>
          )}
        </div>
      )}

      {/* QB-Ampeln je Bereich */}
      <div className="mt-3 flex flex-wrap gap-1.5">
        {qbKeys.map((qb) => {
          const tone = ampelTone(jahr.qb_ampeln[qb]);
          const change = jahr.qb_changes[qb];
          const meta = change ? CHANGE_META[change] : undefined;
          return (
            <span
              key={qb}
              className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-medium ${TONE_CHIP_CLASS[tone]}`}
              title={`${qbLabel(qb)}${meta && meta.sr !== "unverändert" ? ` — ${meta.sr} ggü. Vorjahr` : ""}`}
            >
              {qb}
              {meta && meta.icon && (
                <span className={meta.cls} aria-label={meta.sr}>
                  {meta.icon}
                </span>
              )}
            </span>
          );
        })}
      </div>
    </button>
  );
}

export function VerlaufTrend() {
  const router = useRouter();
  const [data, setData] = useState<VerlaufResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<VerlaufResponse>("/api/readiness/verlauf")
      .then(setData)
      .catch(() => setData({ jahre: [], anzahl_jahre: 0 }))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-20 text-petrol-600">
        <Spinner size={24} />
      </div>
    );
  }
  if (!data || data.anzahl_jahre === 0) return null;

  return (
    <section aria-labelledby="verlauf-heading" className="space-y-3">
      <div>
        <h2 id="verlauf-heading" className="text-sm font-semibold text-gray-500 uppercase tracking-wide">
          Verlauf &amp; Trend
        </h2>
        <p className="text-xs text-gray-500 mt-1">
          Ihr abgeschlossener Stand je Prüfjahr — so sehen Sie Verbesserungen über die Jahre.
          {data.anzahl_jahre === 1 && " Ab dem nächsten abgeschlossenen Jahr zeigen wir die Veränderung."}
        </p>
      </div>
      <div className="space-y-2">
        {data.jahre.map((jahr) => (
          <VerlaufRow
            key={jahr.assessment_id}
            jahr={jahr}
            onOpen={() => router.push(`/readiness/${jahr.public_token}`)}
          />
        ))}
      </div>
    </section>
  );
}
