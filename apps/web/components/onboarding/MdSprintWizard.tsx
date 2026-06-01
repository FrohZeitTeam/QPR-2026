/**
 * MD-Sprint-Wizard (Issue #279) — 30-Tage-MD-Sprint-Pfad.
 *
 * Eigener Onboarding-Pfad fuer User, die NUR die MD-Pruefung vorbereiten
 * wollen. Im Wesentlichen ein Filter auf den Express-Modus:
 *
 *   Phase 1 (stammdaten) → identisch zu Express (Kompakt-Form)
 *   Phase 2 (inferenz)   → POST /api/cockpit/atlas/inferenz-run
 *   Phase 3 (tier_a)     → Bulk-Bestaetigung, MIT nur_md=true im Hook
 *                          (= nur Pflichten mit md_qpr_aspekt.betrifft)
 *
 * Wir nutzen useAtlasPflichten({ nurMd: true }) — der Hook reicht das
 * Query-Param an /api/cockpit/atlas/relevante-pflichten?nur_md=true
 * durch. Keine neue Tabelle, kein neuer Endpoint.
 *
 * Bewusst KEINE Verallgemeinerung des ExpressWizards via Prop: die
 * Header-Texte/Coach-Sprache des MD-Sprints („die Pflichten die der MD
 * wahrscheinlich sehen will") wirken im Pruefungs-Kontext anders als
 * der Morgen-Pruefungs-Express-Modus. Lieber zwei klare Wizards mit
 * gemeinsamer Inneneinheit (ExpressStammdaten + ExpressTierA werden
 * direkt wiederverwendet).
 */
"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Alert, Button, Card, CardBody, Spinner } from "@/components/ui";
import { useAtlasPflichten } from "@/hooks/useAtlasPflichten";
import { ExpressStammdaten } from "./ExpressStammdaten";
import { ExpressTierA } from "./ExpressTierA";
import { TRACK_EVENTS, track } from "@/lib/track";

type Phase = "stammdaten" | "inferenz" | "tier_a";

interface InferenzResult {
  evaluated?: number;
  upserted?: number;
  klaerung_noetig?: number;
  [k: string]: unknown;
}

