"use client";

import { useState, useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { Document, DocumentUpdateRequest } from "@/lib/types";
import { DOC_TYPE_OPTIONS, QB_OPTIONS } from "./constants";
import { Button, Input, Select, Field, Alert, controlClass } from "@/components/ui";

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
  const dialogRef = useRef<HTMLDivElement>(null);
  useEffect(() => setMounted(true), []);

  // Escape schließt + Tab bleibt im Dialog (WCAG 2.1.2)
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
    <div
      ref={dialogRef}
      role="dialog"
      aria-modal="true"
      aria-labelledby="edit-doc-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div className="bg-white rounded-xl shadow-xl w-full max-w-md">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
          <h2 id="edit-doc-title" className="text-base font-semibold text-petrol-800">Dokument bearbeiten</h2>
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
          {error && <Alert tone="error">{error}</Alert>}

          <Input
            label="Titel"
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />

          <Select
            label="Dokumenttyp"
            required
            value={docType}
            onChange={(e) => setDocType(e.target.value)}
          >
            {DOC_TYPE_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </Select>

          <Select
            label="Qualitätsbereich (optional)"
            value={qbKey}
            onChange={(e) => setQbKey(e.target.value)}
          >
            <option value="">– kein QB –</option>
            {QB_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </Select>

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

          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={onClose}>
              Abbrechen
            </Button>
            <Button type="submit" loading={saving}>
              {saving ? "Speichern …" : "Speichern"}
            </Button>
          </div>
        </form>
      </div>
    </div>,
    document.body
  );
}
