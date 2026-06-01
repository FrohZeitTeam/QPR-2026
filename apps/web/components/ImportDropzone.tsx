"use client";

/**
 * Dropzone fuer Dokument-Import (Issue #252).
 *
 * Akzeptiert ZIP/PDF/DOCX (max 100 MB). Wir nutzen NICHT react-dropzone — die
 * Browser-API (drag/drop + input[type=file]) ist fuer einen einzelnen
 * Upload-Use-Case ausreichend und vermeidet eine zusaetzliche Dependency.
 *
 * Fehler werden ueber ``onError`` an die Page weitergereicht (mit
 * deutschsprachigem Mapping fuer 415/413/429/503).
 */

import { useCallback, useRef, useState } from "react";

import { ApiRequestError, apiUpload } from "@/lib/api";
import { Button, Spinner } from "@/components/ui";

interface Props {
  onSuccess: (batchId: number) => void;
  onError: (message: string) => void;
}

const ACCEPT = ".zip,.pdf,.docx,application/zip,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document";
const MAX_BYTES = 100 * 1024 * 1024;

function friendly(err: unknown): string {
  if (err instanceof ApiRequestError) {
    if (err.status === 403) return "Keine Berechtigung — nur Inhaber und QMB duerfen Dokumente importieren.";
    if (err.status === 413) return "Datei zu gross — maximal 100 MB erlaubt.";
    if (err.status === 415) return "Dateityp nicht unterstuetzt — bitte ZIP, PDF oder DOCX.";
    if (err.status === 429) return "Zu viele Imports in der letzten Stunde — bitte spaeter erneut versuchen.";
    if (err.status === 503) return "KI-Klassifikator ist serverseitig nicht konfiguriert.";
    return err.message || "Upload fehlgeschlagen.";
  }
  return "Upload fehlgeschlagen.";
}

export function ImportDropzone({ onSuccess, onError }: Props) {
  const [busy, setBusy] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const handleFile = useCallback(
    async (file: File) => {
      if (file.size > MAX_BYTES) {
        onError("Datei zu gross — maximal 100 MB erlaubt.");
        return;
      }
      const form = new FormData();
      form.append("file", file);
      setBusy(true);
      try {
        const res = await apiUpload<{ batch_id: number; file_count: number }>(
          "/api/import/upload",
          form
        );
        onSuccess(res.batch_id);
      } catch (err) {
        onError(friendly(err));
      } finally {
        setBusy(false);
      }
    },
    [onError, onSuccess]
  );

  const onDrop = useCallback(
    (e: React.DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setDragOver(false);
      const file = e.dataTransfer.files?.[0];
      if (file) void handleFile(file);
    },
    [handleFile]
  );

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setDragOver(true);
      }}
      onDragLeave={() => setDragOver(false)}
      onDrop={onDrop}
      className={`flex flex-col items-center justify-center gap-3 rounded-lg border-2 border-dashed p-8 text-center transition-colors ${
        dragOver ? "border-cta bg-cta/5" : "border-gray-300 bg-gray-50"
      }`}
      data-testid="import-dropzone"
    >
      {busy ? (
        <>
          <Spinner size={32} className="text-cta" />
          <p className="text-sm text-gray-600">
            Upload laeuft — die KI klassifiziert jedes Dokument …
          </p>
        </>
      ) : (
        <>
          <p className="text-sm text-gray-700">
            Datei hierher ziehen oder Button klicken (ZIP, PDF, DOCX — max 100 MB).
          </p>
          <Button
            type="button"
            variant="primary"
            onClick={() => inputRef.current?.click()}
          >
            Datei auswaehlen
          </Button>
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPT}
            className="sr-only"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) void handleFile(file);
              // Reset, damit dieselbe Datei nochmal hochgeladen werden kann
              e.target.value = "";
            }}
          />
        </>
      )}
    </div>
  );
}
