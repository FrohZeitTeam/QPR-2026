"use client";

/**
 * ResearchUploadButton — Datei-Upload pro Research-Frage.
 *
 * - Akzeptiert PDF/DOCX (max 50 MB).
 * - Optionale Notiz ("Was wurde geforscht?") wird mit dem Upload uebertragen.
 * - Magic-Bytes-/MIME-Validierung passiert serverseitig (415 -> klare Message).
 * - Erfolgreiches Hochladen ruft ``onUploaded`` mit dem frischen Upload-Eintrag
 *   auf, sodass die Eltern-Liste optimistic erweitert werden kann (ohne
 *   Full-Refetch).
 *
 * Hinweis: Der Server liefert nach POST nur eine ``ResearchUploadResponse``
 * (kein vollstaendiger ``ResearchUpload``). Wir fuellen die fehlenden Felder
 * (uploaded_at/uploader/content_type) lokal aus der Datei und dem aktuellen
 * User — exakt so wie der Server sie nach dem naechsten Detail-GET liefern
 * wuerde.
 */

import { useRef, useState } from "react";
import { apiUpload, ApiRequestError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Button, Textarea } from "@/components/ui";
import type {
  ResearchUpload,
  ResearchUploadResponse,
} from "@/lib/types";

const MAX_BYTES = 50 * 1024 * 1024;
const ACCEPT = ".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document";

interface Props {
  questionId: string;
  onUploaded: (upload: ResearchUpload) => void;
}

export function ResearchUploadButton({ questionId, onUploaded }: Props) {
  const { user } = useAuth();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [notiz, setNotiz] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  function reset() {
    setFile(null);
    setNotiz("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    setError(null);
    setSuccess(null);
    const f = e.target.files?.[0] ?? null;
    if (!f) {
      setFile(null);
      return;
    }
    if (f.size > MAX_BYTES) {
      setError(`Datei zu gross — max. 50 MB (Ihre Datei: ${(f.size / 1024 / 1024).toFixed(1)} MB).`);
      setFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      return;
    }
    setFile(f);
  }

  async function handleUpload() {
    if (!file) {
      setError("Bitte zuerst eine PDF/DOCX-Datei auswaehlen.");
      return;
    }
    setBusy(true);
    setError(null);
    setSuccess(null);

    const form = new FormData();
    form.append("file", file);
    // Notiz als zusaetzliches Form-Feld (FastAPI ``Body(default=None)``).
    if (notiz.trim().length > 0) {
      form.append("notiz", notiz.trim());
    }

    try {
      const res = await apiUpload<ResearchUploadResponse>(
        `/api/admin/research/questions/${encodeURIComponent(questionId)}/upload`,
        form,
      );

      // Optimistic: lokal einen vollstaendigen Upload-Eintrag bauen, damit die
      // Liste sofort aktualisiert werden kann, ohne auf den naechsten Detail-
      // GET zu warten.
      const localUpload: ResearchUpload = {
        id: res.upload_id,
        question_id: res.question_id,
        filename: res.filename,
        size_bytes: res.size_bytes,
        content_type: file.type || "application/octet-stream",
        uploaded_by_user_id: user?.id ?? null,
        uploaded_at: new Date().toISOString(),
        notiz: notiz.trim().length > 0 ? notiz.trim() : null,
      };
      onUploaded(localUpload);
      setSuccess(`„${res.filename}" erfolgreich hochgeladen.`);
      reset();
    } catch (e) {
      if (e instanceof ApiRequestError) {
        if (e.status === 415) {
          setError(
            `Dateiformat nicht erlaubt: ${e.detail}. ` +
            "Nur echte PDF- oder DOCX-Dateien werden akzeptiert (Magic-Byte-Check).",
          );
        } else if (e.status === 413) {
          setError(`Datei zu gross: ${e.detail}`);
        } else if (e.status === 403) {
          setError("Sie haben keine Berechtigung fuer R&D-Uploads (nur Inhaber/QMB).");
        } else {
          setError(`Upload fehlgeschlagen (${e.status}): ${e.detail}`);
        }
      } else {
        setError("Upload fehlgeschlagen — Netzwerkfehler.");
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <input
          ref={fileInputRef}
          type="file"
          accept={ACCEPT}
          onChange={handleFileChange}
          disabled={busy}
          className="block text-sm text-gray-700 file:mr-3 file:rounded-md file:border file:border-petrol-300 file:bg-white file:px-3 file:py-2 file:text-sm file:font-medium file:text-petrol-700 hover:file:bg-petrol-50 hover:file:border-petrol-400 file:cursor-pointer"
          aria-label="PDF oder DOCX auswaehlen"
        />
        {file && (
          <span className="text-xs text-gray-600 font-medium">
            {file.name} — {(file.size / 1024 / 1024).toFixed(2)} MB
          </span>
        )}
      </div>

      <Textarea
        label="Notiz (optional)"
        hint="Was wurde geforscht? Welche Quelle / welcher Stand?"
        placeholder="z. B. DNQP-Expertenstandard Schmerz, Aktualisierung 2024"
        value={notiz}
        onChange={(e) => setNotiz(e.target.value)}
        rows={2}
        disabled={busy}
        maxLength={500}
      />

      <div className="flex items-center gap-2">
        <Button
          type="button"
          variant="primary"
          size="md"
          onClick={handleUpload}
          loading={busy}
          disabled={busy || !file}
          leftIcon={
            !busy ? (
              <svg
                aria-hidden="true"
                viewBox="0 0 24 24"
                className="h-4 w-4"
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
            ) : undefined
          }
        >
          {busy ? "Wird hochgeladen …" : "PDF/DOCX hochladen"}
        </Button>
        {file && !busy && (
          <Button type="button" variant="ghost" size="md" onClick={reset}>
            Abbrechen
          </Button>
        )}
      </div>

      {error && (
        <p className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700" role="alert">
          {error}
        </p>
      )}
      {success && (
        <p className="rounded-md border border-green-200 bg-green-50 px-3 py-2 text-xs text-green-700" role="status">
          {success}
        </p>
      )}
    </div>
  );
}
