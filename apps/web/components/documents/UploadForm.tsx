"use client";

import { useRef, useState } from "react";
import { apiUpload } from "@/lib/api";
import type { Document } from "@/lib/types";
import { DOC_TYPE_OPTIONS, QB_OPTIONS } from "./constants";
import { friendlyError } from "@/lib/errors";

interface UploadPrefill {
  title?: string;
  docType?: string;
  qbKey?: string;
}

interface UploadFormProps {
  onUploaded: (doc: Document) => void;
  /** Bindet den Upload an einen Slot (Mappen-Soll). qb_key/doc_type werden serverseitig abgeleitet. */
  slotKey?: string;
  /** Vorbelegung der Formularfelder (z. B. aus einem Slot). */
  prefill?: UploadPrefill;
  /** Optionaler Abbrechen-Handler (z. B. zum Schließen eines Inline-Panels). */
  onCancel?: () => void;
  /** Kompakte Darstellung ohne eigene Card/Überschrift (für Inline-Slot-Nutzung). */
  compact?: boolean;
}

export function UploadForm({ onUploaded, slotKey, prefill, onCancel, compact = false }: UploadFormProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState(prefill?.title ?? "");
  const [docType, setDocType] = useState(prefill?.docType ?? "");
  const [qbKey, setQbKey] = useState(prefill?.qbKey ?? "");
  const [validFrom, setValidFrom] = useState("");
  const [validUntil, setValidUntil] = useState("");
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0] ?? null;
    setFile(f);
    if (f && !title) {
      // Pre-fill title with filename (without extension)
      setTitle(f.name.replace(/\.[^.]+$/, ""));
    }
  }

  function reset() {
    setFile(null);
    setTitle(prefill?.title ?? "");
    setDocType(prefill?.docType ?? "");
    setQbKey(prefill?.qbKey ?? "");
    setValidFrom("");
    setValidUntil("");
    setError(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    // Bei Slot-Bindung leitet das Backend doc_type/qb_key aus dem Slot ab,
    // daher ist dann nur Datei + Titel zwingend erforderlich.
    if (!file || !title.trim() || (!slotKey && !docType)) {
      setError("Bitte Datei, Titel und Dokumenttyp angeben.");
      return;
    }

    setUploading(true);
    setError(null);

    const form = new FormData();
    form.append("file", file);
    form.append("title", title.trim());
    if (slotKey) form.append("slot_key", slotKey);
    if (docType) form.append("doc_type", docType);
    if (qbKey) form.append("qb_key", qbKey);
    if (validFrom) form.append("valid_from", validFrom);
    if (validUntil) form.append("valid_until", validUntil);

    try {
      const doc = await apiUpload<Document>("/api/documents", form);
      onUploaded(doc);
      reset();
    } catch (err) {
      setError(friendlyError(err, "Upload fehlgeschlagen."));
    } finally {
      setUploading(false);
    }
  }

  const wrapperClass = compact
    ? "bg-gray-50 rounded-lg border border-gray-200 p-4"
    : "bg-white rounded-xl border border-gray-200 p-6";

  return (
    <div className={wrapperClass}>
      {!compact && (
        <h2 className="text-base font-semibold text-gray-800 mb-4">Dokument hochladen</h2>
      )}

      {/* DSGVO-Hinweis */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg px-4 py-3 mb-5 flex items-start gap-3">
        <svg
          className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={1.5}
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <p className="text-sm text-blue-800">
          <strong>Hinweis:</strong> Bitte nur prüfungsrelevante Dokumente hochladen.
          Vermeiden Sie Patientennamen im Dateinamen. Die Verarbeitung erfolgt im Rahmen
          Ihrer Auftragsverarbeitungs-Vereinbarung.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-red-700 text-sm">
            {error}
          </div>
        )}

        {/* File drop zone */}
        <div
          className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-[#2E86C1] transition-colors cursor-pointer"
          onClick={() => fileInputRef.current?.click()}
        >
          <input
            ref={fileInputRef}
            type="file"
            className="hidden"
            onChange={handleFileChange}
            accept=".pdf,.doc,.docx,.xls,.xlsx,.png,.jpg,.jpeg"
          />
          {file ? (
            <div className="flex items-center justify-center gap-2 text-sm text-gray-700">
              <svg className="w-5 h-5 text-[#1A5276]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <span className="font-medium">{file.name}</span>
              <span className="text-gray-400">({(file.size / 1024).toFixed(0)} KB)</span>
            </div>
          ) : (
            <div>
              <svg className="w-10 h-10 text-gray-300 mx-auto mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
              </svg>
              <p className="text-sm text-gray-500">
                Klicken oder Datei hierhin ziehen
              </p>
              <p className="text-xs text-gray-400 mt-1">PDF, Word, Excel, Bilder</p>
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Titel <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="z. B. QM-Handbuch 2025"
              required
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Dokumenttyp {!slotKey && <span className="text-red-500">*</span>}
              {slotKey && <span className="text-xs font-normal text-gray-400"> (aus Slot abgeleitet)</span>}
            </label>
            <select
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
              required={!slotKey}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent bg-white"
            >
              <option value="">– bitte wählen –</option>
              {DOC_TYPE_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Qualitätsbereich (optional)
            </label>
            <select
              value={qbKey}
              onChange={(e) => setQbKey(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent bg-white"
            >
              <option value="">– kein QB –</option>
              {QB_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Gültig ab
            </label>
            <input
              type="date"
              value={validFrom}
              onChange={(e) => setValidFrom(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Gültig bis
            </label>
            <input
              type="date"
              value={validUntil}
              onChange={(e) => setValidUntil(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
            />
          </div>
        </div>

        <div className="flex justify-end gap-3">
          {onCancel && (
            <button
              type="button"
              onClick={onCancel}
              className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
            >
              Abbrechen
            </button>
          )}
          {file && (
            <button
              type="button"
              onClick={reset}
              className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
            >
              Zurücksetzen
            </button>
          )}
          <button
            type="submit"
            disabled={uploading || !file}
            className="px-5 py-2 text-sm font-medium text-white bg-[#1A5276] rounded-lg hover:bg-[#2E86C1] disabled:opacity-60 transition-colors flex items-center gap-2"
          >
            {uploading && (
              <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
            )}
            {uploading ? "Hochladen …" : "Hochladen"}
          </button>
        </div>
      </form>
    </div>
  );
}
