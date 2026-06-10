"use client";

/**
 * /dokumente — Redesign mit 4-Tab-Layout.
 *
 * Tabs (siehe DokumenteTabBar):
 *   - atlas:      Atlas-Vorlagen (read-only, aus apps/backend/atlas/templates)
 *   - generated:  Generierte Dokumente (Phase-1-4 QPR-Pfad — bestehende Behavior)
 *   - uploads:    Eigene Uploads (Batch-Upload + Org-Files)
 *   - drafts:     Drafts im Editor (document_template_drafts-Tabelle)
 *
 * Cross-Tab-Concerns (Mappen-Coverage, Slot-Matrix, ZIP/PDF-Download)
 * bleiben oberhalb der Tabs sichtbar, damit Inhaber:innen die Mappe weiterhin
 * jederzeit prüfen und exportieren können.
 *
 * Bestehende Generator-Page-Logik: NICHT verändert.
 *   - GeneratorPanel + DocRow + BatchUpload + CoverageHeader + SlotMatrix
 *     werden weiterhin verwendet, nur über andere Container.
 *   - /api/documents, /api/templates, /api/mappe/*, /api/cockpit/atlas/*
 *     werden mit identischen Signaturen aufgerufen.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import { apiFetch, apiBlob, ApiRequestError } from "@/lib/api";
import type {
  Document,
  Org,
  MappeCoverage,
  MappeSlotsResponse,
  MappeSlot,
  GeneratorTemplate,
  GeneratorTemplateVariant,
} from "@/lib/types";
import { CoverageHeader } from "@/components/documents/CoverageHeader";
import { SlotMatrix } from "@/components/documents/SlotMatrix";
import { MappeShareCard } from "@/components/documents/MappeShareCard";
import { PageHeader, Button, Alert, Spinner, Card, Toast } from "@/components/ui";
import type { ToastState } from "@/components/ui";
import { EmailVerifyBanner } from "@/components/ui/EmailVerifyBanner";
import { StammdatenBanner } from "@/components/ui/StammdatenBanner";
import { useAuth } from "@/lib/auth-context";
import {
  DokumenteTabBar,
  type DokumenteTabKey,
  type DokumenteTabBarCounts,
} from "@/components/dokumente/DokumenteTabBar";
import { AtlasTemplatesPanel } from "@/components/dokumente/AtlasTemplatesPanel";
import { GeneratedDocumentsPanel } from "@/components/dokumente/GeneratedDocumentsPanel";
import { CustomUploadsPanel } from "@/components/dokumente/CustomUploadsPanel";
import { DraftsPanel } from "@/components/dokumente/DraftsPanel";

// ─── QB filter chips for the ZIP download ────────────────────────────────────

const QB_ALL_OPTIONS = [
  { value: "QB1", label: "QB 1" },
  { value: "QB2", label: "QB 2" },
  { value: "QB3", label: "QB 3" },
  { value: "QB4", label: "QB 4" },
  { value: "QB5", label: "QB 5" },
];

/** Ableitung des Demo-Status: bevorzuge org.is_demo, fallback auf trial_active. */
function resolveIsDemo(org: Org | null): boolean {
  if (!org) return false;
  if (typeof org.is_demo === "boolean") return org.is_demo;
  if (typeof org.trial_active === "boolean") return org.trial_active;
  return false;
}

function deriveMissing(slots: MappeSlot[]) {
  return slots
    .filter((s) => s.required && s.status === "leer")
    .map((s) => ({ slot_key: s.slot_key, qb_key: s.qb_key, title: s.title }));
}

