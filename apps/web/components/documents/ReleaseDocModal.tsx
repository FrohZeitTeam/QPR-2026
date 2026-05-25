"use client";

import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { friendlyError } from "@/lib/errors";
import { releaseDocument } from "@/lib/doc-workflow";
import type { Document, DocumentReleaseRequest } from "@/lib/types";
import { Button, Field, Textarea, Alert, controlClass } from "@/components/ui";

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
  const dialogRef = useRef<HTMLDivElement>(null);
  useEffect(() => setMounted(true), []);

  useEffect(() => {
    if (!mounted) return;
    // Fokus auf ersten fokussierbaren Element setzen
    const el = dialogRef.current;
    if (el) {
      const first = el.querySelector<HTMLElement>(
        'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
      );
      first?.focus();
    }
  }, [mounted]);

  useEffect(() => {
    const FOCUSABLE = 'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") { onClose(); return; }
      if (e.key === "Tab") {
        const el = dialogRef.current;
        if (!el) return;
        const nodes = Array.from(el.querySelectorAll<HTMLElement>(FOCUSABLE));
        if (nodes.length === 0) return;
        const first = nodes[0];
        const last = nodes[nodes.length - 1];
        if (e.shiftKey) {
          if (document.activeElement === first) { e.preventDefault(); last.focus(); }
        } else {
          if (document.activeElement === last) { e.preventDefault(); first.focus(); }
        }
      }
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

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
    <div
      ref={dialogRef}
      role="dialog"
      aria-modal="true"
      aria-labelledby="release-doc-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div className="bg-white rounded-xl shadow-xl w-full max-w-md">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
          <h2 id="release-doc-title" className="text-base font-semibold text-petrol-800">Dokument freigeben</h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 transition-colors rounded-md focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
            aria-label="Schließen"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <form onSubmit={handleSubmit} className="px-6 py-5 space-y-4">
          <div className="rounded-lg bg-petrol-50 border border-petrol-200 px-3 py-2.5 text-sm text-petrol-900">
            <span className="font-semibold">„Freigeben" heißt: Dieses Dokument ist fertig und geprüft.</span>{" "}
            Danach zählt „{doc.title}" in Ihrer Prüfungsmappe. Eine neue Version können Sie jederzeit anlegen.
          </div>
          <p className="text-xs text-gray-500">
            Die Datumsfelder sind optional: ohne Angabe gilt heute als Gültigkeitsbeginn und in 3 Jahren als Wiedervorlage.
          </p>

          {error && <Alert tone="error">{error}</Alert>}

          <div className="grid grid-cols-2 gap-3">
            <Field label="Gültig ab">
              <input
                type="date"
                value={validFrom}
                onChange={(e) => setValidFrom(e.target.value)}
                className={controlClass}
              />
            </Field>
            <Field label="Gültig bis">
              <input
                type="date"
                value={validUntil}
                onChange={(e) => setValidUntil(e.target.value)}
                className={controlClass}
              />
            </Field>
          </div>

          <Field label="Wiedervorlage" hint="Erinnerung zur Überprüfung des Dokuments.">
            <input
              type="date"
              value={reviewDate}
              onChange={(e) => setReviewDate(e.target.value)}
              className={controlClass}
            />
          </Field>

          <Textarea
            label="Änderungsnotiz (optional)"
            rows={2}
            value={changeNote}
            onChange={(e) => setChangeNote(e.target.value)}
            placeholder="Was hat sich in dieser Version geändert?"
          />

          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={onClose}>
              Abbrechen
            </Button>
            <Button
              type="submit"
              loading={saving}
              className="bg-ampel-gruen hover:brightness-110"
            >
              {saving ? "Wird freigegeben …" : "Freigeben"}
            </Button>
          </div>
        </form>
      </div>
    </div>,
    document.body
  );
}
