"use client";

import { useState } from "react";
import { apiBlob, apiFetch, ApiRequestError } from "@/lib/api";
import type { Document } from "@/lib/types";
import { DocTypeBadge } from "./DocTypeBadge";
import { QbBadge } from "./QbBadge";
import { ExpiryBadge } from "./ExpiryBadge";
import { EditDocModal } from "./EditDocModal";

interface DocRowProps {
  doc: Document;
  onUpdated: (updated: Document) => void;
  onDeleted: (id: number) => void;
}

function formatDateTime(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function DocRow({ doc, onUpdated, onDeleted }: DocRowProps) {
  const [downloading, setDownloading] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [showEdit, setShowEdit] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  async function handleDownload() {
    setDownloading(true);
    setActionError(null);
    try {
      const { blob, filename } = await apiBlob(`/api/documents/${doc.id}/download`);
      const url = URL.createObjectURL(blob);
      const a = window.document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setActionError(err instanceof ApiRequestError ? err.detail : "Download fehlgeschlagen.");
    } finally {
      setDownloading(false);
    }
  }

  async function handleDelete() {
    if (!confirmDelete) {
      setConfirmDelete(true);
      return;
    }
    setDeleting(true);
    setActionError(null);
    try {
      await apiFetch(`/api/documents/${doc.id}`, { method: "DELETE" });
      onDeleted(doc.id);
    } catch (err) {
      setActionError(err instanceof ApiRequestError ? err.detail : "Löschen fehlgeschlagen.");
      setDeleting(false);
      setConfirmDelete(false);
    }
  }

  return (
    <>
      {showEdit && (
        <EditDocModal
          doc={doc}
          onClose={() => setShowEdit(false)}
          onSaved={(updated) => {
            setShowEdit(false);
            onUpdated(updated);
          }}
        />
      )}
      <tr className="hover:bg-gray-50 transition-colors">
        <td className="px-4 py-3">
          <div className="font-medium text-gray-800 text-sm">{doc.title}</div>
          <div className="text-xs text-gray-400 mt-0.5">{doc.original_filename} · {formatBytes(doc.size_bytes)}</div>
        </td>
        <td className="px-4 py-3">
          <DocTypeBadge docType={doc.doc_type} />
        </td>
        <td className="px-4 py-3">
          <QbBadge qbKey={doc.qb_key} />
        </td>
        <td className="px-4 py-3">
          <ExpiryBadge validUntil={doc.valid_until} />
        </td>
        <td className="px-4 py-3 text-sm text-gray-500">
          {formatDateTime(doc.created_at)}
        </td>
        <td className="px-4 py-3">
          <div className="flex items-center gap-1">
            {/* Download */}
            <button
              onClick={handleDownload}
              disabled={downloading}
              title="Herunterladen"
              className="p-1.5 rounded hover:bg-[#eaf0f6] text-[#1A5276] hover:text-[#2E86C1] transition-colors disabled:opacity-50"
            >
              {downloading ? (
                <span className="w-4 h-4 border-2 border-[#1A5276] border-t-transparent rounded-full animate-spin block" />
              ) : (
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                </svg>
              )}
            </button>

            {/* Edit */}
            <button
              onClick={() => setShowEdit(true)}
              title="Bearbeiten"
              className="p-1.5 rounded hover:bg-[#eaf0f6] text-gray-500 hover:text-[#1A5276] transition-colors"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
              </svg>
            </button>

            {/* Delete */}
            {confirmDelete ? (
              <div className="flex items-center gap-1">
                <button
                  onClick={handleDelete}
                  disabled={deleting}
                  className="px-2 py-1 text-xs font-medium text-white bg-red-600 rounded hover:bg-red-700 disabled:opacity-50 transition-colors"
                >
                  {deleting ? "…" : "Löschen"}
                </button>
                <button
                  onClick={() => setConfirmDelete(false)}
                  className="px-2 py-1 text-xs font-medium text-gray-600 bg-gray-100 rounded hover:bg-gray-200 transition-colors"
                >
                  Abbruch
                </button>
              </div>
            ) : (
              <button
                onClick={() => setConfirmDelete(true)}
                title="Löschen"
                className="p-1.5 rounded hover:bg-red-50 text-gray-400 hover:text-red-600 transition-colors"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              </button>
            )}
          </div>
          {actionError && (
            <p className="text-xs text-red-600 mt-1">{actionError}</p>
          )}
        </td>
      </tr>
    </>
  );
}
