"use client";

/**
 * /dokumente/[id] — Dokument-Detailseite mit Inline-PDF-Preview
 *
 * Fix für #48: Route existiert jetzt; generierte Dokumente werden inline als
 * Seiten-PNGs angezeigt (über /api/documents/{id}/preview/{page}).
 * Hochgeladene Dokumente (kein generator_template_id) erhalten nur Metadaten +
 * Download-Button, da der Preview-Endpoint nur für generierte Docs gilt.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { apiFetch, apiBlob, ApiRequestError } from "@/lib/api";
import { friendlyError } from "@/lib/errors";
import type { Document, Org } from "@/lib/types";
import { Button, Alert, Spinner } from "@/components/ui";
import { DocTypeBadge } from "@/components/documents/DocTypeBadge";
import { DocStatusBadge } from "@/components/documents/DocStatusBadge";
import { QbBadge } from "@/components/documents/QbBadge";
import { ExpiryBadge } from "@/components/documents/ExpiryBadge";

interface PreviewMeta {
  page_count: number;
}

function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  try {
    return new Intl.DateTimeFormat("de-DE", { dateStyle: "medium" }).format(new Date(iso));
  } catch {
    return iso;
  }
}

/** Farbiges Dateityp-Icon (Kürzel + Farbe) aus content_type/Dateiendung. */
function fileTypeChip(filename: string, contentType: string): { label: string; cls: string } {
  const ext = filename.split(".").pop()?.toLowerCase() ?? "";
  const ct = (contentType ?? "").toLowerCase();
  if (ext === "pdf" || ct.includes("pdf")) return { label: "PDF", cls: "bg-[#d04437]" };
  if (ext === "docx" || ext === "doc" || ct.includes("word")) return { label: "DOC", cls: "bg-petrol-600" };
  if (ext === "xlsx" || ext === "xls" || ct.includes("sheet") || ct.includes("excel")) return { label: "XLS", cls: "bg-ampel-gruen" };
  if (["png", "jpg", "jpeg", "gif", "webp"].includes(ext) || ct.startsWith("image/")) return { label: "IMG", cls: "bg-cta" };
  return { label: ext ? ext.slice(0, 3).toUpperCase() : "DOC", cls: "bg-gray-400" };
}

