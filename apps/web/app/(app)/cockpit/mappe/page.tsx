"use client";

/**
 * /cockpit/mappe — Live-Editor + PDF-Vorschau der Pruefungsmappe.
 *
 * Layout
 * ------
 *   - Top-Bar:  Titel + manueller Refresh-Button.
 *   - Links (60% Desktop, 100% Mobile):
 *       Tab-Switch zwischen "Editor" (Items + Custom-Sections, Drag&Drop,
 *       Pin/Hide) und "Snapshots" (Liste + Erstellen/Download/Loeschen).
 *   - Rechts (40% Desktop, 100% Mobile):
 *       Live-PDF-Iframe der Mappe — lauscht auf `mappe:reorder` und
 *       refresht sich automatisch nach jeder Aenderung.
 *
 * Auto-Refresh
 * ------------
 *   Der MappenEditor feuert `window.dispatchEvent(new CustomEvent("mappe:reorder"))`
 *   nach jeder Drag-Drop-, Save-, Delete- und Create-Aktion. Diese Seite
 *   horcht darauf und laedt das Blob neu, ohne F5.
 *
 * Tenant
 * ------
 *   Backend liest `org_id` aus der Session (ctx.org_id) — kein Query-
 *   Parameter, der manipuliert werden koennte. Wir reichen lediglich
 *   Cookies durch (apiBlob -> credentials: "include").
 */

import { useCallback, useEffect, useRef, useState } from "react";

import { apiBlob, ApiRequestError } from "@/lib/api";
import { Alert, Button, PageHeader, Spinner } from "@/components/ui";
import { MappenEditor } from "@/components/documents/MappenEditor";
import { MappenSnapshotsPanel } from "@/components/cockpit/MappenSnapshotsPanel";

const PREVIEW_PATH = "/api/mappe/preview-pdf";

type LeftTab = "editor" | "snapshots";

export default function CockpitMappePage() {
  const [pdfUrl, setPdfUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<LeftTab>("editor");
  // Object-URLs muessen wir nach dem Wechsel explizit freigeben, sonst leakt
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
            "Zu viele Vorschauen in der letzten Stunde. Bitte gleich erneut versuchen.",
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

  // Auto-Refresh nach MappenEditor-Aenderung.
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
        title="Mappe — Editor & Live-Vorschau"
        description="Reihenfolge per Drag&Drop aendern, Custom-Sections pflegen, Snapshots ziehen — die PDF-Vorschau aktualisiert sich automatisch."
      />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-5">
        {/* Linke Spalte: Editor + Snapshots (Tab-Switch) — 60% auf Desktop */}
        <div className="rounded-lg border border-gray-200 bg-white lg:col-span-3">
          <div
            role="tablist"
            aria-label="Mappen-Werkzeuge"
            className="flex items-center gap-2 border-b border-gray-200 p-3"
          >
            <button
              role="tab"
              aria-selected={activeTab === "editor"}
              type="button"
              onClick={() => setActiveTab("editor")}
              className={
                activeTab === "editor"
                  ? "rounded-md bg-gray-900 px-3 py-1.5 text-sm font-medium text-white"
                  : "rounded-md px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-100"
              }
            >
              Editor
            </button>
            <button
              role="tab"
              aria-selected={activeTab === "snapshots"}
              type="button"
              onClick={() => setActiveTab("snapshots")}
              className={
                activeTab === "snapshots"
                  ? "rounded-md bg-gray-900 px-3 py-1.5 text-sm font-medium text-white"
                  : "rounded-md px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-100"
              }
            >
              Snapshots
            </button>
          </div>

          <div className="p-3">
            {activeTab === "editor" ? <MappenEditor /> : <MappenSnapshotsPanel />}
          </div>
        </div>

        {/* Rechte Spalte: Live-PDF-Vorschau — 40% auf Desktop */}
        <div className="rounded-lg border border-gray-200 bg-white lg:col-span-2">
          <div className="flex items-center justify-between gap-2 border-b border-gray-200 p-3">
            <h2 className="text-base font-semibold text-gray-900">PDF-Vorschau</h2>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => void loadPreview()}
              disabled={loading}
            >
              {loading ? "Laedt…" : "Aktualisieren"}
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
                title="Pruefungsmappe — Vorschau"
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
