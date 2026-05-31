"use client";

/**
 * /cockpit/mappe — Live-PDF-Vorschau der Prüfungsmappe (Issue #271).
 *
 * Rechte Spalte zeigt das aktuelle Gesamt-PDF (Cover + TOC + alle Belege) in
 * einem Iframe. Solange der MappenEditor (links) noch nicht gemerged ist,
 * blenden wir links nur einen Platzhalter ein — die Iframe-Logik bleibt davon
 * unberührt und funktioniert bereits.
 *
 * Auto-Refresh:
 *  - manueller Refresh-Button
 *  - lauscht auf das Window-CustomEvent `mappe:reorder`, das der MappenEditor
 *    nach jedem Drag-Drop / Slot-Verschieben feuert. So sieht der Inhaber
 *    seine Änderungen direkt im PDF, ohne F5.
 *
 * Tenant: das Backend liest org_id aus der Session (ctx.org_id) — kein Query-
 * Parameter, der manipuliert werden könnte. Wir reichen lediglich Cookies
 * durch (apiBlob → credentials: "include").
 */

import { useCallback, useEffect, useRef, useState } from "react";

import { apiBlob, ApiRequestError } from "@/lib/api";
import { Alert, Button, PageHeader, Spinner } from "@/components/ui";

const PREVIEW_PATH = "/api/mappe/preview-pdf";

export default function CockpitMappePage() {
  const [pdfUrl, setPdfUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Object-URLs müssen wir nach dem Wechsel explizit freigeben, sonst leakt
  // jeder Refresh ein paar MB im Browser-Speicher.
  const lastUrlRef = useRef<string | null>(null);

  const loadPreview = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const { blob } = await apiBlob(PREVIEW_PATH);
      const url = URL.createObjectURL(blob);
      if (lastUrlRef.current) {
        URL.revokeObjectURL(lastUrlRef.current);
      }
      lastUrlRef.current = url;
      setPdfUrl(url);
    } catch (e) {
      if (e instanceof ApiRequestError) {
        if (e.status === 429) {
          setError(
            "Zu viele Vorschauen in der letzten Stunde. Bitte gleich erneut versuchen."
          );
        } else {
          setError(e.message || "Vorschau konnte nicht geladen werden.");
        }
      } else {
        setError("Unbekannter Fehler beim Laden der Vorschau.");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  // Erstaufruf
  useEffect(() => {
    void loadPreview();
    return () => {
      if (lastUrlRef.current) {
        URL.revokeObjectURL(lastUrlRef.current);
        lastUrlRef.current = null;
      }
    };
  }, [loadPreview]);

  // Auto-Refresh nach MappenEditor-Reorder.
  useEffect(() => {
    const handler = () => {
      void loadPreview();
    };
    window.addEventListener("mappe:reorder", handler);
    return () => {
      window.removeEventListener("mappe:reorder", handler);
    };
  }, [loadPreview]);

  return (
    <div className="mx-auto max-w-7xl space-y-4">
      <PageHeader
        title="Mappe — Live-Vorschau"
        description="Sortier- und Inhalts-Änderungen der Prüfungsmappe sofort als zusammengefügtes PDF prüfen."
      />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Linke Spalte: MappenEditor-Slot. Solange noch nicht gemerged,
            sehen wir hier einen Hinweis-Platzhalter. */}
        <div className="rounded-lg border border-gray-200 bg-white p-4">
          <h2 className="text-base font-semibold text-gray-900">Mappen-Editor</h2>
          <p className="mt-2 text-sm text-gray-600">
            Reorder-Aktionen aktualisieren rechts automatisch die PDF-Vorschau
            (Window-Event <code>mappe:reorder</code>).
          </p>
        </div>

        {/* Rechte Spalte: Live-PDF-Vorschau */}
        <div className="rounded-lg border border-gray-200 bg-white">
          <div className="flex items-center justify-between gap-2 border-b border-gray-200 p-3">
            <h2 className="text-base font-semibold text-gray-900">PDF-Vorschau</h2>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => void loadPreview()}
              disabled={loading}
            >
              {loading ? "Lädt…" : "Aktualisieren"}
            </Button>
          </div>

          {error && (
            <div className="p-3">
              <Alert tone="error">{error}</Alert>
            </div>
          )}

          <div className="relative" style={{ height: "calc(100vh - 280px)", minHeight: 480 }}>
            {loading && !pdfUrl && (
              <div className="absolute inset-0 flex items-center justify-center">
                <Spinner />
              </div>
            )}
            {pdfUrl && (
              <iframe
                title="Prüfungsmappe — Vorschau"
                src={pdfUrl}
                className="h-full w-full"
              />
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
