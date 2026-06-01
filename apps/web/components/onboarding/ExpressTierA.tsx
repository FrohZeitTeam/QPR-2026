/**
 * Express Tier-A-Bulk-Bestaetigung (Issue #256, Phase 3).
 *
 * Laedt GET /relevante-pflichten, filtert auf tier='A', sortiert nach
 * Sanktionsrisiko, rendert pro Pflicht eine Card mit Toggle „bereits
 * erfuellt" (Default UNAKTIV — kein false-positive). Submit feuert
 * Promise.allSettled-Bulk-POSTs via useAtlasPflichten.bulkOverride und
 * rendert fehlgeschlagene Items separat.
 *
 * Sortier-Key: rank = (hat_sanktion ? 0 : 1) * 1000
 *                   + (geldbusse_bis_eur ?? 0) * -1
 *                   + id-Tiebreaker
 * → hoechstes Sanktionsrisiko zuerst, dann stabil nach id.
 *
 * Sanktions-Daten kommen aus dem PflichtDetail-Endpoint (loadDetail).
 * Wir laden die Details fuer Tier-A parallel beim ersten Render — dort
 * sind sowohl `sanktion` als auch das tiefere Sortierkriterium drin.
 */
"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Alert,
  Badge,
  Button,
  Card,
  CardBody,
  Spinner,
} from "@/components/ui";
import type {
  BulkOverrideItem,
  BulkOverrideResult,
  PflichtDetail,
  PflichtMitStatus,
} from "@/hooks/useAtlasPflichten";

interface Props {
  pflichten: PflichtMitStatus[];
  loadDetail: (pflicht_id: string) => Promise<PflichtDetail>;
  bulkOverride: (items: BulkOverrideItem[]) => Promise<BulkOverrideResult[]>;
  /** Hat der User abgeschlossen — Eltern navigiert weg. */
  onFertig: () => void;
}

interface TierARow {
  pflicht: PflichtMitStatus;
  detail: PflichtDetail | null;
  detailError: string | null;
}

function sortRank(row: TierARow): number {
  const s = row.detail?.sanktion ?? null;
  const hatSanktion = s !== null && (s.ordnungswidrigkeit || (s.geldbusse_bis_eur ?? 0) > 0);
  const sanktionBucket = hatSanktion ? 0 : 1;
  const geldbussePenalty = -(s?.geldbusse_bis_eur ?? 0);
  // id-Tiebreaker: Hash-aehnliche Stabilisierung via Char-Codes (deterministisch,
  // ohne Lib). Wir mappen in einen kleinen Korridor, der die Hauptkriterien
  // nicht verfaelscht.
  let idHash = 0;
  for (let i = 0; i < row.pflicht.id.length; i++) {
    idHash = (idHash + row.pflicht.id.charCodeAt(i)) % 997;
  }
  return sanktionBucket * 1_000_000_000 + geldbussePenalty + idHash * 0.001;
}

function formatSanktion(s: PflichtDetail["sanktion"]): string | null {
  if (!s) return null;
  const teile: string[] = [];
  if (s.ordnungswidrigkeit) teile.push("Ordnungswidrigkeit");
  if (s.geldbusse_bis_eur != null) {
    teile.push(`Bussgeld bis ${s.geldbusse_bis_eur.toLocaleString("de-DE")} EUR`);
  }
  if (s.freiheitsstrafe_bis_jahre != null) {
    teile.push(`Freiheitsstrafe bis ${s.freiheitsstrafe_bis_jahre} Jahre`);
  }
  return teile.length > 0 ? teile.join(" - ") : null;
}

