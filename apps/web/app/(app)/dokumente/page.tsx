"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { apiFetch, apiBlob, ApiRequestError } from "@/lib/api";
import type { Document, Org, MappeCoverage, MappeSlotsResponse, MappeSlot, GeneratorTemplate, GeneratorTemplateVariant } from "@/lib/types";
import { DocRow } from "@/components/documents/DocRow";
import { GeneratorPanel } from "@/components/documents/GeneratorPanel";
import { CoverageHeader } from "@/components/documents/CoverageHeader";
import { SlotMatrix } from "@/components/documents/SlotMatrix";
import { BatchUpload } from "@/components/documents/BatchUpload";
import { MappeShareCard } from "@/components/documents/MappeShareCard";
import { DOC_TYPE_OPTIONS, QB_OPTIONS } from "@/components/documents/constants";
import { PageHeader, Button, Alert, Spinner, EmptyState, Card, controlClass, Toast } from "@/components/ui";
import type { ToastState } from "@/components/ui";
import { EmailVerifyBanner } from "@/components/ui/EmailVerifyBanner";
import { useAuth } from "@/lib/auth-context";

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
 */
function resolveIsDemo(org: Org | null): boolean {
  if (!org) return false;
  if (typeof org.is_demo === "boolean") return org.is_demo;
  if (typeof org.trial_active === "boolean") return org.trial_active;
  return false;
}

// ─── Slot-Ableitungen für die Coverage-Listen ─────────────────────────────────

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

