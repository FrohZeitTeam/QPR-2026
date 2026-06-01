"use client";

/**
 * BatchProgress — Polling-Anzeige des Import-Batch-Status (Issue #252).
 *
 * Pollt alle 2s ``GET /api/import/batches/{id}`` bis der Status ``fertig``
 * oder ``fehler`` ist. Zeigt: Status, Fortschritt (klassifiziert / gesamt)
 * und Anzahl bereits bestaetigter Dokumente.
 *
 * Polling wird ausgesetzt, sobald das Tab in den Hintergrund wechselt
 * (``document.visibilityState``) — verhindert unnoetige Requests auf
 * mobilen Geraeten.
 */

import { useEffect, useState } from "react";

import { Alert, Badge, Spinner } from "@/components/ui";
import { ApiRequestError, apiFetch } from "@/lib/api";

interface BatchData {
  id: number;
  status: "laufend" | "fertig" | "fehler";
  file_count: number;
  classified_count: number;
  confirmed_count: number;
}

interface Props {
  batchId: number;
}

const POLL_INTERVAL_MS = 2000;

function statusBadge(status: BatchData["status"]) {
  if (status === "fertig") return <Badge tone="green">Fertig</Badge>;
  if (status === "fehler") return <Badge tone="red">Fehler</Badge>;
  return <Badge tone="petrol">Laeuft</Badge>;
}

export function BatchProgress({ batchId }: Props) {
  const [batch, setBatch] = useState<BatchData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | null = null;

    const tick = async () => {
      if (cancelled) return;
      if (typeof document !== "undefined" && document.visibilityState === "hidden") {
        // Tab im Hintergrund — naechsten Tick verschieben.
        timer = setTimeout(tick, POLL_INTERVAL_MS);
        return;
      }
      try {
        const data = await apiFetch<BatchData>(`/api/import/batches/${batchId}`);
        if (cancelled) return;
        setBatch(data);
        setError(null);
        if (data.status === "laufend") {
          timer = setTimeout(tick, POLL_INTERVAL_MS);
        }
      } catch (err) {
        if (cancelled) return;
        if (err instanceof ApiRequestError) {
          setError(`Batch-Status nicht verfuegbar (${err.status}).`);
        } else {
          setError("Batch-Status nicht verfuegbar.");
        }
        // Bei Netzfehler nicht endlos hammern — alle 5s neu probieren.
        timer = setTimeout(tick, 5000);
      }
    };

    void tick();

    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [batchId]);

  if (error) {
    return <Alert tone="error">{error}</Alert>;
  }

  if (!batch) {
    return (
      <div className="flex items-center gap-3 text-sm text-gray-600">
        <Spinner size={20} className="text-cta" />
        Batch wird geladen …
      </div>
    );
  }

  const pct =
    batch.file_count > 0
      ? Math.min(100, Math.round((batch.classified_count / batch.file_count) * 100))
      : 0;

  return (
    <div className="space-y-3" data-testid="batch-progress">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm text-gray-700">
          <span>Status:</span>
          {statusBadge(batch.status)}
        </div>
        <div className="text-sm text-gray-600">
          {batch.classified_count} / {batch.file_count} klassifiziert
        </div>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-gray-200">
        <div
          className="h-full bg-cta transition-all"
          style={{ width: `${pct}%` }}
          aria-label={`Fortschritt ${pct}%`}
        />
      </div>
      <p className="text-xs text-gray-500">
        Bereits bestaetigt: {batch.confirmed_count}
      </p>
    </div>
  );
}