function deriveInProgress(slots: MappeSlot[]) {
  return slots
    .filter((s) => s.status === "entwurf" || s.status === "eigendokument")
    .map((s) => ({ slot_key: s.slot_key, qb_key: s.qb_key, title: s.title }));
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function DokumentePage() {
  const { user } = useAuth();
  const [tab, setTab] = useState<DokumenteTabKey>("generated");

  // Deep-Link-Support (?tab=atlas|generated|uploads|drafts) — genutzt von den
  // Templates-Tab-CTAs der Pflicht-Detail-View (A7). Bewusst ohne
  // useSearchParams (Suspense-Pflicht im App-Router); Effect laeuft nur clientseitig.
  useEffect(() => {
    const t = new URLSearchParams(window.location.search).get("tab");
    if (t === "atlas" || t === "generated" || t === "uploads" || t === "drafts") {
      setTab(t);
    }
  }, []);
  const [filter, setFilter] = useState("");

  // Org (für Demo-Erkennung)
  const [org, setOrg] = useState<Org | null>(null);
  const [orgLoading, setOrgLoading] = useState(true);

  // Mappen-Soll: Coverage + Slots (Cross-Tab-Header bleibt sichtbar)
  const [coverage, setCoverage] = useState<MappeCoverage | null>(null);
  const [slots, setSlots] = useState<MappeSlot[]>([]);
  const [mappeLoading, setMappeLoading] = useState(true);
  const [mappeError, setMappeError] = useState<string | null>(null);

  // Flache Dokumentliste — versorgt sowohl "Generierte" als auch "Uploads"-Tab
  const [docs, setDocs] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  // Dual-Use-Varianten je Generator-Vorlage (template_id -> variants[])
  const [variantsByTemplate, setVariantsByTemplate] = useState<
    Record<string, GeneratorTemplateVariant[]>
  >({});

  // Counter pro Tab — Panels melden ihre Anzahl an die TabBar zurück.
  const [atlasCount, setAtlasCount] = useState<number | null>(null);
  const [draftsCount, setDraftsCount] = useState<number | null>(null);

  // ZIP/PDF-Download (Mappen-Export — Cross-Tab)
  const [zipping, setZipping] = useState(false);
  const [pdfing, setPdfing] = useState(false);
  const [zipError, setZipError] = useState<string | null>(null);
  const [zipQbFilter, setZipQbFilter] = useState<Set<string>>(new Set());
  const [downloadToast, setDownloadToast] = useState<ToastState | null>(null);

  // Slot-Matrix-Anker für "Lücke anspringen"
  const [focusSlot, setFocusSlot] = useState<string | null>(null);

  // ── Load org ─────────────────────────────────────────────────────────────
  useEffect(() => {
    setOrgLoading(true);
    apiFetch<Org>("/api/org")
      .then((data) => setOrg(data))
      .catch(() => setOrg(null))
      .finally(() => setOrgLoading(false));
  }, []);

  // ── Load Mappen-Soll (Coverage + Slots) ──────────────────────────────────
  const loadMappe = useCallback(async () => {
    setMappeLoading(true);
    setMappeError(null);
    try {
      const [cov, slotsRes] = await Promise.all([
        apiFetch<MappeCoverage>("/api/mappe/coverage"),
        apiFetch<MappeSlotsResponse>("/api/mappe/slots"),
      ]);
      setCoverage(cov);
      setSlots(slotsRes.slots);
    } catch (err) {
      setMappeError(
        err instanceof ApiRequestError
          ? err.detail
          : "Mappen-Übersicht konnte nicht geladen werden.",
      );
    } finally {
      setMappeLoading(false);
    }
  }, []);

  useEffect(() => {
    loadMappe();
  }, [loadMappe]);

  // ── Load documents (flache Liste, alle — Filter geschieht clientseitig) ─
  const loadDocs = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const data = await apiFetch<Document[]>("/api/documents");
      setDocs(data);
    } catch (err) {
      setLoadError(
        err instanceof ApiRequestError
          ? err.detail
          : "Fehler beim Laden der Dokumente.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDocs();
  }, [loadDocs]);

  // ── Load Generator-Vorlagen (einmalig) für die Varianten-Map ──────────────
  useEffect(() => {
    apiFetch<GeneratorTemplate[]>("/api/generator/templates")
      .then((templates) => {
        const map: Record<string, GeneratorTemplateVariant[]> = {};
        for (const tpl of templates) {
          if (tpl.variants && tpl.variants.length > 0) {
            map[tpl.id] = tpl.variants;
          }
        }
        setVariantsByTemplate(map);
      })
      .catch(() => setVariantsByTemplate({}));
  }, []);

  /** Nach jeder Mutation: Mappe + Dokumentliste neu laden. */
  const refetchAll = useCallback(() => {
    loadMappe();
    loadDocs();
  }, [loadMappe, loadDocs]);

  // ── Mappen-ZIP-Download ───────────────────────────────────────────────────
  async function handleZipDownload() {
    setZipping(true);
    setZipError(null);
    setDownloadToast({
      tone: "progress",
      title: "Mappe wird erstellt …",
      startedAt: typeof performance !== "undefined" ? performance.now() : Date.now(),
      estimatedSeconds: 30,
    });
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
      setDownloadToast({ tone: "success", title: "Mappe heruntergeladen" });
    } catch (err) {
      const detail =
        err instanceof ApiRequestError ? err.detail : "ZIP-Download fehlgeschlagen.";
      setZipError(detail);
      setDownloadToast({
        tone: "error",
        title: "ZIP-Download fehlgeschlagen",
        detail,
      });
    } finally {
      setZipping(false);
    }
  }

  // ── Gesamtmappe als ein PDF ───────────────────────────────────────────────
  async function handlePdfDownload() {
    setPdfing(true);
    setZipError(null);
    setDownloadToast({
      tone: "progress",
      title: "Mappe wird erstellt …",
      startedAt: typeof performance !== "undefined" ? performance.now() : Date.now(),
      estimatedSeconds: 30,
    });
    try {
      const qb_filter = zipQbFilter.size > 0 ? Array.from(zipQbFilter) : null;
      const { blob, filename } = await apiBlob("/api/documents/mappe.pdf", {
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
      setDownloadToast({ tone: "success", title: "Mappe heruntergeladen" });
    } catch (err) {
      const detail =
        err instanceof ApiRequestError ? err.detail : "PDF-Download fehlgeschlagen.";
      setZipError(detail);
      setDownloadToast({
        tone: "error",
        title: "PDF-Download fehlgeschlagen",
        detail,
      });
    } finally {
      setPdfing(false);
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

  function handleDocUpdated(updated: Document) {
    setDocs((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
    loadMappe();
  }

  function handleDocDeleted(id: number) {
    setDocs((prev) => prev.filter((d) => d.id !== id));
    loadMappe();
  }

  function jumpToSlot(slotKey: string) {
    setFocusSlot(null);
    requestAnimationFrame(() => setFocusSlot(slotKey));
  }

  const missing = useMemo(() => deriveMissing(slots), [slots]);
  const inProgress = useMemo(() => deriveInProgress(slots), [slots]);
  const isDemo = resolveIsDemo(org);

  // Counter — abgeleitet aus dem geladenen State.
  const generatedCount = useMemo(
    () => docs.filter((d) => d.is_generated === true).length,
    [docs],
  );
  const uploadsCount = useMemo(
    () => docs.filter((d) => d.is_generated !== true).length,
    [docs],
  );

  const counts: DokumenteTabBarCounts = {
    atlas: atlasCount,
    generated: loading ? null : generatedCount,
    uploads: loading ? null : uploadsCount,
    drafts: draftsCount,
  };

  function formatCounter(): string {
    const parts: string[] = [];
    parts.push(`${atlasCount ?? "…"} Atlas-Vorlagen`);
    parts.push(`${loading ? "…" : generatedCount} Generierte`);
    parts.push(`${loading ? "…" : uploadsCount} Uploads`);
    parts.push(`${draftsCount ?? "…"} Drafts`);
    return parts.join(" · ");
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <PageHeader
        title="Dokumente"
        description="Atlas-Vorlagen, generierte Dokumente, eigene Uploads und Drafts — alles an einer Stelle, klar getrennt nach Quelle."
      />

      {user && user.verified_email === false && (
        <EmailVerifyBanner verified={false} email={user.email} />
      )}

      {!orgLoading && <StammdatenBanner org={org} />}

      {!orgLoading && isDemo && (
        <Alert tone="warning" title="Testphase">
          Generierte Vorlagen werden als wasserzeichengeschützte PDFs angezeigt und sind
          nicht kopierbar. Word-Dateien und kopierbare PDFs stehen nach Freischaltung
          Ihres Vollzugangs zur Verfügung.
        </Alert>
      )}

      {/* ── Coverage-Header (Cross-Tab — bleibt sichtbar) ───────────────────── */}
      {mappeError ? (
        <Alert tone="error">
          <div className="flex flex-wrap items-center gap-3">
            <span className="flex-1">{mappeError}</span>
            <Button variant="secondary" size="sm" onClick={loadMappe}>
              Erneut versuchen
            </Button>
          </div>
        </Alert>
      ) : mappeLoading && !coverage ? (
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-8 flex items-center justify-center text-cta">
          <Spinner size={32} />
        </div>
      ) : coverage ? (
        <CoverageHeader
          coverage={coverage}
          missing={missing}
          inProgress={inProgress}
          onJumpToSlot={jumpToSlot}
        />
      ) : null}

      {/* ── Top-Bar: Counter + Suche + Schnellaktionen ──────────────────────── */}
      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="text-xs text-gray-500 flex-shrink-0">{formatCounter()}</div>

          <input
            type="search"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Filter nach Pflicht-ID, Dateiname …"
            className="flex-1 min-w-[200px] rounded-lg border border-gray-300 px-3 py-1.5 text-sm focus:border-cta focus:outline-none focus:ring-1 focus:ring-cta"
            data-testid="dokumente-filter"
          />

          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              variant="secondary"
              onClick={() => {
                setTab("generated");
                requestAnimationFrame(() => {
                  const el = window.document.getElementById("generator-panel");
                  if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
                });
              }}
              data-testid="quick-new-template"
            >
              Neue Vorlage erstellen
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => setTab("atlas")}
              data-testid="quick-atlas-as-base"
            >
              Atlas-Template als Basis
            </Button>
          </div>
        </div>
      </Card>

      {/* ── Slot-Matrix (Mappen-Soll) — Cross-Tab-Editor, immer erreichbar ──── */}
      {slots.length > 0 && (
        <details className="bg-white rounded-xl border border-gray-200 shadow-sm">
          <summary className="cursor-pointer px-5 py-4 text-sm font-semibold text-petrol-800 hover:bg-gray-50 rounded-t-xl">
            Mappen-Soll-Struktur ({slots.length} Einträge — zum Bearbeiten ausklappen)
          </summary>
          <div className="px-5 pb-5">
            <Alert tone="info">
              Eigene Dokumente laden Sie direkt beim passenden Eintrag hoch (Button
              „Hochladen" je Eintrag) — die Zuordnung zur Prüfungsmappe ist dann
              automatisch korrekt.
            </Alert>
            <div className="mt-3">
              <SlotMatrix slots={slots} onChanged={refetchAll} focusSlot={focusSlot} />
            </div>
          </div>
        </details>
      )}

      {/* ── Tabs ────────────────────────────────────────────────────────────── */}
      <DokumenteTabBar active={tab} onChange={setTab} counts={counts} />

      {tab === "atlas" && (
        <AtlasTemplatesPanel filter={filter} onCountChange={setAtlasCount} />
      )}

      {tab === "generated" && (
        <GeneratedDocumentsPanel
          docs={docs}
          loading={loading}
          loadError={loadError}
          filter={filter}
          org={org}
          isDemo={isDemo}
          openCount={missing.length}
          variantsByTemplate={variantsByTemplate}
          onGenerated={refetchAll}
          onDocUpdated={handleDocUpdated}
          onDocDeleted={handleDocDeleted}
          onWorkflowChanged={refetchAll}
        />
      )}

      {tab === "uploads" && (
        <CustomUploadsPanel
          docs={docs}
          loading={loading}
          filter={filter}
          onUploaded={refetchAll}
        />
      )}

      {tab === "drafts" && (
        <DraftsPanel filter={filter} onCountChange={setDraftsCount} />
      )}

      {/* ── Mappen-Export (Cross-Tab — bleibt sichtbar) ─────────────────────── */}
      {user?.role === "inhaber" && <MappeShareCard />}

      <div className="bg-white rounded-xl border border-petrol-700/20 shadow-sm p-5">
        <div className="flex flex-col sm:flex-row sm:items-center gap-4">
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-1">
              <svg
                className="w-5 h-5 text-petrol-700"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={1.5}
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
              <h2 className="text-base font-semibold text-petrol-800">
                Prüfungsmappe herunterladen
              </h2>
            </div>
            <p className="text-sm text-gray-500">
              Alle Dokumente als strukturiertes ZIP-Archiv für den MD-Prüfer
              exportieren. Optional nur bestimmte Qualitätsbereiche einbeziehen.
            </p>
            <div className="flex flex-wrap gap-2 mt-3">
              {QB_ALL_OPTIONS.map((qb) => (
                <button
                  key={qb.value}
                  type="button"
                  onClick={() => toggleZipQb(qb.value)}
                  className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors ${
                    zipQbFilter.has(qb.value)
                      ? "bg-petrol-700 text-white border-petrol-700"
                      : "bg-white text-gray-600 border-gray-300 hover:border-cta"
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
              <p className="text-xs text-gray-400 mt-2">
                Kein QB-Filter aktiv — alle Dokumente werden einbezogen.
              </p>
            )}
          </div>
          <div className="flex-shrink-0 flex flex-col gap-2">
            <Button
              size="lg"
              onClick={handleZipDownload}
              loading={zipping}
              leftIcon={
                !zipping ? (
                  <svg
                    className="w-4 h-4"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                    strokeWidth={1.5}
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
                    />
                  </svg>
                ) : undefined
              }
            >
              {zipping ? "Erstelle ZIP …" : "ZIP herunterladen"}
            </Button>
            <Button
              size="lg"
              variant="secondary"
              onClick={handlePdfDownload}
              loading={pdfing}
              leftIcon={
                !pdfing ? (
                  <svg
                    className="w-4 h-4"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                    strokeWidth={1.5}
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                    />
                  </svg>
                ) : undefined
              }
            >
              {pdfing ? "Erstelle PDF …" : "Gesamtmappe als PDF (druckbar)"}
            </Button>
          </div>
        </div>
        {zipError && (
          <div className="mt-3">
            <Alert tone="error">{zipError}</Alert>
          </div>
        )}
      </div>

      <Toast toast={downloadToast} onDismiss={() => setDownloadToast(null)} />
    </div>
  );
}