type TabKey = "mappe" | "alle";

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function DokumentePage() {
  const { user } = useAuth();
  const [tab, setTab] = useState<TabKey>("mappe");

  // Org (für Demo-Erkennung)
  const [org, setOrg] = useState<Org | null>(null);
  const [orgLoading, setOrgLoading] = useState(true);

  // Mappen-Soll: Coverage + Slots
  const [coverage, setCoverage] = useState<MappeCoverage | null>(null);
  const [slots, setSlots] = useState<MappeSlot[]>([]);
  const [mappeLoading, setMappeLoading] = useState(true);
  const [mappeError, setMappeError] = useState<string | null>(null);

  // Flache Dokumentliste
  const [docs, setDocs] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  // Dual-Use-Varianten je Generator-Vorlage (template_id -> variants[])
  const [variantsByTemplate, setVariantsByTemplate] = useState<Record<string, GeneratorTemplateVariant[]>>({});

  // List filters
  const [filterQb, setFilterQb] = useState("");
  const [filterDocType, setFilterDocType] = useState("");
  const [filterExpiring, setFilterExpiring] = useState(false);

  // ZIP download
  const [zipping, setZipping] = useState(false);
  const [zipError, setZipError] = useState<string | null>(null);
  const [pdfing, setPdfing] = useState(false);
  const [zipQbFilter, setZipQbFilter] = useState<Set<string>>(new Set());

  // Download-Fortschritts-Toast (Issue #236). Mappe-ZIP/PDF kann 30 s+ dauern;
  // ohne sichtbaren Progress klicken Inhaber:innen mehrfach. Wir zeigen einen
  // einzigen Toast mit Elapsed-Timer und tauschen ihn am Ende gegen
  // success/error aus.
  const [downloadToast, setDownloadToast] = useState<ToastState | null>(null);

  // Ziel-Slot für „Lücke anspringen" (öffnet den Akkordeon-Bereich + scrollt)
  const [focusSlot, setFocusSlot] = useState<string | null>(null);

  // ── Batch-Upload (Altbestand) — aufklappbare Card + Page-weite Zusammenfassung
  // Default offen=null → wird nach erstem Coverage-Load anhand der Heuristik
  // gesetzt (auto-collapse bei 0 % oder 100 %, offen bei < 30 %).
  const [batchOpen, setBatchOpen] = useState<boolean | null>(null);
  const [batchUserToggled, setBatchUserToggled] = useState(false);
  const [batchSummary, setBatchSummary] = useState<{
    created: number;
    total: number;
    unassigned: number;
  } | null>(null);
  // ── State-Persist: hochgezogene Files-Liste lebt im Parent, damit die
  // Auswahl Tab-Wechsel (Card auf/zu, Subnavigation) überlebt.
  const [batchFiles, setBatchFiles] = useState<File[]>([]);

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
      setMappeError(err instanceof ApiRequestError ? err.detail : "Mappen-Übersicht konnte nicht geladen werden.");
    } finally {
      setMappeLoading(false);
    }
  }, []);

  useEffect(() => {
    loadMappe();
  }, [loadMappe]);

  // ── Load documents (flache Liste) ─────────────────────────────────────────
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

  // ── ZIP download ──────────────────────────────────────────────────────────
  async function handleZipDownload() {
    setZipping(true);
    setZipError(null);
    // Progress-Toast einblenden — apiBlob hat (Stand QPR-MVP) kein onProgress,
    // daher reicht Elapsed-Timer; Schätzung 30 s aus Beobachtungs-Daten.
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
      const detail = err instanceof ApiRequestError ? err.detail : "ZIP-Download fehlgeschlagen.";
      setZipError(detail);
      setDownloadToast({ tone: "error", title: "ZIP-Download fehlgeschlagen", detail });
    } finally {
      setZipping(false);
    }
  }

  // ── Gesamtmappe als ein PDF ────────────────────────────────────────────────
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
      const detail = err instanceof ApiRequestError ? err.detail : "PDF-Download fehlgeschlagen.";
      setZipError(detail);
      setDownloadToast({ tone: "error", title: "PDF-Download fehlgeschlagen", detail });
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

  // ── Handlers from child rows ────────────────────────────────────────────────
  function handleDocUpdated(updated: Document) {
    setDocs((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
    loadMappe();
  }

  function handleDocDeleted(id: number) {
    setDocs((prev) => prev.filter((d) => d.id !== id));
    loadMappe();
  }

  function jumpToSlot(slotKey: string) {
    setTab("mappe");
    // SlotMatrix öffnet den passenden Bereich und scrollt hin (Akkordeon).
    setFocusSlot(null);
    requestAnimationFrame(() => setFocusSlot(slotKey));
  }

  const missing = useMemo(() => deriveMissing(slots), [slots]);
  const inProgress = useMemo(() => deriveInProgress(slots), [slots]);
  const isDemo = resolveIsDemo(org);

  // Auto-Collapse-Heuristik für die Batch-Card:
  //  • < 30 % Mappen-Coverage → Onboarding-Fall mit Altbestand → aufgeklappt
  //  • 0 % (komplett leer) oder 100 % (vollständig) → eingeklappt
  //  • sonst eingeklappt (User kann manuell öffnen)
  // Sobald der Nutzer manuell toggled, respektieren wir die Entscheidung.
  useEffect(() => {
    if (batchUserToggled) return;
    if (!coverage) return;
    const pct = coverage.overall.coverage_percent;
    if (pct === 0 || pct >= 100) {
      setBatchOpen(false);
    } else if (pct < 30) {
      setBatchOpen(true);
    } else {
      setBatchOpen(false);
    }
  }, [coverage, batchUserToggled]);

  function handleBatchResult(res: { created: number; total: number; results: Array<{ ok: boolean; slot_key?: string | null }> }) {
    const created = res.created;
    const unassigned = res.results.filter((r) => r.ok && !r.slot_key).length;
    setBatchSummary({ created, total: res.total, unassigned });
  }

  function jumpToUnassigned() {
    setTab("alle");
    // Filter zurücksetzen, damit alle (auch ungeordnete) Dokumente sichtbar sind.
    setFilterQb("");
    setFilterDocType("");
    setFilterExpiring(false);
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* ── Page header ──────────────────────────────────────────────────────── */}
      <PageHeader
        title="Prüfungsmappe"
        description="Schließen Sie Lücken in Ihrer Mappen-Soll-Struktur: Laden Sie Nachweise direkt beim passenden Eintrag hoch oder erzeugen Sie Entwürfe. So ist die Zuordnung automatisch korrekt."
      />

      {/* ── E-Mail-Verifikation (sanftes Gate fürs Hochladen echter Daten) ───── */}
      {user && user.verified_email === false && (
        <EmailVerifyBanner verified={false} email={user.email} />
      )}

      {/* ── Demo-Hinweis-Banner ───────────────────────────────────────────────── */}
      {!orgLoading && isDemo && (
        <Alert tone="warning" title="Testphase">
          Generierte Vorlagen werden als wasserzeichengeschützte PDFs angezeigt und sind nicht
          kopierbar. Word-Dateien und kopierbare PDFs stehen nach Freischaltung Ihres Vollzugangs zur
          Verfügung.
        </Alert>
      )}

      {/* ── Coverage-Header ───────────────────────────────────────────────────── */}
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

      {/* ── Onboarding-Card „Erste Schritte" ─────────────────────────────────────
          Wird nur eingeblendet, wenn die Mappe noch komplett leer ist
          (0 % Coverage UND keine Dokumente). Verschwindet, sobald ≥1 Dokument
          existiert oder die Coverage > 0 ist. Ergänzt — ersetzt nicht — den
          bestehenden Empty-State der Dokument-Tabelle. */}
      {!mappeLoading &&
        !loading &&
        coverage !== null &&
        coverage.overall.coverage_percent === 0 &&
        docs.length === 0 && (
          <OnboardingCard
            onShowGenerator={() => {
              // GeneratorPanel ist eingewickelt in `#generator-panel` — wir
              // scrollen dort hin; das Akkordeon selbst öffnet der Nutzer per
              // Klick auf den prominenten CTA-Block.
              const el = window.document.getElementById("generator-panel");
              if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
            }}
            onShowBatchUpload={() => {
              setTab("mappe");
              setBatchUserToggled(true);
              setBatchOpen(true);
              requestAnimationFrame(() => {
                const el = window.document.getElementById("batch-upload-card");
                if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
              });
            }}
          />
        )}

      {/* ── Generator panel ───────────────────────────────────────────────────── */}
      <div id="generator-panel">
        <GeneratorPanel onGenerated={refetchAll} isDemo={isDemo} org={org} openCount={missing.length} />
      </div>

      {/* ── Tabs ──────────────────────────────────────────────────────────────── */}
      <div className="border-b border-gray-200 flex gap-6">
        <button
          onClick={() => setTab("mappe")}
          className={`pb-2 text-sm font-medium border-b-2 transition-colors ${
            tab === "mappe"
              ? "border-petrol-700 text-petrol-700"
              : "border-transparent text-gray-500 hover:text-gray-700"
          }`}
        >
          Mappen-Soll
        </button>
        <button
          onClick={() => setTab("alle")}
          data-coach="dokumente-tab-alle"
          className={`pb-2 text-sm font-medium border-b-2 transition-colors ${
            tab === "alle"
              ? "border-petrol-700 text-petrol-700"
              : "border-transparent text-gray-500 hover:text-gray-700"
          }`}
        >
          Alle Dokumente {docs.length > 0 && <span className="text-gray-400">({docs.length})</span>}
        </button>
      </div>

      {/* ── Tab: Mappen-Soll (Primäransicht) ──────────────────────────────────── */}
      {tab === "mappe" && (
        <div className="space-y-6">
          {/* Bestandsdokumente importieren (Batch-Upload, aufklappbar) */}
          <Card id="batch-upload-card">
            <button
              type="button"
              onClick={() => {
                setBatchUserToggled(true);
                setBatchOpen((prev) => !prev);
              }}
              className="w-full flex items-start gap-3 px-5 py-4 text-left hover:bg-gray-50 rounded-t-xl transition-colors"
              aria-expanded={batchOpen ?? false}
              aria-controls="batch-upload-body"
              data-testid="batch-upload-toggle"
            >
              <svg
                className={`w-5 h-5 text-petrol-700 mt-0.5 flex-shrink-0 transition-transform ${
                  batchOpen ? "rotate-90" : ""
                }`}
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
              >
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
              </svg>
              <div className="flex-1 min-w-0">
                <h3 className="text-base font-semibold text-petrol-800">
                  Bestandsdokumente importieren
                </h3>
                <p className="text-sm text-gray-600 mt-0.5">
                  Sie haben schon QM-Dokumente? Laden Sie mehrere Dateien gleichzeitig hoch —
                  ZIP-Dateien werden automatisch entpackt. QPR-2026 ordnet sie automatisch dem
                  passenden QB zu (Sie können nachbessern).
                </p>
              </div>
            </button>

            {batchSummary && (
              <div className="px-5 pb-3">
                <Alert tone={batchSummary.unassigned > 0 ? "warning" : "success"}>
                  <div className="flex flex-wrap items-center gap-3">
                    <span className="flex-1">
                      {batchSummary.created} von {batchSummary.total} Dokument
                      {batchSummary.total !== 1 ? "en" : ""} zugeordnet
                      {batchSummary.unassigned > 0
                        ? `, ${batchSummary.unassigned} manuelles Review nötig`
                        : ""}
                      .
                    </span>
                    {batchSummary.unassigned > 0 && (
                      <button
                        type="button"
                        onClick={jumpToUnassigned}
                        className="text-sm font-medium text-petrol-700 underline hover:no-underline"
                        data-testid="jump-to-unassigned"
                      >
                        Zu den ungeordneten Dokumenten
                      </button>
                    )}
                  </div>
                </Alert>
              </div>
            )}

            {batchOpen && (
              <div id="batch-upload-body" className="px-5 pb-5">
                <BatchUpload
                  onUploaded={refetchAll}
                  onBatchResult={handleBatchResult}
                  files={batchFiles}
                  onFilesChange={setBatchFiles}
                />
              </div>
            )}
          </Card>

          <Alert tone="info">
            Eigene Dokumente laden Sie direkt beim passenden Eintrag hoch
            (Button „Hochladen" je Eintrag) — dadurch wird die Zuordnung zur
            Prüfungsmappe automatisch korrekt.
          </Alert>

          {mappeLoading && slots.length === 0 ? (
            <div className="flex items-center justify-center h-40 text-cta">
              <Spinner size={32} />
            </div>
          ) : (
            <SlotMatrix slots={slots} onChanged={refetchAll} focusSlot={focusSlot} />
          )}
        </div>
      )}

      {/* ── Tab: Alle Dokumente (flache Liste + ZIP) ──────────────────────────── */}
      {tab === "alle" && (
        <div className="space-y-6">
          {/* MD-Versand (1-Klick-Share, nur Inhaber sieht inhaltlich Daten) */}
          {user?.role === "inhaber" && <MappeShareCard />}

          {/* ZIP download card */}
          <div className="bg-white rounded-xl border border-petrol-700/20 shadow-sm p-5">
            <div className="flex flex-col sm:flex-row sm:items-center gap-4">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <svg className="w-5 h-5 text-petrol-700" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                  <h2 className="text-base font-semibold text-petrol-800">Prüfungsmappe herunterladen</h2>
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
                  <p className="text-xs text-gray-400 mt-2">Kein QB-Filter aktiv — alle Dokumente werden einbezogen.</p>
                )}
              </div>
              <div className="flex-shrink-0 flex flex-col gap-2">
                <Button
                  size="lg"
                  onClick={handleZipDownload}
                  loading={zipping}
                  leftIcon={
                    !zipping ? (
                      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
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
                      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                      </svg>
                    ) : undefined
                  }
                >
                  {pdfing ? "Erstelle PDF …" : "Gesamtmappe als PDF (druckbar)"}
                </Button>
              </div>
            </div>
            {zipError && (
              <div className="mt-3"><Alert tone="error">{zipError}</Alert></div>
            )}
          </div>

          {/* Filters */}
          <Card className="p-4">
            <div className="flex flex-wrap items-center gap-3">
              <span className="text-sm font-medium text-gray-600">Filter:</span>

              <select
                value={filterQb}
                onChange={(e) => setFilterQb(e.target.value)}
                className={`${controlClass} w-auto min-w-[120px] py-1.5`}
              >
                <option value="">Alle QB</option>
                {QB_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>

              <select
                value={filterDocType}
                onChange={(e) => setFilterDocType(e.target.value)}
                className={`${controlClass} w-auto min-w-[160px] py-1.5`}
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
                  className="rounded border-gray-300 text-petrol-700 focus:ring-cta"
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
          </Card>

          {/* Document table */}
          {loadError ? (
            <Alert tone="error">{loadError}</Alert>
          ) : loading ? (
            <div className="flex items-center justify-center h-40 text-cta">
              <Spinner size={32} />
            </div>
          ) : docs.length === 0 ? (
            <EmptyState
              icon={
                <svg className="w-12 h-12" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                </svg>
              }
              title={
                filterQb || filterDocType || filterExpiring
                  ? "Keine Dokumente für diesen Filter gefunden"
                  : "Noch keine Dokumente vorhanden"
              }
              description={
                filterQb || filterDocType || filterExpiring
                  ? "Passen Sie die Filter an oder setzen Sie sie zurück."
                  : "Laden Sie jetzt das erste Dokument hoch oder erzeugen Sie einen Entwurf."
              }
            />
          ) : (
            <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-gray-100 bg-gray-50">
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">Dokument</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">Typ</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">QB</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">Status</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">Gültig bis</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">Hochgeladen</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">Aktionen</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {docs.map((doc) => (
                      <DocRow
                        key={doc.id}
                        doc={doc}
                        org={org}
                        variantsByTemplate={variantsByTemplate}
                        onUpdated={handleDocUpdated}
                        onDeleted={handleDocDeleted}
                        onWorkflowChanged={refetchAll}
                      />
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Download-Fortschritts-Toast (Issue #236) — global pro Seite, da
          ZIP- und PDF-Download nicht parallel ausgelöst werden. */}
      <Toast toast={downloadToast} onDismiss={() => setDownloadToast(null)} />
    </div>
  );
}

// ─── OnboardingCard ───────────────────────────────────────────────────────────
//
// Proaktive „Erste Schritte"-Card für den Onboarding-Fall (leere Mappe, 0
// Dokumente). Zeigt drei klar getrennte Wege, mit denen der Nutzer sofort
// produktiv werden kann, statt vor einer leeren Tabelle zu stehen.
//
// Die Card wird vom Eltern-Page-Component nur bedingt eingeblendet (siehe
// dort) und blendet sich automatisch aus, sobald die ersten Dokumente
// vorhanden sind. Sie ersetzt nicht den bestehenden Tabellen-Empty-State.

interface OnboardingCardProps {
  onShowGenerator: () => void;
  onShowBatchUpload: () => void;
}

function OnboardingCard({ onShowGenerator, onShowBatchUpload }: OnboardingCardProps) {
  return (
    <Card
      className="border-petrol-700/30 shadow-md"
      data-testid="dokumente-onboarding-card"
    >
      <div className="px-6 pt-6 pb-2">
        <h2 className="text-xl font-bold text-petrol-800">
          Willkommen — so füllen Sie Ihre Prüfungsmappe
        </h2>
        <p className="text-sm text-gray-600 mt-1 max-w-[68ch]">
          Ihre Mappe ist noch leer. Wählen Sie einen der drei Wege — Sie können
          später jederzeit ergänzen oder kombinieren.
        </p>
      </div>

      <div className="grid gap-4 px-6 pb-6 pt-4 sm:grid-cols-3">
        {/* Weg 1: Vorlage erzeugen */}
        <div className="flex flex-col rounded-xl border border-gray-200 bg-gray-50/60 p-4">
          <div className="w-10 h-10 rounded-xl bg-petrol-700/10 flex items-center justify-center mb-3">
            <svg
              className="w-5 h-5 text-petrol-700"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={1.8}
              strokeLinecap="round"
              aria-hidden="true"
            >
              <path d="M12 3l1.9 4.6L18.5 9l-4.6 1.4L12 15l-1.9-4.6L5.5 9l4.6-1.4L12 3z" />
            </svg>
          </div>
          <h3 className="text-sm font-semibold text-petrol-800">
            Vorlage erzeugen
          </h3>
          <p className="text-xs text-gray-600 mt-1 flex-1">
            QPR-konforme Entwürfe mit Ihren Stammdaten — ideal, wenn Sie bei
            null anfangen.
          </p>
          <Button
            variant="primary"
            size="sm"
            className="mt-3 self-start"
            onClick={onShowGenerator}
            data-testid="onboarding-cta-generator"
          >
            Vorlage erzeugen
          </Button>
        </div>

        {/* Weg 2: Bestandsdokument hochladen */}
        <div className="flex flex-col rounded-xl border border-gray-200 bg-gray-50/60 p-4">
          <div className="w-10 h-10 rounded-xl bg-petrol-700/10 flex items-center justify-center mb-3">
            <svg
              className="w-5 h-5 text-petrol-700"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={1.8}
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1" />
              <path d="M12 4v12m0-12l-4 4m4-4l4 4" />
            </svg>
          </div>
          <h3 className="text-sm font-semibold text-petrol-800">
            Bestandsdokument hochladen
          </h3>
          <p className="text-xs text-gray-600 mt-1 flex-1">
            Mehrere QM-Dokumente gleichzeitig hochladen — ZIP-Dateien werden
            automatisch entpackt. QPR-2026 ordnet automatisch zu.
          </p>
          <Button
            variant="secondary"
            size="sm"
            className="mt-3 self-start"
            onClick={onShowBatchUpload}
            data-testid="onboarding-cta-batch-upload"
          >
            Hochladen starten
          </Button>
        </div>

        {/* Weg 3: Diagnose starten */}
        <div className="flex flex-col rounded-xl border border-gray-200 bg-gray-50/60 p-4">
          <div className="w-10 h-10 rounded-xl bg-petrol-700/10 flex items-center justify-center mb-3">
            <svg
              className="w-5 h-5 text-petrol-700"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={1.8}
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M9 11l3 3L22 4" />
              <path d="M21 12v7a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2h11" />
            </svg>
          </div>
          <h3 className="text-sm font-semibold text-petrol-800">
            Diagnose starten
          </h3>
          <p className="text-xs text-gray-600 mt-1 flex-1">
            Sehen Sie sich erst an, was Ihre Einrichtung konkret braucht — der
            Readiness-Check führt Sie durch alle Lücken.
          </p>
          <Link
            href="/readiness"
            className="mt-3 inline-flex items-center justify-center self-start rounded-lg border border-petrol-700 px-3 py-1.5 text-sm font-medium text-petrol-700 transition-colors hover:bg-petrol-700 hover:text-white"
            data-testid="onboarding-cta-readiness"
          >
            Zur Diagnose
          </Link>
        </div>
      </div>
    </Card>
  );
}
