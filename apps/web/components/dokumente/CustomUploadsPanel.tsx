"use client";

/**
 * CustomUploadsPanel — Drop-Zone (existing BatchUpload) + Grid mit eigenen Uploads.
 *
 * "Eigene Uploads" = Documents mit is_generated !== true. Generierte Vorlagen
 * landen im "Generierte Dokumente"-Tab. Wir verwenden bewusst dieselbe
 * /api/documents-Endpoint wie die alte Tabelle, damit Backend-Logik und
 * Tests unverändert bleiben — wir filtern nur clientseitig anders.
 *
 * Bricht NICHT bestehende Tests: BatchUpload bleibt unverändert; wir reichen
 * nur State weiter an Parent über onUploaded.
 */

import { useMemo, useState } from "react";
import { BatchUpload } from "@/components/documents/BatchUpload";
import { Alert, Card, EmptyState } from "@/components/ui";
import type { Document } from "@/lib/types";

interface CustomUploadsPanelProps {
  docs: Document[];
  loading: boolean;
  filter: string;
  onUploaded: () => void;
}

function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 / 1024).toFixed(1)} MB`;
}

export function CustomUploadsPanel({
  docs,
  loading,
  filter,
  onUploaded,
}: CustomUploadsPanelProps) {
  const [batchFiles, setBatchFiles] = useState<File[]>([]);
  const [batchSummary, setBatchSummary] = useState<{
    created: number;
    total: number;
    unassigned: number;
  } | null>(null);

  const uploads = useMemo(() => docs.filter((d) => d.is_generated !== true), [docs]);
  const needle = filter.trim().toLowerCase();
  const visible = needle
    ? uploads.filter(
        (d) =>
          d.title.toLowerCase().includes(needle) ||
          d.original_filename.toLowerCase().includes(needle) ||
          (d.qb_key ?? "").toLowerCase().includes(needle),
      )
    : uploads;

  function handleBatchResult(res: {
    created: number;
    total: number;
    results: Array<{ ok: boolean; slot_key?: string | null }>;
  }) {
    const created = res.created;
    const unassigned = res.results.filter((r) => r.ok && !r.slot_key).length;
    setBatchSummary({ created, total: res.total, unassigned });
  }

  return (
    <div className="space-y-6">
      <Card className="p-5">
        <h3 className="text-base font-semibold text-petrol-800 mb-1">
          Eigene Dokumente hochladen
        </h3>
        <p className="text-sm text-gray-600 mb-4">
          Mehrere QM-Dokumente gleichzeitig hochladen — ZIP-Dateien werden
          automatisch entpackt. Das QM-Cockpit ordnet sie automatisch dem passenden
          QB zu (Sie können nachbessern).
        </p>

        {batchSummary && (
          <div className="mb-4">
            <Alert tone={batchSummary.unassigned > 0 ? "warning" : "success"}>
              {batchSummary.created} von {batchSummary.total} Dokument
              {batchSummary.total !== 1 ? "en" : ""} zugeordnet
              {batchSummary.unassigned > 0
                ? `, ${batchSummary.unassigned} manuelles Review nötig`
                : ""}
              .
            </Alert>
          </div>
        )}

        <BatchUpload
          onUploaded={onUploaded}
          onBatchResult={handleBatchResult}
          files={batchFiles}
          onFilesChange={setBatchFiles}
        />
      </Card>

      {loading ? (
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-8 text-center text-gray-400 text-sm">
          Lädt …
        </div>
      ) : uploads.length === 0 ? (
        <EmptyState
          title="Noch keine eigenen Uploads"
          description="Laden Sie oben Ihre ersten QM-Dokumente hoch — die Auto-Klassifikation übernimmt die QB-Zuordnung."
        />
      ) : visible.length === 0 ? (
        <EmptyState
          title="Keine Uploads passen zum Filter"
          description="Passen Sie den Filter an oder löschen Sie ihn."
        />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {visible.map((d) => (
            <Card key={d.id} className="p-4">
              <div className="flex items-start gap-3">
                <div className="w-9 h-9 rounded-lg bg-petrol-700/10 flex items-center justify-center flex-shrink-0">
                  <svg
                    className="w-4 h-4 text-petrol-700"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                    strokeWidth={1.8}
                    aria-hidden="true"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                    />
                  </svg>
                </div>
                <div className="min-w-0 flex-1">
                  <p
                    className="text-sm font-medium text-gray-900 truncate"
                    title={d.title}
                  >
                    {d.title}
                  </p>
                  <p
                    className="text-xs text-gray-500 mt-0.5 truncate"
                    title={d.original_filename}
                  >
                    {d.original_filename}
                  </p>
                  <p className="text-xs text-gray-400 mt-1">
                    {d.qb_key ?? "—"} · {formatBytes(d.size_bytes)}
                  </p>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
