"use client";

import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { friendlyError } from "@/lib/errors";
import { getDocumentVersions } from "@/lib/doc-workflow";
import { DocStatusBadge } from "./DocStatusBadge";
import type { Document } from "@/lib/types";
import { Spinner, Alert } from "@/components/ui";

interface VersionsModalProps {
  docId: number;
  docTitle: string;
  onClose: () => void;
}

function fmtDate(iso: string | null): string {
  if (!iso) return "–";
  return new Date(iso).toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

/**
 * Modal mit der Versionshistorie eines Dokuments
 * (GET /api/documents/{id}/versions, neueste zuerst).
 */
export function VersionsModal({ docId, docTitle, onClose }: VersionsModalProps) {
  const [versions, setVersions] = useState<Document[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [mounted, setMounted] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);

  useEffect(() => setMounted(true), []);

  // Escape closes + Tab stays inside (WCAG 2.1.2)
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

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    getDocumentVersions(docId)
      .then((data) => {
        if (active) setVersions(data);
      })
      .catch((err) => {
        if (active) setError(friendlyError(err, "Versionshistorie konnte nicht geladen werden."));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [docId]);

  if (!mounted) return null;

  return createPortal(
    <div
      ref={dialogRef}
      role="dialog"
      aria-modal="true"
      aria-labelledby="versions-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div className="bg-white rounded-xl shadow-xl w-full max-w-lg max-h-[80vh] flex flex-col">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200 flex-shrink-0">
          <h2 id="versions-title" className="text-base font-semibold text-petrol-800 truncate pr-3">Versionen — {docTitle}</h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 transition-colors rounded-md focus:outline-none focus-visible:ring-2 focus-visible:ring-cta shrink-0"
            aria-label="Schließen"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="px-6 py-5 overflow-y-auto">
          {loading ? (
            <div className="flex items-center justify-center h-24 text-cta">
              <Spinner size={24} />
            </div>
          ) : error ? (
            <Alert tone="error">{error}</Alert>
          ) : !versions || versions.length === 0 ? (
            <p className="text-sm text-gray-500 text-center py-6">Keine Versionen vorhanden.</p>
          ) : (
            <ol className="space-y-3">
              {versions.map((v) => (
                <li key={v.id} className="border border-gray-200 rounded-lg p-3">
                  <div className="flex items-center justify-between gap-2">
                    <DocStatusBadge status={v.status} version={v.version} />
                    <span className="text-xs text-gray-400 tabular-nums">
                      {v.released_at ? `Freigegeben ${fmtDate(v.released_at)}` : `Erstellt ${fmtDate(v.created_at)}`}
                    </span>
                  </div>
                  <div className="mt-2 grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-gray-500">
                    {v.valid_from && <span>Gültig ab: {fmtDate(v.valid_from)}</span>}
                    {v.valid_until && <span>Gültig bis: {fmtDate(v.valid_until)}</span>}
                    {v.review_date && <span>Wiedervorlage: {fmtDate(v.review_date)}</span>}
                  </div>
                  {v.change_note && (
                    <p className="mt-2 text-xs text-gray-600 bg-gray-50 rounded px-2 py-1.5">{v.change_note}</p>
                  )}
                </li>
              ))}
            </ol>
          )}
        </div>
      </div>
    </div>,
    document.body
  );
}
