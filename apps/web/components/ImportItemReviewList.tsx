"use client";

/**
 * ItemReviewList — KI-Vorschlaege pruefen + bestaetigen/ablehnen (Issue #252).
 *
 * Pro Item:
 *   - Dateiname
 *   - KI-Vorschlag (Pflicht-ID + Confidence + Reasoning) ODER Hinweis
 *     "keine Zuordnung — manuell waehlen"
 *   - Override-Dropdown (alle Atlas-Pflichten)
 *   - Bestaetigen-Button + Ablehnen-Button
 *
 * Plus „Alle bestaetigen"-Bulk-Button am Kopf: fuehrt sequentiell die
 * Bestaetigung aller noch offenen Items mit gueltigem Vorschlag aus
 * (Items ohne Vorschlag werden uebersprungen — der QMB muss sie einzeln
 * zuordnen).
 *
 * Polling: nach jeder Mutation ein Re-Fetch der Item-Liste.
 */

import { useCallback, useEffect, useMemo, useState } from "react";

import { Alert, Badge, Button, EmptyState, Spinner } from "@/components/ui";
import { ApiRequestError, apiFetch } from "@/lib/api";
import { logger } from "@/lib/logger";

interface Item {
  id: number;
  dateiname: string;
  vorgeschlagene_pflicht_id: string | null;
  confidence: number | null;
  reasoning: string | null;
  status: "vorschlag" | "bestaetigt" | "abgelehnt";
  dokument_id: number | null;
}

interface Batch {
  id: number;
  status: string;
  items: Item[];
}

interface AtlasPflicht {
  id: string;
  titel: string;
  kategorie?: string;
}

interface Props {
  batchId: number;
}

function friendly(err: unknown, fallback: string): string {
  if (err instanceof ApiRequestError) {
    if (err.status === 403) return "Keine Berechtigung — nur Inhaber und QMB.";
    if (err.status === 404) return "Item nicht mehr vorhanden.";
    if (err.status === 409) return "Item bereits in einem anderen Status.";
    if (err.status === 422) return "Keine Pflicht zugeordnet — bitte aus der Liste waehlen.";
    return err.message || fallback;
  }
  return fallback;
}

function statusBadge(status: Item["status"]) {
  if (status === "bestaetigt") return <Badge tone="green">Bestaetigt</Badge>;
  if (status === "abgelehnt") return <Badge tone="gray">Abgelehnt</Badge>;
  return <Badge tone="petrol">Vorschlag</Badge>;
}

