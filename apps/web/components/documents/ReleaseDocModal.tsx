"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { friendlyError } from "@/lib/errors";
import { releaseDocument } from "@/lib/doc-workflow";
import type { Document, DocumentReleaseRequest } from "@/lib/types";

interface ReleaseDocModalProps {
  doc: Document;
  onClose: () => void;
  onReleased: (updated: Document) => void;
}

/**
 * Modal zum Freigeben eines Dokuments (in_pruefung → freigegeben).
 * Alle Felder optional — das Backend setzt valid_from||=heute und
 * review_date||=valid_from+3J. „Jetzt freigeben" sendet leere Optionalfelder.
 */
export function ReleaseDocModal({ doc, onClose, onReleased }: ReleaseDocModalProps) {
  const [validFrom, setValidFrom] = useState(doc.valid_from ?? "");
  const [validUntil, setValidUntil] = useState(doc.valid_until ?? "");
  const [reviewDate, setReviewDate] = useState(doc.review_date ?? "");
  const [changeNote, setChangeNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);

    const body: DocumentReleaseRequest = {};
    if (validFrom) body.valid_from = validFrom;
    if (validUntil) body.valid_until = validUntil;
    if (reviewDate) body.review_date = reviewDate;
    if (changeNote.trim()) body.change_note = changeNote.trim();

    try {
      const updated = await releaseDocument(doc.id, body);
      onReleased(updated);
    } catch (err) {
      setError(friendlyError(err, "Freigabe fehlgeschlagen."));
      setSaving(false);
    }
  }

  if (!mounted) return null;

  return createPortal(
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-md">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
          <h2 className="text-base font-semibold text-gray-800">Dokument freigeben</h2>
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
          <p className="text-sm text-gray-500">
            „{doc.title}" wird freigegeben und zählt anschließend zur Mappen-Abdeckung. Felder sind optional:
            Ohne Angabe gilt heute als Gültigkeitsbeginn und in 3 Jahren als Wiedervorlage.
          </p>

          {error && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-red-700 text-sm">
              {error}
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Gültig ab</label>
              <input
                type="date"
                value={validFrom}
                onChange={(e) => setValidFrom(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Gültig bis</label>
              <input
                type="date"
                value={validUntil}
                onChange={(e) => setValidUntil(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Wiedervorlage (review_date)</label>
            <input
              type="date"
              value={reviewDate}
              onChange={(e) => setReviewDate(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Änderungsnotiz (optional)</label>
            <textarea
              value={changeNote}
              onChange={(e) => setChangeNote(e.target.value)}
              rows={2}
              placeholder="Was hat sich in dieser Version geändert?"
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
            />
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
              className="px-4 py-2 text-sm font-medium text-white bg-[#2E8B57] rounded-lg hover:bg-[#256f46] disabled:opacity-60 transition-colors"
            >
              {saving ? "Wird freigegeben …" : "Freigeben"}
            </button>
          </div>
        </form>
      </div>
    </div>,
    document.body
  );
}
