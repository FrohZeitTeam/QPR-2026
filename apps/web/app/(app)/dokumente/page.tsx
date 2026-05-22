"use client";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, apiBlob, ApiRequestError } from "@/lib/api";
import type { Document, Org } from "@/lib/types";
import { DocRow } from "@/components/documents/DocRow";
import { UploadForm } from "@/components/documents/UploadForm";
import { GeneratorPanel } from "@/components/documents/GeneratorPanel";
import { DOC_TYPE_OPTIONS, QB_OPTIONS } from "@/components/documents/constants";

// ─── QB filter chips for the ZIP download ────────────────────────────────────

const QB_ALL_OPTIONS = [
  { value: "QB1", label: "QB 1" },
  { value: "QB2", label: "QB 2" },
  { value: "QB3", label: "QB 3" },
  { value: "QB4", label: "QB 4" },
  { value: "QB5", label: "QB 5" },
];

/**
 * Ableitung des Demo-Status: bevorzuge org.is_demo, fallback auf trial_active.
 * Ist org nicht geladen, nehmen wir kein Demo an (defensiv).
 */
function resolveIsDemo(org: Org | null): boolean {
  if (!org) return false;
  if (typeof org.is_demo === "boolean") return org.is_demo;
  if (typeof org.trial_active === "boolean") return org.trial_active;
  return false;
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function DokumentePage() {
  const [docs, setDocs] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  // Org (für Demo-Erkennung)
  const [org, setOrg] = useState<Org | null>(null);
  const [orgLoading, setOrgLoading] = useState(true);

  // List filters
  const [filterQb, setFilterQb] = useState("");
  const [filterDocType, setFilterDocType] = useState("");
  const [filterExpiring, setFilterExpiring] = useState(false);

  // ZIP download
  const [zipping, setZipping] = useState(false);
  const [zipError, setZipError] = useState<string | null>(null);
  const [zipQbFilter, setZipQbFilter] = useState<Set<string>>(new Set());

  // Upload panel toggle
  const [showUpload, setShowUpload] = useState(false);

  // ── Load org (für Demo-Status) ──────────────────────────────────────────────

  useEffect(() => {
    setOrgLoading(true);
    apiFetch<Org>("/api/org")
      .then((data) => setOrg(data))
      .catch(() => {
        // Defensiv: falls /api/org fehlt oder Fehler → kein Demo
        setOrg(null);
      })
      .finally(() => setOrgLoading(false));
  }, []);

  // ── Load documents ──────────────────────────────────────────────────────────

  const loadDocs = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const params = new URLSearchParams();
      if (filterQb) params.set("qb_key", filterQb);
      if (filterDocType) params.set("doc_type", filterDocType);
      if (filterExpiring) params.set("expiring", "true");
      const query = params.toString() ? `?${params.toString()}` : "";
      const data = await apiFetch<Document[]>(`/api/documents${query}`);
      setDocs(data);
    } catch (err) {
      setLoadError(err instanceof ApiRequestError ? err.detail : "Fehler beim Laden der Dokumente.");
    } finally {
      setLoading(false);
    }
  }, [filterQb, filterDocType, filterExpiring]);

  useEffect(() => {
    loadDocs();
  }, [loadDocs]);

  // ── ZIP download ────────────────────────────────────────────────────────────

  async function handleZipDownload() {
    setZipping(true);
    setZipError(null);
    try {
      const qb_filter = zipQbFilter.size > 0 ? Array.from(zipQbFilter) : null;
      const { blob, filename } = await apiBlob("/api/documents/mappe.zip", {
        method: "POST",
        body: JSON.stringify({ qb_filter }),
        headers: { "Content-Type": "application/json" },
      });
      const url = URL.createObjectURL(blob);
      const a = window.document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setZipError(err instanceof ApiRequestError ? err.detail : "ZIP-Download fehlgeschlagen.");
    } finally {
      setZipping(false);
    }
  }

  function toggleZipQb(qb: string) {
    setZipQbFilter((prev) => {
      const next = new Set(prev);
      if (next.has(qb)) next.delete(qb);
      else next.add(qb);
      return next;
    });
  }

  // ── Handlers from child rows ────────────────────────────────────────────────

  function handleDocUpdated(updated: Document) {
    setDocs((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
  }

  function handleDocDeleted(id: number) {
    setDocs((prev) => prev.filter((d) => d.id !== id));
  }

  function handleUploaded(doc: Document) {
    setDocs((prev) => [doc, ...prev]);
    setShowUpload(false);
  }

  // ── Expiry quick-check ──────────────────────────────────────────────────────

  function isExpiringSoon(doc: Document): boolean {
    if (!doc.valid_until) return false;
    const today = new Date();
    const exp = new Date(doc.valid_until);
    const diff = (exp.getTime() - today.getTime()) / (1000 * 60 * 60 * 24);
    return diff <= 90;
  }

  const expiringSoonCount = docs.filter(isExpiringSoon).length;
  const isDemo = resolveIsDemo(org);

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* ── Page header ──────────────────────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-start gap-4">
        <div className="flex-1">
          <h1 className="text-2xl font-bold text-gray-900">Prüfungsmappe</h1>
          <p className="text-sm text-gray-500 mt-1">
            Verwalten Sie hier alle prüfungsrelevanten Dokumente, strukturiert nach Qualitätsbereichen.
            Laden Sie jederzeit eine vollständige Prüfungsmappe als ZIP-Archiv herunter.
          </p>
        </div>
        <div className="flex flex-shrink-0 gap-2">
          <button
            onClick={() => setShowUpload((v) => !v)}
            className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-[#1A5276] rounded-lg hover:bg-[#2E86C1] transition-colors"
            aria-expanded={showUpload}
          >
            {showUpload ? (
              <>
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                </svg>
                Schließen
              </>
            ) : (
              <>
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
                </svg>
                Dokument hochladen
              </>
            )}
          </button>
        </div>
      </div>

      {/* ── Demo-Hinweis-Banner ───────────────────────────────────────────────── */}
      {!orgLoading && isDemo && (
        <div
          role="note"
          aria-live="polite"
          className="flex items-start gap-3 bg-amber-50 border border-amber-200 rounded-lg px-4 py-3 text-sm text-amber-800"
        >
          <svg
            className="w-5 h-5 text-amber-500 flex-shrink-0 mt-0.5"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={1.5}
            aria-hidden="true"
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <span>
            <strong>Demo-Modus:</strong> Generierte Vorlagen werden als wasserzeichengeschützte PDFs angezeigt und sind nicht kopierbar.{" "}
            Word-Dateien und kopierbare PDFs stehen nach Freischaltung Ihres Zugangs zur Verfügung.
          </span>
        </div>
      )}

      {/* ── Expiry warning banner ─────────────────────────────────────────────── */}
      {expiringSoonCount > 0 && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg px-4 py-3 flex items-center gap-3 text-sm text-yellow-800">
          <svg className="w-5 h-5 text-yellow-500 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <span>
            <strong>{expiringSoonCount}</strong> {expiringSoonCount === 1 ? "Dokument läuft" : "Dokumente laufen"} in den nächsten 90 Tagen ab oder {expiringSoonCount === 1 ? "ist bereits abgelaufen" : "sind bereits abgelaufen"}.
          </span>
          <button
            onClick={() => setFilterExpiring(true)}
            className="ml-auto text-xs underline hover:no-underline"
          >
            Anzeigen
          </button>
        </div>
      )}

      {/* ── Upload form ───────────────────────────────────────────────────────── */}
      {showUpload && (
        <UploadForm onUploaded={handleUploaded} />
      )}

      {/* ── Generator panel ───────────────────────────────────────────────────── */}
      <GeneratorPanel onGenerated={loadDocs} isDemo={isDemo} />

      {/* ── ZIP download card ─────────────────────────────────────────────────── */}
      <div className="bg-white rounded-xl border border-[#1A5276]/20 p-5">
        <div className="flex flex-col sm:flex-row sm:items-center gap-4">
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-1">
              <svg className="w-5 h-5 text-[#1A5276]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <h2 className="text-base font-semibold text-[#1A5276]">Prüfungsmappe herunterladen</h2>
            </div>
            <p className="text-sm text-gray-500">
              Alle Dokumente als strukturiertes ZIP-Archiv für den MD-Prüfer exportieren.
              Optional nur bestimmte Qualitätsbereiche einbeziehen.
            </p>
            <div className="flex flex-wrap gap-2 mt-3">
              {QB_ALL_OPTIONS.map((qb) => (
                <button
                  key={qb.value}
                  type="button"
                  onClick={() => toggleZipQb(qb.value)}
                  className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors ${
                    zipQbFilter.has(qb.value)
                      ? "bg-[#1A5276] text-white border-[#1A5276]"
                      : "bg-white text-gray-600 border-gray-300 hover:border-[#2E86C1]"
                  }`}
                >
                  {qb.label}
                </button>
              ))}
              {zipQbFilter.size > 0 && (
                <button
                  type="button"
                  onClick={() => setZipQbFilter(new Set())}
                  className="px-3 py-1 rounded-full text-xs font-medium border border-gray-200 text-gray-500 hover:bg-gray-50 transition-colors"
                >
                  Filter aufheben
                </button>
              )}
            </div>
            {zipQbFilter.size === 0 && (
              <p className="text-xs text-gray-400 mt-2">Kein QB-Filter aktiv — alle Dokumente werden einbezogen.</p>
            )}
          </div>
          <div className="flex-shrink-0">
            <button
              onClick={handleZipDownload}
              disabled={zipping}
              className="flex items-center gap-2 px-5 py-2.5 text-sm font-medium text-white bg-[#1A5276] rounded-lg hover:bg-[#2E86C1] disabled:opacity-60 transition-colors"
            >
              {zipping ? (
                <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
              ) : (
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                </svg>
              )}
              {zipping ? "Erstelle ZIP …" : "ZIP herunterladen"}
            </button>
          </div>
        </div>
        {zipError && (
          <div className="mt-3 bg-red-50 border border-red-200 rounded-lg p-3 text-red-700 text-sm">
            {zipError}
          </div>
        )}
      </div>

      {/* ── Filters ───────────────────────────────────────────────────────────── */}
      <div className="bg-white rounded-xl border border-gray-200 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-sm font-medium text-gray-600">Filter:</span>

          <select
            value={filterQb}
            onChange={(e) => setFilterQb(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] bg-white min-w-[120px]"
          >
            <option value="">Alle QB</option>
            {QB_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>

          <select
            value={filterDocType}
            onChange={(e) => setFilterDocType(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] bg-white min-w-[160px]"
          >
            <option value="">Alle Typen</option>
            {DOC_TYPE_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>

          <label className="flex items-center gap-2 text-sm text-gray-700 cursor-pointer">
            <input
              type="checkbox"
              checked={filterExpiring}
              onChange={(e) => setFilterExpiring(e.target.checked)}
              className="rounded border-gray-300 text-[#1A5276] focus:ring-[#2E86C1]"
            />
            Nur bald ablaufende
          </label>

          {(filterQb || filterDocType || filterExpiring) && (
            <button
              onClick={() => { setFilterQb(""); setFilterDocType(""); setFilterExpiring(false); }}
              className="text-xs text-gray-500 underline hover:no-underline"
            >
              Filter zurücksetzen
            </button>
          )}

          <span className="ml-auto text-xs text-gray-400">
            {loading ? "Lädt …" : `${docs.length} Dokument${docs.length !== 1 ? "e" : ""}`}
          </span>
        </div>
      </div>

      {/* ── Document table ────────────────────────────────────────────────────── */}
      {loadError ? (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-red-700 text-sm">
          {loadError}
        </div>
      ) : loading ? (
        <div className="flex items-center justify-center h-40">
          <div className="w-8 h-8 border-4 border-[#2E86C1] border-t-transparent rounded-full animate-spin" />
        </div>
      ) : docs.length === 0 ? (
        <div className="bg-white rounded-xl border border-gray-200 p-12 text-center">
          <svg className="w-12 h-12 text-gray-200 mx-auto mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
          </svg>
          <p className="text-gray-500 text-sm">
            {filterQb || filterDocType || filterExpiring
              ? "Keine Dokumente für diesen Filter gefunden."
              : "Noch keine Dokumente vorhanden. Laden Sie jetzt das erste Dokument hoch."}
          </p>
          {!showUpload && (
            <button
              onClick={() => setShowUpload(true)}
              className="mt-4 px-4 py-2 text-sm font-medium text-[#1A5276] border border-[#1A5276] rounded-lg hover:bg-[#eaf0f6] transition-colors"
            >
              Erstes Dokument hochladen
            </button>
          )}
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-100 bg-gray-50">
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Dokument
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Typ
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    QB
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Gültig bis
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Hochgeladen
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Aktionen
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {docs.map((doc) => (
                  <DocRow
                    key={doc.id}
                    doc={doc}
                    org={org}
                    onUpdated={handleDocUpdated}
                    onDeleted={handleDocDeleted}
                  />
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
