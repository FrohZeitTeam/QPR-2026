/**
 * Profil-First-Wizard (Issue #251).
 *
 * 6-Schritte-Flow:
 *   1: Organisation & Größe
 *   2: Leistungs-Mix
 *   3: Betrieb & IT
 *   4: Bestehende Rollen
 *   5: Anlass-Trigger
 *   6: Review + "Inferenz starten"
 *
 * Auto-Save pro Feld-Change (debounced 500 ms im Hook). "Weiter" forciert
 * sofortiges Flushen offener Änderungen, damit der Server immer den aktuellen
 * Stand sieht, bevor man springt.
 */
"use client";

import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Alert, Button, Card, CardBody, Spinner } from "@/components/ui";
import {
  fieldsForSchritt,
  PROFIL_FIELDS,
  SCHRITT_TITEL,
  type ProfilFeldDef,
} from "@/lib/profil-fields";
import { useAtlasProfil } from "@/hooks/useAtlasProfil";
import { ProfilFeld } from "./ProfilFeld";

type Schritt = 1 | 2 | 3 | 4 | 5 | 6;
const ALL_SCHRITTE: Schritt[] = [1, 2, 3, 4, 5, 6];

export function ProfilWizard() {
  const router = useRouter();
  const {
    profil,
    isLoading,
    loadError,
    saveError,
    isSaving,
    save,
    saveImmediate,
  } = useAtlasProfil();

  const [schritt, setSchritt] = useState<Schritt>(1);
  const [inferenzRunning, setInferenzRunning] = useState(false);
  const [inferenzError, setInferenzError] = useState<string | null>(null);

  // Wieviele Felder pro Schritt beantwortet?
  const fortschritt = useMemo(() => {
    const out: Record<Schritt, { gesamt: number; beantwortet: number }> = {
      1: { gesamt: 0, beantwortet: 0 },
      2: { gesamt: 0, beantwortet: 0 },
      3: { gesamt: 0, beantwortet: 0 },
      4: { gesamt: 0, beantwortet: 0 },
      5: { gesamt: 0, beantwortet: 0 },
      6: { gesamt: 0, beantwortet: 0 },
    };
    if (!profil) return out;
    const beantwortet = new Set(profil.geantwortete_felder);
    for (const f of PROFIL_FIELDS) {
      out[f.schritt].gesamt += 1;
      if (beantwortet.has(f.feld_pfad)) out[f.schritt].beantwortet += 1;
    }
    return out;
  }, [profil]);

  if (isLoading) {
    return (
      <Card>
        <CardBody className="flex items-center gap-2 text-gray-600 py-10 justify-center">
          <Spinner size={18} />
          Profil wird geladen …
        </CardBody>
      </Card>
    );
  }

  if (loadError || !profil) {
    return (
      <Card>
        <CardBody>
          <Alert tone="error">
            {loadError ?? "Profil konnte nicht geladen werden."}
          </Alert>
        </CardBody>
      </Card>
    );
  }

  const aktuelleFelder: ProfilFeldDef[] = fieldsForSchritt(schritt);
  const beantwortetSet = new Set(profil.geantwortete_felder);

  async function handleNext() {
    setInferenzError(null);
    if (schritt === 6) {
      await handleInferenzStart();
      return;
    }
    // sicherstellen, dass offene Debounce-Writes draußen sind, bevor wir
    // weiterspringen — sonst sieht Schritt N+1 evtl. veraltete Defaults.
    try {
      await saveImmediate({});
    } catch {
      // Fehler werden im Hook via saveError gerendert.
    }
    setSchritt((s) => (Math.min(6, s + 1) as Schritt));
  }

  function handleBack() {
    setSchritt((s) => (Math.max(1, s - 1) as Schritt));
  }

  async function handleInferenzStart() {
    setInferenzRunning(true);
    setInferenzError(null);
    try {
      // Erst alle offenen Writes flushen
      await saveImmediate({});
      // Dann Inferenz triggern (#248)
      await apiFetch("/api/cockpit/atlas/inferenz-run", { method: "POST" });
      router.push("/dashboard");
    } catch (e) {
      setInferenzError(
        e instanceof ApiRequestError
          ? e.detail
          : e instanceof Error
            ? e.message
            : "Inferenz konnte nicht gestartet werden.",
      );
    } finally {
      setInferenzRunning(false);
    }
  }

  return (
    <div className="space-y-6" data-tour="profil-wizard">
      {/* Progress-Indicator */}
      <Card>
        <CardBody className="py-4">
          <ol className="flex items-center justify-between gap-2">
            {ALL_SCHRITTE.map((n) => {
              const aktiv = n === schritt;
              const fertig = fortschritt[n].gesamt > 0
                && fortschritt[n].beantwortet === fortschritt[n].gesamt;
              return (
                <li key={n} className="flex-1">
                  <button
                    type="button"
                    onClick={() => setSchritt(n)}
                    className={`w-full text-left rounded-md px-2 py-2 transition-colors border ${
                      aktiv
                        ? "border-cta bg-petrol-50 text-petrol-800"
                        : fertig
                          ? "border-green-200 bg-green-50 text-green-800 hover:bg-green-100"
                          : "border-gray-200 bg-white text-gray-600 hover:bg-gray-50"
                    }`}
                    aria-current={aktiv ? "step" : undefined}
                  >
                    <div className="flex items-center gap-2">
                      <span
                        className={`inline-flex items-center justify-center h-6 w-6 rounded-full text-xs font-semibold ${
                          aktiv
                            ? "bg-cta text-white"
                            : fertig
                              ? "bg-green-600 text-white"
                              : "bg-gray-200 text-gray-700"
                        }`}
                      >
                        {fertig ? "✓" : n}
                      </span>
                      <span className="text-xs sm:text-sm font-medium truncate">
                        {SCHRITT_TITEL[n]}
                      </span>
                    </div>
                    {n !== 6 && (
                      <div className="mt-1 text-[10px] text-gray-500">
                        {fortschritt[n].beantwortet} / {fortschritt[n].gesamt}
                      </div>
                    )}
                  </button>
                </li>
              );
            })}
          </ol>
        </CardBody>
      </Card>

      {/* Schritt-Inhalt */}
      <Card>
        <CardBody className="space-y-4">
          <header className="flex items-center justify-between gap-3 border-b border-gray-100 pb-3">
            <div>
              <h2 className="text-lg font-semibold text-petrol-800">
                Schritt {schritt}: {SCHRITT_TITEL[schritt]}
              </h2>
              {schritt !== 6 && (
                <p className="mt-0.5 text-xs text-gray-500">
                  Eingaben werden automatisch gespeichert.
                </p>
              )}
            </div>
            {isSaving && (
              <span className="text-xs text-gray-500 inline-flex items-center gap-1">
                <Spinner size={12} /> wird gespeichert …
              </span>
            )}
          </header>

          {saveError && (
            <Alert tone="error">{saveError}</Alert>
          )}

          {schritt < 6 ? (
            <div className="grid grid-cols-1 gap-3">
              {aktuelleFelder.map((f) => (
                <ProfilFeld
                  key={f.feld_pfad}
                  feld={f}
                  profil={profil}
                  beantwortet={beantwortetSet.has(f.feld_pfad)}
                  onChange={(pfad, value) => save({ [pfad]: value })}
                />
              ))}
            </div>
          ) : (
            <ReviewPanel
              beantwortet={profil.geantwortete_felder.length}
              gesamt={PROFIL_FIELDS.length}
              error={inferenzError}
            />
          )}

          <footer className="flex items-center justify-between pt-3 border-t border-gray-100">
            <Button
              type="button"
              variant="secondary"
              onClick={handleBack}
              disabled={schritt === 1 || inferenzRunning}
            >
              Zurück
            </Button>
            <Button
              type="button"
              onClick={handleNext}
              loading={inferenzRunning}
              disabled={isSaving && schritt !== 6}
            >
              {schritt === 6
                ? "Profil speichern und Inferenz starten"
                : "Weiter"}
            </Button>
          </footer>
        </CardBody>
      </Card>
    </div>
  );
}

function ReviewPanel({
  beantwortet,
  gesamt,
  error,
}: {
  beantwortet: number;
  gesamt: number;
  error: string | null;
}) {
  const offen = gesamt - beantwortet;
  return (
    <div className="space-y-3">
      <p className="text-sm text-gray-700">
        <strong>{beantwortet}</strong> von {gesamt} Profil-Feldern wurden
        explizit beantwortet. {offen > 0
          ? `Die übrigen ${offen} bleiben auf den Branchen-Defaults — Sie können diese später jederzeit präzisieren.`
          : "Alle Felder sind beantwortet."}
      </p>
      <p className="text-sm text-gray-700">
        Mit „Inferenz starten" werden die für Ihren Pflegedienst relevanten
        Pflichten ermittelt und im Cockpit angezeigt. Sie können einzelne
        Status-Vorschläge danach jederzeit anpassen.
      </p>
      {error && <Alert tone="error">{error}</Alert>}
    </div>
  );
}