function formatBytes(bytes: number): string {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function DokumentDetailPage() {
  const params = useParams();
  const router = useRouter();
  const docId = params?.id as string;

  const [doc, setDoc] = useState<Document | null>(null);
  const [org, setOrg] = useState<Org | null>(null);
  const [docLoading, setDocLoading] = useState(true);
  const [docError, setDocError] = useState<string | null>(null);

  // Preview state (only for generated docs)
  const [metaLoading, setMetaLoading] = useState(false);
  const [metaError, setMetaError] = useState<string | null>(null);
  const [pageCount, setPageCount] = useState<number>(0);
  const [pages, setPages] = useState<(string | null | false)[]>([]);
  const [activePage, setActivePage] = useState<number>(0);
  const objectUrlsRef = useRef<string[]>([]);

  // Download state
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  // ── Load document ─────────────────────────────────────────────────────────

  useEffect(() => {
    if (!docId) return;
    setDocLoading(true);
    setDocError(null);
    Promise.all([
      apiFetch<Document>(`/api/documents/${docId}`),
      apiFetch<Org>("/api/org").catch(() => null),
    ])
      .then(([d, o]) => {
        setDoc(d);
        setOrg(o);
      })
      .catch((err) => {
        setDocError(friendlyError(err, "Dokument konnte nicht geladen werden."));
      })
      .finally(() => setDocLoading(false));
  }, [docId]);

  // ── Load preview pages (only for generated docs) ─────────────────────────

  const loadPage = useCallback(
    async (index: number) => {
      try {
        const { blob } = await apiBlob(`/api/documents/${docId}/preview/${index}`);
        const url = URL.createObjectURL(blob);
        objectUrlsRef.current.push(url);
        setPages((prev) => {
          const next = [...prev];
          next[index] = url;
          return next;
        });
      } catch {
        setPages((prev) => {
          const next = [...prev];
          next[index] = false;
          return next;
        });
      }
    },
    [docId]
  );

  useEffect(() => {
    if (!doc || !doc.is_generated) return;

    setMetaLoading(true);
    setMetaError(null);
    apiFetch<PreviewMeta>(`/api/documents/${docId}/preview`)
      .then((data) => {
        setPageCount(data.page_count);
        setPages(Array(data.page_count).fill(null));
        setActivePage(0);
      })
      .catch((err) => {
        setMetaError(friendlyError(err, "Vorschau konnte nicht geladen werden."));
      })
      .finally(() => setMetaLoading(false));
  }, [doc, docId]);

  useEffect(() => {
    if (pageCount === 0) return;
    for (let i = 0; i < pageCount; i++) {
      loadPage(i);
    }
  }, [pageCount, loadPage]);

  // Revoke object URLs on unmount
  useEffect(() => {
    const urls = objectUrlsRef.current;
    return () => {
      for (const url of urls) URL.revokeObjectURL(url);
    };
  }, []);

  // ── Download ──────────────────────────────────────────────────────────────

  async function handleDownload() {
    if (!doc) return;
    setDownloading(true);
    setDownloadError(null);
    try {
      const { blob, filename } = await apiBlob(`/api/documents/${docId}/download`);
      const url = URL.createObjectURL(blob);
      const a = window.document.createElement("a");
      a.href = url;
      a.download = filename || `${doc.title}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setDownloadError(
        err instanceof ApiRequestError ? err.detail : "Download fehlgeschlagen."
      );
    } finally {
      setDownloading(false);
    }
  }

  // ── Demo detection ────────────────────────────────────────────────────────

  const isDemo =
    org !== null &&
    (typeof org.is_demo === "boolean"
      ? org.is_demo
      : org.trial_active === true);

  // ── Render ────────────────────────────────────────────────────────────────

  if (docLoading) {
    return (
      <div className="flex items-center justify-center h-64 text-petrol-600">
        <Spinner size={32} />
      </div>
    );
  }

  if (docError) {
    return (
      <div className="max-w-3xl mx-auto space-y-4">
        <div className="flex items-center gap-2 text-sm text-gray-500">
          <Link href="/dokumente" className="hover:underline text-petrol-700">
            Prüfungsmappe
          </Link>
          <span>/</span>
          <span>Dokument</span>
        </div>
        <Alert tone="error">{docError}</Alert>
        <Button variant="secondary" onClick={() => router.push("/dokumente")}>
          Zurück zur Mappe
        </Button>
      </div>
    );
  }

  if (!doc) return null;

  const isGenerated = doc.is_generated === true;
  const ftype = fileTypeChip(doc.original_filename, doc.content_type);

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* ── Breadcrumb ─────────────────────────────────────────────────── */}
      <div className="flex items-center gap-2 text-sm text-gray-500">
        <Link href="/dokumente" className="hover:underline text-petrol-700">
          Prüfungsmappe
        </Link>
        <span>/</span>
        <span className="truncate text-gray-700">{doc.title}</span>
      </div>

      {/* ── Demo banner ────────────────────────────────────────────────── */}
      {isDemo && isGenerated && (
        <Alert tone="warning" title="Demo-Vorschau">
          Wasserzeichen eingebrannt — kein Download. Word- und kopierbare PDF-Dateien stehen nach
          Freischaltung des Vollzugangs zur Verfügung.
        </Alert>
      )}

      {/* ── Metadaten-Karte (Icon + Titel + Badges + Detailgrid + Aktionen) ── */}
      <div className="bg-white rounded-2xl border border-gray-200 shadow-sm p-6">
        <div className="flex flex-col md:flex-row gap-6">
          {/* Dateityp-Icon */}
          <span
            className={`flex-shrink-0 grid place-items-center w-[60px] h-[74px] rounded-lg text-xs font-bold text-white shadow-md ${ftype.cls}`}
            aria-hidden
          >
            {ftype.label}
          </span>

          {/* Haupt: Titel + Badges + Detailgrid */}
          <div className="flex-1 min-w-0">
            <h1 className="text-2xl font-bold text-petrol-900 mb-3 break-words">{doc.title}</h1>
            <div className="flex flex-wrap items-center gap-2 mb-4">
              <DocTypeBadge docType={doc.doc_type} />
              {doc.qb_key && <QbBadge qbKey={doc.qb_key} />}
              <DocStatusBadge status={doc.status} version={doc.version} />
              {doc.valid_until && <ExpiryBadge validUntil={doc.valid_until} />}
            </div>
            <dl className="grid grid-cols-2 sm:grid-cols-4 gap-x-6 gap-y-3 border-t border-gray-100 pt-4 text-sm">
              <div>
                <dt className="text-[11px] text-gray-400 uppercase tracking-wide font-semibold">Typ</dt>
                <dd className="mt-0.5"><DocTypeBadge docType={doc.doc_type} /></dd>
              </div>
              <div>
                <dt className="text-[11px] text-gray-400 uppercase tracking-wide font-semibold">Erstellt</dt>
                <dd className="mt-0.5 text-gray-700 font-medium">{formatDate(doc.created_at)}</dd>
              </div>
              <div>
                <dt className="text-[11px] text-gray-400 uppercase tracking-wide font-semibold">Gültig bis</dt>
                <dd className="mt-0.5 text-gray-700 font-medium">
                  {doc.valid_until ? formatDate(doc.valid_until) : "—"}
                </dd>
              </div>
              {doc.size_bytes != null && (
                <div>
                  <dt className="text-[11px] text-gray-400 uppercase tracking-wide font-semibold">Dateigröße</dt>
                  <dd className="mt-0.5 text-gray-700 font-medium">
                    {formatBytes(doc.size_bytes)}
                    {isGenerated && pageCount > 0 && ` · ${pageCount} ${pageCount === 1 ? "Seite" : "Seiten"}`}
                  </dd>
                </div>
              )}
            </dl>
          </div>

          {/* Aktionen-Spalte */}
          <div className="flex flex-row md:flex-col gap-2 flex-shrink-0">
            <Button
              onClick={handleDownload}
              loading={downloading}
              leftIcon={
                !downloading ? (
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                  </svg>
                ) : undefined
              }
            >
              {downloading ? "Wird geladen …" : "Herunterladen"}
            </Button>
            <Button variant="secondary" onClick={() => router.push("/dokumente")}>
              Zurück zur Mappe
            </Button>
          </div>
        </div>
        {downloadError && (
          <div className="mt-3">
            <Alert tone="error">{downloadError}</Alert>
          </div>
        )}
      </div>

      {/* ── Inline-Vorschau (nur generierte Dokumente) ─────────────────── */}
      {isGenerated && (
        <div className="space-y-4">
          <div className="flex items-center gap-3">
            <h2 className="text-sm font-semibold text-gray-700">Vorschau</h2>
            {pageCount > 0 && (
              <span className="ml-auto text-xs text-gray-400 tabular-nums">
                Seite {activePage + 1} von {pageCount}
              </span>
            )}
          </div>

          {metaLoading && (
            <div className="flex items-center justify-center h-40 text-petrol-600">
              <Spinner size={28} />
            </div>
          )}

          {metaError && (
            <Alert tone="error">{metaError}</Alert>
          )}

          {!metaLoading && !metaError && pageCount === 0 && (
            <p className="text-sm text-gray-400">Keine Vorschau verfügbar.</p>
          )}

          {/* Thumbnail-Streifen links + große aktive Seite rechts */}
          {!metaLoading && !metaError && pages.length > 0 && (
            <div className="grid grid-cols-[88px_1fr] gap-5 items-start sm:grid-cols-[120px_1fr]">
              {/* Thumbnail-Streifen */}
              <div className="flex flex-col gap-2.5 max-h-[640px] overflow-y-auto pr-1">
                {pages.map((pageUrl, idx) => {
                  const isActive = idx === activePage;
                  return (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => setActivePage(idx)}
                      aria-label={`Zu Seite ${idx + 1} springen`}
                      aria-current={isActive}
                      className={`relative w-full overflow-hidden rounded-lg border-2 bg-white transition-all ${
                        isActive
                          ? "border-cta ring-2 ring-cta/25"
                          : "border-gray-200 hover:border-cta"
                      }`}
                      style={{ aspectRatio: "1 / 1.414" }}
                    >
                      {pageUrl === null ? (
                        <div className="flex h-full items-center justify-center bg-gray-50">
                          <Spinner size={16} />
                        </div>
                      ) : pageUrl === false ? (
                        <div className="flex h-full items-center justify-center bg-gray-50 text-[10px] text-gray-400 px-1 text-center">
                          n. v.
                        </div>
                      ) : (
                        <img
                          src={pageUrl}
                          alt=""
                          draggable={false}
                          onContextMenu={(e) => e.preventDefault()}
                          className="h-full w-full object-cover object-top"
                          style={{ userSelect: "none", WebkitUserSelect: "none" }}
                        />
                      )}
                      <span
                        className={`absolute inset-x-0 bottom-0 py-0.5 text-center text-[10px] font-bold ${
                          isActive ? "bg-cta text-white" : "bg-white/85 text-gray-500"
                        }`}
                      >
                        {isActive ? `Seite ${idx + 1}` : idx + 1}
                      </span>
                    </button>
                  );
                })}
              </div>

              {/* Große aktive Seite + Navigation */}
              <div className="flex flex-col items-center rounded-2xl border border-gray-200 bg-[#e9edf2] p-5 sm:p-7">
                <div className="mb-4 flex items-center justify-center gap-4 self-stretch">
                  <button
                    type="button"
                    onClick={() => setActivePage((p) => Math.max(0, p - 1))}
                    disabled={activePage <= 0}
                    aria-label="Vorherige Seite"
                    className="grid h-9 w-9 place-items-center rounded-lg border border-gray-200 bg-white text-petrol-700 disabled:opacity-40 hover:border-cta transition-colors"
                  >
                    ‹
                  </button>
                  <span className="text-sm font-semibold text-gray-700 tabular-nums">
                    Seite {activePage + 1} von {pageCount}
                  </span>
                  <button
                    type="button"
                    onClick={() => setActivePage((p) => Math.min(pageCount - 1, p + 1))}
                    disabled={activePage >= pageCount - 1}
                    aria-label="Nächste Seite"
                    className="grid h-9 w-9 place-items-center rounded-lg border border-gray-200 bg-white text-petrol-700 disabled:opacity-40 hover:border-cta transition-colors"
                  >
                    ›
                  </button>
                </div>

                <div
                  className="w-full max-w-[520px] overflow-hidden rounded-md bg-white shadow-xl"
                  style={{ aspectRatio: "1 / 1.414" }}
                  aria-label={`Seite ${activePage + 1} von ${pageCount}`}
                >
                  {pages[activePage] === null ? (
                    <div className="flex h-full items-center justify-center">
                      <Spinner size={28} />
                    </div>
                  ) : pages[activePage] === false ? (
                    <div className="flex h-full items-center justify-center px-6 text-center text-sm text-gray-400">
                      Seite {activePage + 1} konnte nicht geladen werden.
                    </div>
                  ) : (
                    <img
                      src={pages[activePage] as string}
                      alt={`Seite ${activePage + 1} von ${pageCount} – ${doc.title}`}
                      draggable={false}
                      onContextMenu={(e) => e.preventDefault()}
                      className="block h-full w-full object-contain"
                      style={{ userSelect: "none", WebkitUserSelect: "none" }}
                    />
                  )}
                </div>

                <p className="mt-4 text-center text-xs text-gray-400">
                  {pageCount} {pageCount === 1 ? "Seite" : "Seiten"} · Thumbnails links, große Ansicht hier (Wasserzeichen im Demo-Modus).
                </p>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ── Kein Inline-Preview für hochgeladene Dokumente ─────────────── */}
      {!isGenerated && (
        <div className="bg-gray-50 rounded-xl border border-gray-200 p-5 text-sm text-gray-500">
          Für hochgeladene Dokumente steht keine Inline-Vorschau zur Verfügung. Nutzen Sie den
          Download-Button, um das Dokument zu öffnen.
        </div>
      )}
    </div>
  );
}
