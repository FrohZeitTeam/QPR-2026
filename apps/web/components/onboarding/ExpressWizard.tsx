/**
 * Express-Wizard (Issue #256) — 3-Phasen-Orchestrator fuer die Morgen-Pruefung.
 *
 *   Phase 1 (stammdaten)  → Kompakt-Form mit EXPRESS_FIELDS
 *   Phase 2 (inferenz)    → POST /api/cockpit/atlas/inferenz-run + Result-Counts
 *   Phase 3 (tier_a)      → Bulk-Bestaetigung der Tier-A-Pflichten
 *
 * Pragmatischer Pfad: KEIN neuer Backend-Endpunkt — wir orchestrieren ueber
 * die vorhandenen Atlas-Endpunkte. Drip-Default im Normal-Wizard bleibt
 * unangetastet; Express ist ein zweiter, paralleler Pfad.
 *
 * Multi-Mandant: localStorage nutzt das aktive orgId-Set des api-Layers
 * (X-Org-Id Header wird automatisch gesetzt). Hier kein eigener Storage.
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

/** Spiegelt das Result-Shape von POST /api/cockpit/atlas/inferenz-run. */
interface InferenzResult {
  evaluated?: number;
  upserted?: number;
  klaerung_noetig?: number;
  // Weitere Felder werden hier bewusst nicht typisiert — wir rendern nur
  // die drei Counts, alles andere ignorieren wir tolerant.
  [k: string]: unknown;
}

export function ExpressWizard() {
  const router = useRouter();
  const [phase, setPhase] = useState<Phase>("stammdaten");

  // Funnel-Start: feuert genau einmal pro Mount (StrictMode-doppelt-Mount
  // tolerieren wir; Plausible dedupliziert pro Session ohnehin grob).
  useEffect(() => {
    track(TRACK_EVENTS.EXPRESS_MODUS_START);
  }, []);

  // Inferenz-Phase-State
  const [inferenzRunning, setInferenzRunning] = useState(false);
  const [inferenzError, setInferenzError] = useState<string | null>(null);
  const [inferenzResult, setInferenzResult] = useState<InferenzResult | null>(null);

  // Pflichten erst nach erfolgreicher Inferenz laden — sonst zeigt Tier A
  // veraltete (Pre-Profil) Items.
  const {
    pflichten,
    isLoading: pflichtenLoading,
    loadError: pflichtenError,
    reload: reloadPflichten,
    bulkOverride,
    loadDetail,
  } = useAtlasPflichten();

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
        // Pflichten-Liste muss frisch sein, sonst zeigt Tier A den
        // alten Bestand.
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
    // reloadPflichten ist stable via useCallback im Hook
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
              Express: Inferenz laeuft
            </h2>
            <p className="mt-1 text-xs text-gray-500">
              Wir leiten gerade die fuer Sie relevanten Pflichten ab. Das dauert
              ueblicherweise wenige Sekunden.
            </p>
          </header>

          {inferenzRunning && (
            <div className="flex items-center gap-3 rounded-md border border-petrol-200 bg-petrol-50 px-4 py-3 text-sm text-petrol-800">
              <Spinner size={18} />
              Atlas-Inferenz laeuft — Sanktionen werden gewichtet …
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
                  <Spinner size={12} /> Tier-A-Pflichten werden geladen …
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
                  Tier-A-Pflichten ansehen
                </Button>
              </div>
            </div>
          )}
        </CardBody>
      </Card>
    );
  }

  // Phase 3: tier_a
  if (pflichtenLoading || pflichten === null) {
    return (
      <Card>
        <CardBody className="flex items-center gap-2 justify-center py-10 text-gray-600">
          <Spinner size={18} />
          Pflichten werden geladen …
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
        track(TRACK_EVENTS.ONBOARDING_COMPLETE, { variant: "express" });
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
