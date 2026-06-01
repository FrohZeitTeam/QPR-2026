"use client";

/**
 * LivePdfPreview — Live-PDF-Vorschau bei Tipp-Pause (Issue #268).
 *
 * Erwartet vom Parent (Editor) den aktuellen HTML-Stand. Sobald der User
 * 2 Sekunden lang nichts mehr tippt (useDebounce), wird das Backend
 * `POST /api/cockpit/document-drafts/{templateKey}/preview-pdf` mit dem
 * HTML angefragt; die zurueckkommende PDF-Blob-URL wird in einem iframe
 * angezeigt.
 *
 * Tenant-Isolation: Die Komponente kennt KEINE org_id. Der Backend-Pfad
 * ist allein ueber den Auth-Cookie / X-Org-Id-Header org-gebunden.
 *
 * Verhalten:
 *  - Leerer HTML-Stand → keine Anfrage, leere Vorschau.
 *  - Neuer Render abgeschlossen → alte Blob-URL wird via URL.revokeObjectURL
 *    freigegeben (sonst Memory-Leak in Long-Editor-Sessions).
 *  - Race-Schutz: ueberholte Antworten werden verworfen (Sequenz-Counter).
 *  - Fehler: 429 → "Vorschau-Limit erreicht", 5xx → generischer Hinweis,
 *    der Editor bleibt nutzbar.
 */

import { useEffect, useRef, useState } from "react";
import { ApiRequestError } from "@/lib/api";
import { useDebounce } from "@/hooks/useDebounce";

// Wir lesen die BASE_URL nicht aus lib/api.ts (dort nicht exportiert) —
// das Modul nutzt dieselbe Env-Var. Frontends bauen die URL gleich auf.
const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// Local copy of localStorage key for active org (lib/api.ts hält den Key
// modul-intern; wir spiegeln den exakt selben String). Wenn der Key in api.ts
// jemals geaendert wird, MUSS hier mitgezogen werden.
const ACTIVE_ORG_KEY = "qpr_active_org";

export interface LivePdfPreviewProps {
  /** Vorlagen-Schluessel (Pfad-Parameter). */
  templateKey: string;
  /** Aktueller HTML-Stand aus dem Editor. */
  contentHtml: string;
  /** Debounce-Fenster in ms (Default 2000 = Tipp-Pause). */
  debounceMs?: number;
  /** Optional: Klassen fuer den iframe-Container. */
  className?: string;
}

type PreviewStatus = "idle" | "loading" | "ready" | "error";

export function LivePdfPreview({
  templateKey,
  contentHtml,
  debounceMs = 2000,
  className,
}: LivePdfPreviewProps) {
  const debouncedHtml = useDebounce(contentHtml, debounceMs);

  const [status, setStatus] = useState<PreviewStatus>("idle");
  const [pdfUrl, setPdfUrl] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Race-Schutz: nur die juengste Anfrage darf das UI aktualisieren.
  const seqRef = useRef(0);
  // Aktuell angezeigte Blob-URL — beim Wechsel/Unmount revoken.
  const activeUrlRef = useRef<string | null>(null);

  useEffect(() => {
    // Leeres HTML → keine Anfrage, alte Vorschau ggf. behalten.
    if (!debouncedHtml.trim()) {
      return;
    }

    const mySeq = ++seqRef.current;
    setStatus("loading");
    setErrorMsg(null);

    const controller = new AbortController();

    const headers = new Headers({ "Content-Type": "application/json" });
    if (typeof window !== "undefined") {
      const orgId = window.localStorage.getItem(ACTIVE_ORG_KEY);
      if (orgId) headers.set("X-Org-Id", orgId);
    }

    void (async () => {
      try {
        const res = await fetch(
          `${BASE_URL}/api/cockpit/document-drafts/${encodeURIComponent(
            templateKey,
          )}/preview-pdf`,
          {
            method: "POST",
            headers,
            credentials: "include",
            body: JSON.stringify({ content_html: debouncedHtml }),
            signal: controller.signal,
          },
        );

        if (!res.ok) {
          let detail = `HTTP ${res.status}`;
          try {
            const errBody = (await res.json()) as { detail?: string };
            if (errBody?.detail) detail = errBody.detail;
          } catch {
            // ignore JSON parse failures
          }
          throw new ApiRequestError(res.status, detail);
        }

        const blob = await res.blob();
        if (mySeq !== seqRef.current) {
          // ueberholt – Antwort verwerfen
          return;
        }
        const url = URL.createObjectURL(blob);
        // alte URL freigeben
        if (activeUrlRef.current) {
          URL.revokeObjectURL(activeUrlRef.current);
        }
        activeUrlRef.current = url;
        setPdfUrl(url);
        setStatus("ready");
      } catch (err) {
        if (mySeq !== seqRef.current) return;
        if ((err as { name?: string })?.name === "AbortError") return;
        setStatus("error");
        if (err instanceof ApiRequestError) {
          if (err.status === 429) {
            setErrorMsg(
              "Vorschau-Limit erreicht (30 Renders/Std). Bitte spaeter erneut versuchen.",
            );
          } else if (err.status === 413) {
            setErrorMsg("Inhalt zu gross fuer die Live-Vorschau (>5 MB).");
          } else {
            setErrorMsg(err.detail || "Vorschau fehlgeschlagen.");
          }
        } else {
          setErrorMsg(
            err instanceof Error ? err.message : "Vorschau fehlgeschlagen.",
          );
        }
      }
    })();

    return () => {
      controller.abort();
    };
  }, [templateKey, debouncedHtml]);

  // Unmount-Cleanup: letzte Blob-URL freigeben.
  useEffect(() => {
    return () => {
      if (activeUrlRef.current) {
        URL.revokeObjectURL(activeUrlRef.current);
        activeUrlRef.current = null;
      }
    };
  }, []);

  return (
    <div
      className={
        className ??
        "relative flex h-full w-full flex-col rounded border border-slate-200 bg-white"
      }
      aria-label="Live-PDF-Vorschau"
    >
      {/* Status-Leiste */}
      <div className="flex items-center justify-between border-b border-slate-100 px-3 py-1.5 text-xs text-slate-600">
        <span>Live-Vorschau</span>
        <span aria-live="polite">
          {status === "loading" && "Rendern …"}
          {status === "ready" && "Aktuell"}
          {status === "error" && (
            <span className="text-red-600">Vorschau-Fehler</span>
          )}
          {status === "idle" && "Bereit"}
        </span>
      </div>

      {/* Body */}
      <div className="relative flex-1">
        {pdfUrl !== null && (
          <iframe
            key={pdfUrl}
            src={pdfUrl}
            title="PDF-Vorschau"
            className="h-full w-full"
          />
        )}

        {/* Overlay: erstes Mal, noch kein PDF da */}
        {pdfUrl === null && status !== "error" && (
          <div className="flex h-full items-center justify-center text-sm text-slate-500">
            {status === "loading"
              ? "Vorschau wird erstellt …"
              : "Schreib oder fuege Inhalt ein — die Vorschau folgt."}
          </div>
        )}

        {/* Loading-Pill ueber bestehender Vorschau */}
        {pdfUrl !== null && status === "loading" && (
          <div className="pointer-events-none absolute right-3 top-3 rounded-full bg-slate-900/80 px-3 py-1 text-xs text-white shadow">
            Aktualisiere …
          </div>
        )}

        {/* Error-Overlay */}
        {status === "error" && errorMsg && (
          <div className="absolute inset-x-3 top-3 rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800 shadow">
            {errorMsg}
          </div>
        )}
      </div>
    </div>
  );
}
