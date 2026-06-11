"use client";

/**
 * /cockpit/mappe — Hero-Bar + Editor/Snapshots-Tab + Live-PDF (Split 60/40).
 *
 * Layout (vom Mockup `cockpit-mappe.astro` 1:1 als React umgesetzt):
 *   1. MappeTopBar  — Titel, Fortschrittsring, Snapshot/Freeze/Export-Buttons.
 *   2. Split-View   — Links 60% (Editor/Snapshots Tab-Switch),
 *                     Rechts 40% (Live-PDF iframe).
 *
 * Auto-Refresh
 * ------------
 *   Der MappenEditor feuert `window.dispatchEvent(new CustomEvent("mappe:reorder"))`
 *   nach jeder Drag-Drop-, Save-, Delete- und Create-Aktion. Diese Seite
 *   horcht darauf und laedt das Blob neu, ohne F5.
 *
 * Snapshot-Count
 * --------------
 *   Wird einmal beim Mount gezogen + bei jedem Tab-Wechsel zurueck auf
 *   "snapshots" aktualisiert. Reicht voellig — kein Polling noetig.
 */

import { useCallback, useEffect, useRef, useState } from "react";

import { apiBlob, apiFetch, ApiRequestError, apiUrl } from "@/lib/api";
import { Alert, Button, Spinner } from "@/components/ui";
import { MappenEditor } from "@/components/documents/MappenEditor";
import { MappenSnapshotsPanel } from "@/components/cockpit/MappenSnapshotsPanel";
import { MappeTopBar } from "@/components/cockpit/MappeTopBar";
import { MappeTabBar, type MappeTab } from "@/components/cockpit/MappeTabBar";
import type { MappeCoverage } from "@/lib/types";

const PREVIEW_PATH = "/api/mappe/preview-pdf";

interface SnapshotResponse {
  id: number;
  created_at: string;
  created_by: number | null;
  label: string | null;
  size_bytes: number;
  item_count: number;
}

