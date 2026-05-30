"use client";

import { useRef, useState } from "react";
import { apiUpload } from "@/lib/api";
import { friendlyError } from "@/lib/errors";
import { Button, Alert } from "@/components/ui";

interface BatchResultItem {
  filename: string;
  ok: boolean;
  doc_id?: number;
  slot_key?: string | null;
  suggested?: string | null;
  source?: string | null;
  error?: string | null;
}

interface BatchResponse {
  created: number;
  total: number;
  results: BatchResultItem[];
}

interface BatchUploadProps {
  /** Nach erfolgreichem Bündel-Upload: Coverage + Slots + Dokumentliste neu laden. */
  onUploaded: () => void;
  /**
   * Optional: Roh-Antwort des Batch-Endpunkts (Created/Total/Results) an die
   * übergeordnete Seite weiterreichen, damit sie eine Page-weite Zusammenfassung
   * mit Link zu noch ungeordneten Dokumenten zeigen kann.
   */
  onBatchResult?: (res: BatchResponse) => void;
  /**
   * Optional: vom Parent kontrollierte Files-Liste (State-Lift).
   * Damit überlebt die Auswahl Tab-Wechsel zwischen Dokumente-Tabs.
   * Wird beides gesetzt, ist die Komponente "controlled".
   */
  files?: File[];
  onFilesChange?: (files: File[]) => void;
}

export function BatchUpload({
  onUploaded,
  onBatchResult,
  files: filesProp,
  onFilesChange,
}: BatchUploadProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const isControlled = filesProp !== undefined && onFilesChange !== undefined;
  const [filesUncontrolled, setFilesUncontrolled] = useState<File[]>([]);
  const files = isControlled ? (filesProp as File[]) : filesUncontrolled;
  const setFiles = (next: File[] | ((prev: File[]) => File[])) => {
    const value = typeof next === "function" ? (next as (p: File[]) => File[])(files) : next;
    if (isControlled) {
      onFilesChange!(value);
    } else {
      setFilesUncontrolled(value);
    }
  };
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<BatchResponse | null>(null);

  function addFiles(list: FileList | null) {
    if (!list) return;
    setFiles((prev) => [...prev, ...Array.from(list)]);
    setResult(null);
    setError(null);
  }

  function removeFile(idx: number) {
    setFiles((prev) => prev.filter((_, i) => i !== idx));
  }

  function reset() {
    setFiles([]);
    setResult(null);
    setError(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  async function handleSubmit() {
    if (files.length === 0) {
      setError("Bitte mindestens eine Datei auswählen.");
      return;
    }
    setUploading(true);
    setError(null);
    setResult(null);

    const form = new FormData();
    for (const f of files) form.append("files", f);

    try {
      const res = await apiUpload<BatchResponse>("/api/documents/batch", form);
      setResult(res);
      setFiles([]);
      if (fileInputRef.current) fileInputRef.current.value = "";
      if (res.created > 0) onUploaded();
      onBatchResult?.(res);
    } catch (err) {
      setError(friendlyError(err, "Bündel-Upload fehlgeschlagen."));
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5 space-y-4">
      <div>
        <h2 className="text-base font-semibold text-petrol-800">Mehrere Dokumente auf einmal hochladen</h2>
        <p className="text-sm text-gray-500 mt-0.5">
          Wählen Sie mehrere Dateien aus oder ziehen Sie sie hierhin. Wir versuchen anhand des
          Dateinamens automatisch den passenden Slot vorzuschlagen.
        </p>
      </div>

      {error && <Alert tone="error">{error}</Alert>}

      {/* Drop zone */}
      <div
        className={`border-2 border-dashed rounded-lg p-6 text-center transition-colors cursor-pointer ${
          dragOver ? "border-cta bg-petrol-50" : "border-gray-300 hover:border-cta"
        }`}
        onClick={() => fileInputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          addFiles(e.dataTransfer.files);
        }}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          className="hidden"
          onChange={(e) => addFiles(e.target.files)}
          accept=".pdf,.docx,.doc,.xlsx,.xls,.txt,.png,.jpg,.jpeg,.zip"
        />
        <svg className="w-10 h-10 text-gray-300 mx-auto mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
        </svg>
        <p className="text-sm text-gray-500">Dateien hierhin ziehen oder klicken zum Auswählen</p>
        <p className="text-xs text-gray-400 mt-1">PDF, Word, Excel, Bilder, ZIP — mehrere möglich</p>
      </div>

      {/* Auswahl-Liste */}
      {files.length > 0 && (
        <ul className="space-y-1">
          {files.map((f, idx) => (
            <li key={`${f.name}-${idx}`} className="flex items-center gap-2 text-sm text-gray-700 bg-gray-50 rounded px-3 py-1.5">
              <span className="truncate flex-1">{f.name}</span>
              <span className="text-xs text-gray-400">{(f.size / 1024).toFixed(0)} KB</span>
              <button
                type="button"
                onClick={() => removeFile(idx)}
                className="text-gray-400 hover:text-red-600"
                aria-label="Datei entfernen"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </li>
          ))}
        </ul>
      )}

      {(files.length > 0 || result) && (
        <div className="flex flex-wrap justify-end gap-3">
          <Button type="button" variant="secondary" onClick={reset}>
            Zurücksetzen
          </Button>
          <Button
            type="button"
            onClick={handleSubmit}
            disabled={files.length === 0}
            loading={uploading}
          >
            {uploading ? "Wird hochgeladen …" : `${files.length} Datei${files.length !== 1 ? "en" : ""} hochladen`}
          </Button>
        </div>
      )}

      {/* Ergebnis */}
      {result && (
        <div className="border-t border-gray-100 pt-4">
          <p className="text-sm font-medium text-gray-700 mb-2">
            {result.created} von {result.total} Datei{result.total !== 1 ? "en" : ""} übernommen.
          </p>
          <ul className="space-y-1">
            {result.results.map((r, idx) => (
              <li
                key={`${r.filename}-${idx}`}
                className={`flex items-start gap-2 text-xs rounded px-3 py-1.5 ${
                  r.ok ? "bg-green-50 text-green-800" : "bg-red-50 text-red-700"
                }`}
              >
                <span className="mt-0.5 flex-shrink-0">
                  {r.ok ? (
                    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                    </svg>
                  ) : (
                    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  )}
                </span>
                <span className="truncate flex-1 font-medium">
                  {r.filename}
                  {r.source && r.source.startsWith("zip:") ? (
                    <span className="ml-1 text-[10px] uppercase tracking-wide text-petrol-700">
                      (aus {r.source.slice(4)})
                    </span>
                  ) : null}
                </span>
                <span className="flex-shrink-0 text-right">
                  {r.ok
                    ? r.slot_key
                      ? `Slot: ${r.slot_key}`
                      : r.suggested
                        ? `Vorschlag: ${r.suggested}`
                        : "ohne Slot zugeordnet"
                    : r.error ?? "Fehler"}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
