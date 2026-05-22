"use client";

import { useState, useEffect } from "react";
import { createPortal } from "react-dom";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { Document, DocumentUpdateRequest } from "@/lib/types";
import { DOC_TYPE_OPTIONS, QB_OPTIONS } from "./constants";

interface EditDocModalProps {
  doc: Document;
  onClose: () => void;
  onSaved: (updated: Document) => void;
}

export function EditDocModal({ doc, onClose, onSaved }: EditDocModalProps) {
  const [title, setTitle] = useState(doc.title);
  const [docType, setDocType] = useState(doc.doc_type);
  const [qbKey, setQbKey] = useState(doc.qb_key ?? "");
  const [validFrom, setValidFrom] = useState(doc.valid_from ?? "");
  const [validUntil, setValidUntil] = useState(doc.valid_until ?? "");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Modal per Portal an document.body rendern — sonst landet das Overlay-<div>
  // innerhalb der Tabellenzeile (ungültiges HTML / Hydration-Fehler).
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);

    const payload: DocumentUpdateRequest = {};
    if (title !== doc.title) payload.title = title;
    if (docType !== doc.doc_type) payload.doc_type = docType;
    // Nur geänderte Felder senden — sonst würde z.B. ein unverändertes
    // Speichern die Gültigkeitsdaten ungewollt leeren.
    if ((qbKey || null) !== (doc.qb_key ?? null)) payload.qb_key = qbKey || null;
    if ((validFrom || null) !== (doc.valid_from ?? null)) payload.valid_from = validFrom || null;
    if ((validUntil || null) !== (doc.valid_until ?? null)) payload.valid_until = validUntil || null;

    try {
      const updated = await apiFetch<Document>(`/api/documents/${doc.id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      onSaved(updated);
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.detail : "Fehler beim Speichern.");
    } finally {
      setSaving(false);
    }
  }

  if (!mounted) return null;

  return createPortal(
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-md">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
          <h2 className="text-base font-semibold text-gray-800">Dokument bearbeiten</h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 transition-colors"
            aria-label="Schließen"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <form onSubmit={handleSubmit} className="px-6 py-5 space-y-4">
          {error && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-red-700 text-sm">
              {error}
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Titel <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Dokumenttyp <span className="text-red-500">*</span>
            </label>
            <select
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
              required
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent bg-white"
            >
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

          <div className="grid grid-cols-2 gap-3">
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

          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
            >
              Abbrechen
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-2 text-sm font-medium text-white bg-[#1A5276] rounded-lg hover:bg-[#2E86C1] disabled:opacity-60 transition-colors"
            >
              {saving ? "Speichern …" : "Speichern"}
            </button>
          </div>
        </form>
      </div>
    </div>,
    document.body
  );
}