export default function CockpitMappePage() {
  const [pdfUrl, setPdfUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<MappeTab>("editor");
  const [snapshotCount, setSnapshotCount] = useState<number>(0);
  const [coverage, setCoverage] = useState<MappeCoverage | null>(null);
  const [topBarBusy, setTopBarBusy] = useState(false);
  const [topBarError, setTopBarError] = useState<string | null>(null);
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

  const loadSnapshotCount = useCallback(async () => {
    try {
      const list = await apiFetch<SnapshotResponse[]>("/api/mappe/snapshots");
      setSnapshotCount(list.length);
    } catch {
      // Stiller Fehler — Count ist nur fuer das Badge.
    }
  }, []);

  // Echte Slot-Coverage fuer den Fortschrittsring (war hartkodiert, R15-4 P0).
  const loadCoverage = useCallback(async () => {
    try {
      setCoverage(await apiFetch<MappeCoverage>("/api/mappe/coverage"));
    } catch {
      // Stiller Fehler — Ring zeigt dann 0 statt Fantasiewert.
    }
  }, []);

  // Erstaufruf
  useEffect(() => {
    void loadPreview();
    void loadSnapshotCount();
    void loadCoverage();
    return () => {
      if (lastUrlRef.current) {
        URL.revokeObjectURL(lastUrlRef.current);
        lastUrlRef.current = null;
      }
    };
  }, [loadPreview, loadSnapshotCount, loadCoverage]);

  // Auto-Refresh nach MappenEditor-Aenderung — PDF, Snapshot-Count, Coverage.
  useEffect(() => {
    const handler = () => {
      void loadPreview();
      void loadSnapshotCount();
      void loadCoverage();
    };
    window.addEventListener("mappe:reorder", handler);
    return () => {
      window.removeEventListener("mappe:reorder", handler);
    };
  }, [loadPreview, loadSnapshotCount, loadCoverage]);

  // Snapshot direkt via API anlegen — danach in Tab "snapshots" springen.
  const onSnapshotClick = useCallback(async () => {
    setTopBarBusy(true);
    setTopBarError(null);
    try {
      await apiFetch("/api/mappe/snapshot", {
        method: "POST",
        body: JSON.stringify({}),
      });
      await loadSnapshotCount();
      setActiveTab("snapshots");
    } catch (err) {
      const msg =
        err instanceof ApiRequestError ? err.message : "Snapshot fehlgeschlagen.";
      setTopBarError(msg || "Snapshot fehlgeschlagen.");
    } finally {
      setTopBarBusy(false);
    }
  }, [loadSnapshotCount]);

  // Freeze = Snapshot mit Label, dann zur Snapshot-Liste.
  const onFreezeClick = useCallback(async () => {
    if (!window.confirm("Aktuellen Stand vor MD-Prüfung einfrieren?")) return;
    setTopBarBusy(true);
    setTopBarError(null);
    try {
      const today = new Date().toLocaleDateString("de-DE");
      await apiFetch("/api/mappe/snapshot", {
        method: "POST",
        body: JSON.stringify({ label: `Stand ${today} vor MD-Prüfung` }),
      });
      await loadSnapshotCount();
      setActiveTab("snapshots");
    } catch (err) {
      const msg =
        err instanceof ApiRequestError ? err.message : "Freeze fehlgeschlagen.";
      setTopBarError(msg || "Freeze fehlgeschlagen.");
    } finally {
      setTopBarBusy(false);
    }
  }, [loadSnapshotCount]);

  // Export = neuer Tab mit dem PDF (zip-Endpoint kommt in Sprint 14).
  const onExportClick = useCallback(() => {
    window.open(apiUrl(PREVIEW_PATH), "_blank");
  }, []);

  return (
    <div className="mx-auto max-w-7xl space-y-4">
      {/* Top-Bar mit Fortschrittsring + Action-Buttons */}
      <MappeTopBar
        title="Prüfungsmappe"
        subtitle="Reihenfolge per Drag&Drop ändern · Live-PDF aktualisiert sich automatisch"
        progress={(coverage?.overall.coverage_percent ?? 0) / 100}
        itemsTotal={coverage?.overall.slots_required ?? 0}
        itemsDone={coverage?.overall.slots_fulfilled ?? 0}
        onSnapshot={() => void onSnapshotClick()}
        onFreeze={() => void onFreezeClick()}
        onExport={onExportClick}
        busy={topBarBusy}
      />

      {topBarError && <Alert tone="error">{topBarError}</Alert>}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-5">
        {/* Linke Spalte: Tab-Bar + Editor/Snapshots — 60% auf Desktop */}
        <div className="overflow-hidden rounded-xl border border-petrol-200 bg-white shadow-sm lg:col-span-3">
          <MappeTabBar
            active={activeTab}
            onChange={(t) => {
              setActiveTab(t);
              if (t === "snapshots") void loadSnapshotCount();
            }}
            snapshotCount={snapshotCount}
          />
          <div className="p-4">
            {activeTab === "editor" ? <MappenEditor /> : <MappenSnapshotsPanel />}
          </div>
        </div>

        {/* Rechte Spalte: Live-PDF-Vorschau — 40% auf Desktop, sticky */}
        <div className="overflow-hidden rounded-xl border border-petrol-200 bg-white shadow-sm lg:col-span-2 lg:sticky lg:top-4 lg:self-start">
          <div className="flex items-center justify-between gap-2 bg-petrol-700 px-4 py-2.5 text-white">
            <div className="flex items-center gap-2">
              <span aria-hidden="true">📄</span>
              <span className="text-sm font-semibold">Live-PDF-Vorschau</span>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => void loadPreview()}
              disabled={loading}
              className="!text-white hover:!bg-white/15"
              aria-label="Vorschau aktualisieren"
            >
              {loading ? "Lädt …" : "Aktualisieren"}
            </Button>
          </div>

          {error && (
            <div className="p-3">
              <Alert tone="error">{error}</Alert>
            </div>
          )}

          <div
            className="relative bg-gray-100"
            style={{ height: "calc(100vh - 280px)", minHeight: 480 }}
          >
            {loading && !pdfUrl && (
              <div className="absolute inset-0 flex items-center justify-center">
                <Spinner />
              </div>
            )}
            {!loading && !pdfUrl && !error && (
              <div className="absolute inset-0 flex items-center justify-center p-6 text-center text-sm text-gray-500">
                Vorschau konnte nicht angezeigt werden —{" "}
                <button
                  type="button"
                  onClick={() => void loadPreview()}
                  className="ml-1 font-semibold text-petrol-700 hover:underline"
                >
                  erneut versuchen
                </button>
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
          {/* Robuster Ausweg, falls das iframe (z. B. Browser-Policy) klemmt. */}
          <div className="border-t border-gray-100 bg-white px-4 py-2 text-right">
            <a
              href={apiUrl(PREVIEW_PATH)}
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs font-semibold text-petrol-700 hover:underline"
            >
              PDF in neuem Tab öffnen ↗
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}
