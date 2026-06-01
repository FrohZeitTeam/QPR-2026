"use client";

/**
 * UploadForm (Issue #260) — Client-Component fuer die Self-Service-Seite.
 *
 * Flow:
 *   1. Lade Meta-Daten (GET /api/delegations/upload/{token})
 *   2. Zeige Pflicht-Titel + MA-Name
 *   3. File-Picker (PDF/JPG/PNG, max 20 MB)
 *   4. POST multipart -> Success-Screen
 *
 * Bewusst KEINE Anbindung an apiFetch (das ist fuer eingeloggte Calls mit
 * Cookie + Refresh — hier waere das eher schaedlich, weil 401-Refresh-Loops
 * auf einem public Endpoint nichts zu suchen haben). Wir nutzen rohen fetch.
 */

import { useEffect, useState } from "react";

const BACKEND_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const MAX_BYTES = 20 * 1024 * 1024;
const ALLOWED_EXTENSIONS = [".pdf", ".jpg", ".jpeg", ".png"];

interface Meta {
  pflicht_titel: string;
  mitarbeiter_name: string;
}

interface UploadFormProps {
  token: string;
}

export function UploadForm({ token }: UploadFormProps) {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetch(
      `${BACKEND_URL}/api/delegations/upload/${encodeURIComponent(token)}`,
      { credentials: "omit" },
    )
      .then(async (res) => {
        if (!res.ok) {
          throw new Error(
            res.status === 404
              ? "Der Link ist ungueltig oder abgelaufen."
              : `Server-Fehler ${res.status}`,
          );
        }
        return (await res.json()) as Meta;
      })
      .then((m) => {
        if (!cancelled) setMeta(m);
      })
      .catch((e: unknown) => {
        if (!cancelled) {
          setLoadError(
            e instanceof Error ? e.message : "Konnte Link nicht pruefen.",
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, [token]);

  function chooseFile(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0] ?? null;
    setSubmitError(null);
    if (f == null) {
      setFile(null);
      return;
    }
    const name = f.name.toLowerCase();
    const okExt = ALLOWED_EXTENSIONS.some((ext) => name.endsWith(ext));
    if (!okExt) {
      setSubmitError("Nur PDF, JPG oder PNG erlaubt.");
      setFile(null);
      return;
    }
    if (f.size > MAX_BYTES) {
      setSubmitError("Datei zu gross — max. 20 MB.");
      setFile(null);
      return;
    }
    setFile(f);
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(
        `${BACKEND_URL}/api/delegations/upload/${encodeURIComponent(token)}/file`,
        { method: "POST", body: fd, credentials: "omit" },
      );
      if (!res.ok) {
        let detail = `Server-Fehler ${res.status}`;
        try {
          const body = await res.json();
          if (typeof body?.detail === "string") detail = body.detail;
        } catch {
          /* ignore */
        }
        throw new Error(detail);
      }
      setDone(true);
    } catch (err) {
      setSubmitError(
        err instanceof Error ? err.message : "Upload fehlgeschlagen.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  // Erfolgs-Screen
  if (done) {
    return (
      <div className="rounded-2xl bg-white p-8 shadow-lg">
        <div className="mb-4 flex items-center justify-center">
          <div className="grid h-14 w-14 place-items-center rounded-full bg-emerald-50">
            <svg
              className="h-7 w-7 text-emerald-600"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={2}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M5 13l4 4L19 7"
              />
            </svg>
          </div>
        </div>
        <h1 className="text-center text-xl font-semibold text-petrol-800">
          Vielen Dank!
        </h1>
        <p className="mt-2 text-center text-sm text-gray-600">
          Ihr Nachweis wurde an die Einrichtung uebermittelt. Die
          Qualitaetsmanagement-Beauftragte wird ihn pruefen — Sie muessen
          nichts weiter tun.
        </p>
      </div>
    );
  }

  // Fehler beim Meta-Laden -> klarer Hinweis, kein Form
  if (loadError) {
    return (
      <div className="rounded-2xl bg-white p-8 shadow-lg">
        <h1 className="text-center text-xl font-semibold text-petrol-800">
          Link ungueltig
        </h1>
        <p className="mt-3 text-center text-sm text-gray-600">{loadError}</p>
        <p className="mt-2 text-center text-xs text-gray-500">
          Bitte wenden Sie sich an die Einrichtung — der Link kann neu
          erzeugt werden.
        </p>
      </div>
    );
  }

  // Loading
  if (!meta) {
    return (
      <div className="rounded-2xl bg-white p-8 shadow-lg text-center text-sm text-gray-500">
        Link wird geprueft …
      </div>
    );
  }

  return (
    <div className="rounded-2xl bg-white p-8 shadow-lg">
      <h1 className="text-xl font-semibold text-petrol-800">
        Nachweis hochladen
      </h1>
      <p className="mt-1 text-sm text-gray-600">
        Hallo {meta.mitarbeiter_name}, bitte laden Sie den geforderten
        Nachweis zur folgenden Pflicht hoch:
      </p>

      <div className="mt-4 rounded-md bg-petrol-50 px-3 py-2 text-sm font-medium text-petrol-800">
        {meta.pflicht_titel}
      </div>

      <form onSubmit={submit} className="mt-5 space-y-4">
        <div>
          <label className="mb-1 block text-xs font-semibold text-gray-700">
            Datei (PDF, JPG oder PNG, max. 20 MB)
          </label>
          <input
            type="file"
            accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png"
            onChange={chooseFile}
            className="block w-full text-sm text-gray-700 file:mr-3 file:rounded-md file:border-0 file:bg-petrol-700 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-white hover:file:bg-petrol-800"
          />
        </div>

        {submitError && (
          <div className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
            {submitError}
          </div>
        )}

        <button
          type="submit"
          disabled={!file || submitting}
          className="w-full rounded-md bg-petrol-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-petrol-800 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {submitting ? "Wird hochgeladen …" : "Hochladen"}
        </button>

        <p className="text-center text-xs text-gray-500">
          Dieser Link ist 14 Tage gueltig. Ihre Daten werden ausschliesslich
          fuer die Pruefung durch Ihre Einrichtung verwendet.
        </p>
      </form>
    </div>
  );
}
