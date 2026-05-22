"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { friendlyError } from "@/lib/errors";
import { rejectDocument } from "@/lib/doc-workflow";
import type { Document } from "@/lib/types";

interface RejectDocModalProps {
  docId: number;
  docTitle: string;
  onClose: () => void;
  onRejected: (updated: Document) => void;
}

/**
 * Modal zum Zurückweisen eines Dokuments (in_pruefung → entwurf).
 * Begründung ist Pflicht (Backend erzwingt 422 ohne reason).
 */
export function RejectDocModal({ docId, docTitle, onClose, onRejected }: RejectDocModalProps) {
  const [reason, setReason] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!reason.trim()) {
      setError("Bitte geben Sie eine Begründung an.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const updated = await rejectDocument(docId, reason.trim());
      onRejected(updated);
    } catch (err) {
      setError(friendlyError(err, "Zurückweisen fehlgeschlagen."));
      setSaving(false);
    }
  }

  if (!mounted) return null;

  return createPortal(
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-md">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
          <h2 className="text-base font-semibold text-gray-800">Zurückweisen</h2>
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
            „{docTitle}" wird in den Status <strong>Entwurf</strong> zurückgesetzt. Die Begründung ist für die
            Bearbeitung sichtbar.
          </p>

          {error && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-red-700 text-sm">
              {error}
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Begründung <span className="text-red-500">*</span>
            </label>
            <textarea
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              required
              rows={4}
              autoFocus
              placeholder="Was muss überarbeitet werden?"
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
              className="px-4 py-2 text-sm font-medium text-white bg-red-600 rounded-lg hover:bg-red-700 disabled:opacity-60 transition-colors"
            >
              {saving ? "Wird zurückgewiesen …" : "Zurückweisen"}
            </button>
          </div>
        </form>
      </div>
    </div>,
    document.body
  );
}