export function MdSprintWizard() {
  const router = useRouter();
  const [phase, setPhase] = useState<Phase>("stammdaten");

  // MD-Sprint-Start als Conversion-Event (Funnel-Stufe).
  useEffect(() => {
    track(TRACK_EVENTS.MD_SPRINT_START);
  }, []);

  const [inferenzRunning, setInferenzRunning] = useState(false);
  const [inferenzError, setInferenzError] = useState<string | null>(null);
  const [inferenzResult, setInferenzResult] = useState<InferenzResult | null>(null);

  // Issue #279: nurMd=true => GET /relevante-pflichten?nur_md=true
  // Im Tier-A-Schritt sieht der User damit ausschliesslich
  // md_qpr_aspekt-relevante Pflichten — der ExpressTierA-Filter auf
  // tier='A' bleibt aktiv, wirkt jetzt aber im MD-Pool.
  const {
    pflichten,
    isLoading: pflichtenLoading,
    loadError: pflichtenError,
    reload: reloadPflichten,
    bulkOverride,
    loadDetail,
  } = useAtlasPflichten({ nurMd: true });

  useEffect(() => {
    if (phase !== "inferenz") return;
    let abandoned = false;
    setInferenzRunning(true);
    setInferenzError(null);
    setInferenzResult(null);
    apiFetch<InferenzResult>("/api/cockpit/atlas/inferenz-run", { method: "POST" })
      .then((res) => {
        if (abandoned) return;
        setInferenzResult(res ?? {});
        reloadPflichten();
      })
      .catch((e) => {
        if (abandoned) return;
        setInferenzError(
          e instanceof ApiRequestError
            ? e.detail
            : e instanceof Error
              ? e.message
              : "Inferenz konnte nicht gestartet werden.",
        );
      })
      .finally(() => {
        if (!abandoned) setInferenzRunning(false);
      });
    return () => {
      abandoned = true;
    };
  }, [phase, reloadPflichten]);

  if (phase === "stammdaten") {
    return <ExpressStammdaten onWeiter={() => setPhase("inferenz")} />;
  }

  if (phase === "inferenz") {
    return (
      <Card>
        <CardBody className="space-y-4">
          <header className="border-b border-gray-100 pb-3">
            <h2 className="text-lg font-semibold text-petrol-800">
              MD-Sprint: Inferenz laeuft
            </h2>
            <p className="mt-1 text-xs text-gray-500">
              Wir leiten gerade die MD-relevanten Pflichten ab. Das dauert
              ueblicherweise wenige Sekunden.
            </p>
          </header>

          {inferenzRunning && (
            <div className="flex items-center gap-3 rounded-md border border-petrol-200 bg-petrol-50 px-4 py-3 text-sm text-petrol-800">
              <Spinner size={18} />
              Atlas-Inferenz laeuft — MD-Pruefset wird gewichtet …
            </div>
          )}

          {inferenzError && (
            <Alert tone="error">
              {inferenzError}
              <div className="mt-2">
                <Button
                  variant="secondary"
                  type="button"
                  onClick={() => setPhase("stammdaten")}
                >
                  Zurueck zu Stammdaten
                </Button>
              </div>
            </Alert>
          )}

          {!inferenzRunning && !inferenzError && inferenzResult && (
            <div className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-sm">
                <ResultBox
                  label="Geprueft"
                  value={inferenzResult.evaluated ?? null}
                  tone="petrol"
                />
                <ResultBox
                  label="Aktualisiert"
                  value={inferenzResult.upserted ?? null}
                  tone="green"
                />
                <ResultBox
                  label="Klaerung noetig"
                  value={inferenzResult.klaerung_noetig ?? null}
                  tone="amber"
                />
              </div>
              {pflichtenLoading && (
                <p className="text-xs text-gray-500 inline-flex items-center gap-2">
                  <Spinner size={12} /> MD-Pflichten werden geladen …
                </p>
              )}
              {pflichtenError && (
                <Alert tone="error">{pflichtenError}</Alert>
              )}
              <div className="flex justify-end">
                <Button
                  type="button"
                  onClick={() => setPhase("tier_a")}
                  disabled={pflichtenLoading || !!pflichtenError || pflichten === null}
                >
                  MD-Pflichten ansehen
                </Button>
              </div>
            </div>
          )}
        </CardBody>
      </Card>
    );
  }

  // Phase 3: tier_a — ExpressTierA arbeitet ueber den md-gefilterten Pool.
  if (pflichtenLoading || pflichten === null) {
    return (
      <Card>
        <CardBody className="flex items-center gap-2 justify-center py-10 text-gray-600">
          <Spinner size={18} />
          MD-Pflichten werden geladen …
        </CardBody>
      </Card>
    );
  }

  if (pflichtenError) {
    return (
      <Card>
        <CardBody>
          <Alert tone="error">{pflichtenError}</Alert>
        </CardBody>
      </Card>
    );
  }

  return (
    <ExpressTierA
      pflichten={pflichten}
      loadDetail={loadDetail}
      bulkOverride={bulkOverride}
      onFertig={() => {
        track(TRACK_EVENTS.ONBOARDING_COMPLETE, { variant: "md_sprint" });
        router.push("/cockpit/atlas");
      }}
    />
  );
}

function ResultBox({
  label,
  value,
  tone,
}: {
  label: string;
  value: number | null;
  tone: "petrol" | "green" | "amber";
}) {
  const toneClass =
    tone === "green"
      ? "border-green-200 bg-green-50 text-green-800"
      : tone === "amber"
        ? "border-amber-200 bg-amber-50 text-amber-800"
        : "border-petrol-200 bg-petrol-50 text-petrol-800";
  return (
    <div className={`rounded-md border px-3 py-2 ${toneClass}`}>
      <div className="text-xs uppercase tracking-wide">{label}</div>
      <div className="text-lg font-semibold">{value ?? "—"}</div>
    </div>
  );
}
