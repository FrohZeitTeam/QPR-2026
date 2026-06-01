/**
 * Express-Stammdaten (Issue #256, Phase 1).
 *
 * Kompakt-Form mit nur den ~7 EXPRESS_FIELDS aus profil-fields. Re-Used den
 * vorhandenen ProfilFeld-Renderer (1:1 Verhalten wie im Normal-Wizard,
 * keine Duplizierung des Render-Codes). Auto-Save lebt im useAtlasProfil-
 * Hook (debounce + optimistic update) — wir reichen lediglich save()
 * durch und flushen beim Weiter-Klick.
 */
"use client";

import { useMemo } from "react";
import { Alert, Button, Card, CardBody, Spinner } from "@/components/ui";
import { EXPRESS_FIELDS } from "@/lib/profil-fields";
import { useAtlasProfil } from "@/hooks/useAtlasProfil";
import { ProfilFeld } from "./ProfilFeld";

interface Props {
  /** Nutzer hat „weiter zur Inferenz" geklickt — Eltern triggert Phase 2. */
  onWeiter: () => void;
}

export function ExpressStammdaten({ onWeiter }: Props) {
  const {
    profil,
    isLoading,
    loadError,
    saveError,
    isSaving,
    save,
    saveImmediate,
  } = useAtlasProfil();

  const beantwortetSet = useMemo(
    () => new Set(profil?.geantwortete_felder ?? []),
    [profil],
  );

  if (isLoading) {
    return (
      <Card>
        <CardBody className="flex items-center gap-2 justify-center py-10 text-gray-600">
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

  async function handleWeiter() {
    // Offene Debounce-Writes flushen, sonst startet die Inferenz auf
    // veraltetem Server-Stand.
    try {
      await saveImmediate({});
    } catch {
      // saveError rendert der Hook bereits — wir blocken den Flow nicht.
    }
    onWeiter();
  }

  const beantwortet = EXPRESS_FIELDS.filter((f) =>
    beantwortetSet.has(f.feld_pfad),
  ).length;

  return (
    <Card>
      <CardBody className="space-y-4">
        <header className="border-b border-gray-100 pb-3 flex items-start justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-petrol-800">
              Express: Stammdaten
            </h2>
            <p className="mt-1 text-xs text-gray-500">
              Nur die {EXPRESS_FIELDS.length} Felder, die fuer die Tier-A-Sanktionspflichten zwingend
              gebraucht werden. Eingaben werden automatisch gespeichert. ({beantwortet} / {EXPRESS_FIELDS.length})
            </p>
          </div>
          {isSaving && (
            <span className="text-xs text-gray-500 inline-flex items-center gap-1 whitespace-nowrap">
              <Spinner size={12} /> speichert …
            </span>
          )}
        </header>

        {saveError && <Alert tone="error">{saveError}</Alert>}

        <div className="grid grid-cols-1 gap-3">
          {EXPRESS_FIELDS.map((f) => (
            <ProfilFeld
              key={f.feld_pfad}
              feld={f}
              profil={profil}
              beantwortet={beantwortetSet.has(f.feld_pfad)}
              onChange={(pfad, value) => save({ [pfad]: value })}
            />
          ))}
        </div>

        <footer className="flex items-center justify-end pt-3 border-t border-gray-100">
          <span data-tour="inferenz-trigger" className="inline-flex">
            <Button
              type="button"
              onClick={handleWeiter}
              disabled={isSaving}
            >
              Inferenz starten
            </Button>
          </span>
        </footer>
      </CardBody>
    </Card>
  );
}