export function ExpressTierA({
  pflichten,
  loadDetail,
  bulkOverride,
  onFertig,
}: Props) {
  const tierAPflichten = useMemo(
    () => pflichten.filter((p) => p.tier === "A"),
    [pflichten],
  );

  // Stabile ID-Liste als Dependency für den Detail-Lade-Effect — sonst
  // feuert er nach jedem bulkOverride neu (pflichten ist neue Referenz, aber
  // ID-Set bleibt identisch). Vermeidet doppelte Detail-Fetches während Submit.
  const tierAIdsKey = useMemo(
    () => tierAPflichten.map((p) => p.id).sort().join("|"),
    [tierAPflichten],
  );

  const [rows, setRows] = useState<TierARow[]>([]);
  const [detailsLoading, setDetailsLoading] = useState(true);
  // Default UNAKTIV: kein Eintrag = unbestaetigt. Set haelt „bereits erfuellt"-IDs.
  const [erfuellt, setErfuellt] = useState<Set<string>>(new Set());
  const [submitting, setSubmitting] = useState(false);
  const [submitErrors, setSubmitErrors] = useState<
    { pflicht_id: string; titel: string; error: string }[]
  >([]);
  const [submitOk, setSubmitOk] = useState<number | null>(null);

  // Details parallel laden — Promise.allSettled, ein einzelner Fehler darf
  // den Rest nicht killen.
  useEffect(() => {
    let abandoned = false;
    setDetailsLoading(true);
    Promise.allSettled(
      tierAPflichten.map((p) => loadDetail(p.id)),
    ).then((settled) => {
      if (abandoned) return;
      const next: TierARow[] = tierAPflichten.map((p, i) => {
        const r = settled[i];
        if (r.status === "fulfilled") {
          return { pflicht: p, detail: r.value, detailError: null };
        }
        const err = r.reason instanceof Error ? r.reason.message : "Detail konnte nicht geladen werden.";
        return { pflicht: p, detail: null, detailError: err };
      });
      setRows(next);
      setDetailsLoading(false);
    });
    return () => {
      abandoned = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tierAIdsKey, loadDetail]);

  const sortedRows = useMemo(() => {
    return [...rows].sort((a, b) => sortRank(a) - sortRank(b));
  }, [rows]);

  function toggleErfuellt(pflicht_id: string) {
    setErfuellt((cur) => {
      const next = new Set(cur);
      if (next.has(pflicht_id)) next.delete(pflicht_id);
      else next.add(pflicht_id);
      return next;
    });
  }

  async function handleSubmit() {
    if (erfuellt.size === 0) {
      // Nichts ausgewaehlt → trotzdem fertig, einfach weiter.
      onFertig();
      return;
    }
    setSubmitting(true);
    setSubmitErrors([]);
    setSubmitOk(null);
    const items: BulkOverrideItem[] = Array.from(erfuellt).map((id) => ({
      pflicht_id: id,
      status: "erfuellt",
      grund: "Express-Bestaetigung Morgen-Pruefung",
    }));
    const results = await bulkOverride(items);
    const fehler = results.filter((r) => !r.ok) as Extract<BulkOverrideResult, { ok: false }>[];
    const ok = results.length - fehler.length;
    setSubmitOk(ok);
    if (fehler.length > 0) {
      setSubmitErrors(
        fehler.map((f) => ({
          pflicht_id: f.pflicht_id,
          titel:
            rows.find((r) => r.pflicht.id === f.pflicht_id)?.pflicht.titel ?? f.pflicht_id,
          error: f.error,
        })),
      );
    }
    setSubmitting(false);
    if (fehler.length === 0) {
      // Kurzes Toast/Splash damit der User sieht: 'X Pflichten bestaetigt'
      // bevor wir ins Cockpit navigieren (Review-Fix #256).
      setTimeout(() => onFertig(), 1200);
    }
  }

  if (detailsLoading) {
    return (
      <Card>
        <CardBody className="flex items-center gap-2 justify-center py-10 text-gray-600">
          <Spinner size={18} />
          Tier-A-Pflichten werden vorbereitet …
        </CardBody>
      </Card>
    );
  }

  if (sortedRows.length === 0) {
    return (
      <Card>
        <CardBody className="space-y-3">
          <Alert tone="success">
            Keine Tier-A-Pflichten ermittelt — dieser Pfad ist fuer die Morgen-Pruefung damit gruen.
          </Alert>
          <div className="flex justify-end">
            <Button type="button" onClick={onFertig}>
              Weiter zum Cockpit
            </Button>
          </div>
        </CardBody>
      </Card>
    );
  }

  return (
    <Card data-tour="express-tier-a">
      <CardBody className="space-y-4">
        <header className="border-b border-gray-100 pb-3 space-y-2">
          <h2 className="text-lg font-semibold text-petrol-800">
            Express: Tier-A-Pflichten bestaetigen
          </h2>
          <div className="rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900 space-y-1">
            <p>
              <strong>Diese Liste ist priorisiert nach Sanktionsrisiko</strong> — bitte alle Punkte vor MD-Pruefung bestaetigen.
              Aktivieren Sie nur Pflichten, die bereits nachweislich erfuellt sind.
            </p>
            <p className="text-xs text-amber-800">
              ⚠ Jede Bestaetigung wird in der Audit-History protokolliert (wer/wann/Grund) und ist beim MD-Audit nachvollziehbar.
              Eine Falschbestaetigung kann sanktionsrelevant sein.
            </p>
          </div>
        </header>

        {submitting === false && submitOk !== null && submitOk > 0 && submitErrors.length === 0 && (
          <Alert tone="success">
            <p>
              ✓ {submitOk} Pflicht{submitOk === 1 ? "" : "en"} bestaetigt — Cockpit wird gleich geoeffnet …
            </p>
          </Alert>
        )}

        {submitErrors.length > 0 && (
          <Alert tone="error">
            <div className="space-y-2">
              <p>
                {submitOk !== null && submitOk > 0
                  ? `${submitOk} Pflicht(en) erfolgreich bestaetigt — `
                  : ""}
                {submitErrors.length} fehlgeschlagen:
              </p>
              <ul className="list-disc pl-5 text-sm">
                {submitErrors.map((e) => (
                  <li key={e.pflicht_id}>
                    <span className="font-medium">{e.titel}:</span> {e.error}
                  </li>
                ))}
              </ul>
            </div>
          </Alert>
        )}

        <div className="space-y-2">
          {sortedRows.map((row) => {
            const sanktionText = formatSanktion(row.detail?.sanktion ?? null);
            const istErfuellt = erfuellt.has(row.pflicht.id);
            const istBereitsGruen = row.pflicht.status === "erfuellt";
            return (
              <div
                key={row.pflicht.id}
                className={`rounded-lg border p-3 flex items-start gap-3 ${
                  istErfuellt
                    ? "border-green-300 bg-green-50"
                    : "border-gray-200 bg-white"
                }`}
              >
                <label className="inline-flex items-center cursor-pointer pt-0.5">
                  <input
                    type="checkbox"
                    checked={istErfuellt}
                    onChange={() => toggleErfuellt(row.pflicht.id)}
                    disabled={submitting}
                    className="h-4 w-4 rounded border-gray-300 text-cta focus:ring-cta"
                  />
                </label>
                <div className="flex-1 min-w-0 space-y-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-sm font-medium text-gray-800">
                      {row.pflicht.titel}
                    </span>
                    <Badge tone="red">Tier A</Badge>
                    {istBereitsGruen && (
                      <Badge tone="green">bereits erfuellt im Cockpit</Badge>
                    )}
                  </div>
                  {sanktionText && (
                    <p className="text-xs text-red-700">
                      Sanktion: {sanktionText}
                    </p>
                  )}
                  {row.detailError && (
                    <p className="text-xs text-gray-500">
                      (Sanktions-Detail konnte nicht geladen werden — Pflicht bleibt priorisierbar.)
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        <footer className="flex items-center justify-between pt-3 border-t border-gray-100">
          <span className="text-xs text-gray-500">
            {erfuellt.size} von {sortedRows.length} markiert
          </span>
          <Button
            type="button"
            onClick={handleSubmit}
            loading={submitting}
            disabled={submitting}
          >
            {erfuellt.size === 0
              ? "Ohne Bestaetigung weiter"
              : `${erfuellt.size} bestaetigen und Cockpit oeffnen`}
          </Button>
        </footer>
      </CardBody>
    </Card>
  );
}
