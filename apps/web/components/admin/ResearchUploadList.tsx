"use client";

/**
 * ResearchUploadList — Tabelle aller Uploads zu einer Research-Frage.
 *
 * Spalten: Filename | Uploader | Datum | Size | Notiz | Aktion (Download / Loeschen).
 *
 * - Download oeffnet den Backend-Endpoint via ``window.open`` (FileResponse als
 *   Attachment — kein inline-Render im Browser, schuetzt vor hypothetischem
 *   Magic-Byte-Bypass).
 * - Loeschen ist nur fuer eigene Uploads erlaubt (Backend prueft 403, Frontend
 *   blendet den Button fuer fremde Uploads aus, damit die UI ehrlich ist).
 */

import { useState } from "react";
import { apiFetch, apiUrl, ApiRequestError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { ResearchUpload } from "@/lib/types";

interface Props {
  questionId: string;
  uploads: ResearchUpload[];
  /** Userliste fuer Uploader-Auflösung (id -> "Vorname N."). */
  userLookup?: Record<number, string>;
  /** Wird nach erfolgreichem Loeschen mit der upload_id aufgerufen. */
  onDeleted: (uploadId: number) => void;
}

function formatBytes(size: number): string {
  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
  return `${(size / 1024 / 1024).toFixed(2)} MB`;
}

function formatDate(iso: string): string {
  try {
    return new Date(iso).toLocaleString("de-DE", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

export function ResearchUploadList({
  questionId,
  uploads,
  userLookup,
  onDeleted,
}: Props) {
  const { user } = useAuth();
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  function handleDownload(uploadId: number) {
    const path = `/api/admin/research/questions/${encodeURIComponent(questionId)}/uploads/${uploadId}/download`;
    window.open(apiUrl(path), "_blank", "noopener,noreferrer");
  }

  async function handleDelete(uploadId: number) {
    if (!window.confirm("Diesen Upload wirklich loeschen? Die Datei wird vom Server entfernt.")) {
      return;
    }
    setDeletingId(uploadId);
    setError(null);
    try {
      await apiFetch<void>(
        `/api/admin/research/questions/${encodeURIComponent(questionId)}/uploads/${uploadId}`,
        { method: "DELETE" },
      );
      onDeleted(uploadId);
    } catch (e) {
      if (e instanceof ApiRequestError) {
        setError(`Loeschen fehlgeschlagen (${e.status}): ${e.detail}`);
      } else {
        setError("Loeschen fehlgeschlagen — Netzwerkfehler.");
      }
    } finally {
      setDeletingId(null);
    }
  }

  if (uploads.length === 0) {
    return (
      <p className="text-sm text-gray-500 italic">
        Noch keine Uploads. Bitte ueber den Upload-Button oben eine PDF/DOCX hinzufuegen.
      </p>
    );
  }

  return (
    <div className="space-y-2">
      {error && (
        <p className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700" role="alert">
          {error}
        </p>
      )}
      <div className="overflow-x-auto">
        <table className="min-w-full text-sm">
          <thead className="bg-gray-50 text-xs uppercase tracking-wide text-gray-500">
            <tr>
              <th className="px-3 py-2 text-left font-semibold">Datei</th>
              <th className="px-3 py-2 text-left font-semibold">Uploader</th>
              <th className="px-3 py-2 text-left font-semibold">Datum</th>
              <th className="px-3 py-2 text-right font-semibold">Groesse</th>
              <th className="px-3 py-2 text-left font-semibold">Notiz</th>
              <th className="px-3 py-2 text-right font-semibold">Aktion</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {uploads.map((up) => {
              const isOwner =
                user != null &&
                up.uploaded_by_user_id != null &&
                up.uploaded_by_user_id === user.id;
              const uploaderLabel =
                up.uploaded_by_user_id != null
                  ? userLookup?.[up.uploaded_by_user_id] ?? `User #${up.uploaded_by_user_id}`
                  : "—";
              return (
                <tr key={up.id} className="hover:bg-gray-50/60">
                  <td className="px-3 py-2 align-top">
                    <span className="font-medium text-petrol-800 break-all">
                      {up.filename}
                    </span>
                  </td>
                  <td className="px-3 py-2 align-top text-gray-700">{uploaderLabel}</td>
                  <td className="px-3 py-2 align-top text-gray-600 whitespace-nowrap">
                    {formatDate(up.uploaded_at)}
                  </td>
                  <td className="px-3 py-2 align-top text-right text-gray-700 tabular-nums whitespace-nowrap">
                    {formatBytes(up.size_bytes)}
                  </td>
                  <td className="px-3 py-2 align-top text-gray-600 max-w-xs">
                    {up.notiz ? (
                      <span className="block text-xs">{up.notiz}</span>
                    ) : (
                      <span className="text-gray-400 italic text-xs">—</span>
                    )}
                  </td>
                  <td className="px-3 py-2 align-top whitespace-nowrap text-right">
                    <div className="inline-flex gap-2">
                      <button
                        type="button"
                        onClick={() => handleDownload(up.id)}
                        className="text-xs font-medium text-petrol-700 underline-offset-2 hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-cta rounded"
                      >
                        Download
                      </button>
                      {isOwner && (
                        <button
                          type="button"
                          onClick={() => handleDelete(up.id)}
                          disabled={deletingId === up.id}
                          className="text-xs font-medium text-red-700 underline-offset-2 hover:underline disabled:opacity-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-red-400 rounded"
                        >
                          {deletingId === up.id ? "Loeschen …" : "Loeschen"}
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