export function ItemReviewList({ batchId }: Props) {
  const [items, setItems] = useState<Item[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [overrides, setOverrides] = useState<Record<number, string>>({});
  const [busyId, setBusyId] = useState<number | null>(null);
  const [bulkBusy, setBulkBusy] = useState(false);
  const [atlas, setAtlas] = useState<AtlasPflicht[]>([]);

  const reload = useCallback(async () => {
    try {
      const data = await apiFetch<Batch>(`/api/import/batches/${batchId}`);
      setItems(data.items);
      setError(null);
    } catch (err) {
      setError(friendly(err, "Liste konnte nicht geladen werden."));
    }
  }, [batchId]);

  useEffect(() => {
    void reload();
  }, [reload]);

  // Atlas-Liste fuer den Override-Dropdown — best-effort; ohne Atlas zeigen
  // wir ein leeres Dropdown plus Freitext-Input als Fallback.
  useEffect(() => {
    apiFetch<{ pflichten: AtlasPflicht[] }>("/api/atlas/pflichten")
      .then((data) => setAtlas(data.pflichten || []))
      .catch(() => setAtlas([]));
  }, []);

  const offen = useMemo(
    () => (items || []).filter((i) => i.status === "vorschlag"),
    [items]
  );

  const confirmOne = useCallback(
    async (item: Item) => {
      const chosen = overrides[item.id] ?? item.vorgeschlagene_pflicht_id ?? "";
      if (!chosen) {
        setError("Bitte zuerst eine Pflicht waehlen.");
        return;
      }
      setBusyId(item.id);
      try {
        await apiFetch(`/api/import/items/${item.id}/bestaetigen`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ pflicht_id: chosen }),
        });
        await reload();
      } catch (err) {
        setError(friendly(err, "Bestaetigen fehlgeschlagen."));
      } finally {
        setBusyId(null);
      }
    },
    [overrides, reload]
  );

  const rejectOne = useCallback(
    async (item: Item) => {
      setBusyId(item.id);
      try {
        await apiFetch(`/api/import/items/${item.id}`, { method: "DELETE" });
        await reload();
      } catch (err) {
        setError(friendly(err, "Ablehnen fehlgeschlagen."));
      } finally {
        setBusyId(null);
      }
    },
    [reload]
  );

  const confirmAll = useCallback(async () => {
    setBulkBusy(true);
    setError(null);
    try {
      for (const item of offen) {
        const chosen = overrides[item.id] ?? item.vorgeschlagene_pflicht_id;
        if (!chosen) continue; // Items ohne Vorschlag MUESSEN manuell sein
        try {
          await apiFetch(`/api/import/items/${item.id}/bestaetigen`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ pflicht_id: chosen }),
          });
        } catch (err) {
          // Einzelne Fails ueberspringen — Bulk soll nicht abbrechen.
          // Wir loggen den Fehler in die Konsole, damit der QMB ggf. nachfasst.
          // eslint-disable-next-line no-console
          logger.warn(`Bulk-Bestaetigen Item ${item.id}:`, err);
        }
      }
      await reload();
    } finally {
      setBulkBusy(false);
    }
  }, [offen, overrides, reload]);

  if (items === null) {
    return (
      <div className="flex items-center gap-2 text-sm text-gray-600">
        <Spinner size={20} className="text-cta" /> Items werden geladen …
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <EmptyState title="Noch keine Items" description="Sobald der Upload abgeschlossen ist, erscheinen hier die KI-Vorschlaege." />
    );
  }

  return (
    <div className="space-y-4" data-testid="item-review-list">
      {error ? <Alert tone="error">{error}</Alert> : null}

      <div className="flex items-center justify-between">
        <p className="text-sm text-gray-600">
          {offen.length} offen / {items.length} insgesamt
        </p>
        <Button
          type="button"
          variant="primary"
          disabled={bulkBusy || offen.length === 0}
          onClick={() => void confirmAll()}
        >
          {bulkBusy ? "Bestaetige …" : "Alle bestaetigen"}
        </Button>
      </div>

      <ul className="space-y-3">
        {items.map((item) => {
          const override = overrides[item.id] ?? "";
          const effectiveChoice = override || item.vorgeschlagene_pflicht_id || "";
          const isOpen = item.status === "vorschlag";
          return (
            <li
              key={item.id}
              className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm"
              data-testid="import-item"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <span className="truncate font-medium text-gray-900" title={item.dateiname}>
                      {item.dateiname}
                    </span>
                    {statusBadge(item.status)}
                  </div>
                  <div className="mt-2 text-sm text-gray-700">
                    {item.vorgeschlagene_pflicht_id ? (
                      <>
                        <span className="font-medium">KI-Vorschlag:</span>{" "}
                        <code className="rounded bg-gray-100 px-1 py-0.5 text-xs">
                          {item.vorgeschlagene_pflicht_id}
                        </code>
                        {item.confidence !== null ? (
                          <span className="ml-2 text-gray-500">
                            Sicherheit: {Math.round((item.confidence ?? 0) * 100)} %
                          </span>
                        ) : null}
                      </>
                    ) : (
                      <span className="italic text-amber-700">
                        Keine automatische Zuordnung — bitte manuell waehlen.
                      </span>
                    )}
                  </div>
                  {item.reasoning ? (
                    <p className="mt-1 text-xs text-gray-500">{item.reasoning}</p>
                  ) : null}
                </div>
              </div>

              {isOpen ? (
                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <label className="text-sm text-gray-700">
                    Pflicht:&nbsp;
                    <select
                      className="rounded border border-gray-300 px-2 py-1 text-sm"
                      value={effectiveChoice}
                      onChange={(e) =>
                        setOverrides((prev) => ({ ...prev, [item.id]: e.target.value }))
                      }
                      data-testid={`pflicht-select-${item.id}`}
                    >
                      <option value="">— bitte waehlen —</option>
                      {atlas.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.id} — {p.titel}
                        </option>
                      ))}
                    </select>
                  </label>
                  <Button
                    type="button"
                    variant="primary"
                    disabled={busyId === item.id || !effectiveChoice}
                    onClick={() => void confirmOne(item)}
                  >
                    Bestaetigen
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    disabled={busyId === item.id}
                    onClick={() => void rejectOne(item)}
                  >
                    Ablehnen
                  </Button>
                </div>
              ) : null}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
