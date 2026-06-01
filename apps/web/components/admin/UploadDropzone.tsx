"use client";

/**
 * UploadDropzone — Prominente, grosse Drop-Zone fuer den Research-Upload.
 *
 * Native HTML5 Drag-and-Drop (kein react-dropzone-Dependency). Pflegt einen
 * eigenen ``dragActive``-State, damit der Petrol-Border + helle Fuellung beim
 * Hovern sichtbar wird. Klick auf die Zone oeffnet ueber das versteckte
 * <input type="file"> den nativen Dateidialog.
 *
 * Validierungs-Regeln (clientseitig, optimistisch — Server validiert noch mal):
 *   - max ``maxBytes`` (default 50 MB)
 *   - akzeptierte Extensions (default .pdf, .docx) via ``accept``-Attribut
 *   - bei Multi-Drop nur die erste Datei
 *
 * Diese Komponente macht KEINEN Upload — sie liefert die ausgewaehlte Datei
 * via ``onFile`` an den Eltern-Container, der den eigentlichen Upload + Notiz
 * + Status-Handling steuert.
 */

import { useRef, useState } from "react";
import { cn } from "@/lib/cn";

interface Props {
  /** Wird mit der gewaehlten Datei aufgerufen (max-Bytes bereits geprueft). */
  onFile: (file: File) => void;
  /** ``accept``-Attribut. Default PDF/DOCX. */
  accept?: string;
  /** Max-Groesse in Bytes. Default 50 MB. */
  maxBytes?: number;
  /** Optionale Subline statt der Default-Hinweis-Zeile. */
  hint?: string;
  /** Disabled-State (z. B. waehrend laufendem Upload). */
  disabled?: boolean;
}

const DEFAULT_ACCEPT =
  ".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document";
const DEFAULT_MAX_BYTES = 50 * 1024 * 1024;

export function UploadDropzone({
  onFile,
  accept = DEFAULT_ACCEPT,
  maxBytes = DEFAULT_MAX_BYTES,
  hint,
  disabled,
}: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragActive, setDragActive] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  function processFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    const f = files[0];
    if (f.size > maxBytes) {
      const mb = (maxBytes / 1024 / 1024).toFixed(0);
      const own = (f.size / 1024 / 1024).toFixed(1);
      setLocalError(`Datei zu gross — max. ${mb} MB (Ihre Datei: ${own} MB).`);
      return;
    }
    setLocalError(null);
    onFile(f);
  }

  function handleDrop(e: React.DragEvent<HTMLDivElement>) {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (disabled) return;
    processFiles(e.dataTransfer.files);
  }

  function handleDragOver(e: React.DragEvent<HTMLDivElement>) {
    e.preventDefault();
    e.stopPropagation();
    if (disabled) return;
    if (!dragActive) setDragActive(true);
  }

  function handleDragLeave(e: React.DragEvent<HTMLDivElement>) {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
  }

  function openFileDialog() {
    if (disabled) return;
    inputRef.current?.click();
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLDivElement>) {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      openFileDialog();
    }
  }

  const subText =
    hint ?? `PDF / DOCX, max ${(maxBytes / 1024 / 1024).toFixed(0)} MB — oder klicken`;

  return (
    <div className="space-y-2">
      <div
        role="button"
        tabIndex={disabled ? -1 : 0}
        aria-disabled={disabled}
        aria-label="Datei per Drag-and-Drop ablegen oder zum Auswaehlen klicken"
        onClick={openFileDialog}
        onKeyDown={handleKeyDown}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragEnter={handleDragOver}
        onDragLeave={handleDragLeave}
        className={cn(
          "rounded-xl border-2 border-dashed px-5 py-8 text-center transition-colors",
          "focus:outline-none focus-visible:ring-2 focus-visible:ring-cta",
          disabled
            ? "cursor-not-allowed border-gray-200 bg-gray-50 opacity-60"
            : dragActive
              ? "cursor-pointer border-petrol-800 bg-petrol-50"
              : "cursor-pointer border-petrol-600 bg-[#F8FBFC] hover:border-petrol-800 hover:bg-petrol-50",
        )}
      >
        <input
          ref={inputRef}
          type="file"
          accept={accept}
          disabled={disabled}
          onChange={(e) => processFiles(e.target.files)}
          className="hidden"
          aria-hidden="true"
          tabIndex={-1}
        />
        <div className="mx-auto mb-1.5 flex h-10 w-10 items-center justify-center rounded-full bg-petrol-50 text-petrol-600">
          <svg
            aria-hidden="true"
            viewBox="0 0 24 24"
            className="h-6 w-6"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
            <polyline points="17 8 12 3 7 8" />
            <line x1="12" y1="3" x2="12" y2="15" />
          </svg>
        </div>
        <div className="text-base font-semibold text-petrol-800">
          {dragActive ? "Datei hier ablegen" : "Datei hierher ziehen"}
        </div>
        <div className="mt-1 text-xs text-gray-600">{subText}</div>
      </div>
      {localError && (
        <p
          className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
          role="alert"
        >
          {localError}
        </p>
      )}
    </div>
  );
}
