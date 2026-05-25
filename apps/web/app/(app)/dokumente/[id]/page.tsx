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
import { PageHeader, Button, Alert, Spinner, Badge } from "@/components/ui";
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

      {/* ── Page header ────────────────────────────────────────────────── */}
      <PageHeader
        title={doc.title}
        description={
          <div className="flex flex-wrap items-center gap-2 mt-1">
            <DocTypeBadge docType={doc.doc_type} />
            {doc.qb_key && <QbBadge qbKey={doc.qb_key} />}
            <DocStatusBadge status={doc.status} />
            {doc.valid_until && <ExpiryBadge validUntil={doc.valid_until} />}
          </div>
        }
        actions={
          <Button variant="secondary" onClick={() => router.push("/dokumente")}>
            Zurück
          </Button>
        }
      />

      {/* ── Demo banner ────────────────────────────────────────────────── */}
      {isDemo && isGenerated && (
        <Alert tone="warning" title="Demo-Vorschau">
          Wasserzeichen eingebrannt — kein Download. Word- und kopierbare PDF-Dateien stehen nach
          Freischaltung des Vollzugangs zur Verfügung.
        </Alert>
      )}

      {/* ── Metadaten ──────────────────────────────────────────────────── */}
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5">
        <h2 className="text-sm font-semibold text-gray-700 mb-3">Details</h2>
        <dl className="grid grid-cols-2 sm:grid-cols-3 gap-x-6 gap-y-3 text-sm">
          <div>
            <dt className="text-xs text-gray-400 uppercase tracking-wide font-medium">Typ</dt>
            <dd className="mt-0.5"><DocTypeBadge docType={doc.doc_type} /></dd>
          </div>
          {doc.qb_key && (
            <div>
              <dt className="text-xs text-gray-400 uppercase tracking-wide font-medium">QB</dt>
              <dd className="mt-0.5"><QbBadge qbKey={doc.qb_key} /></dd>
            </div>
          )}
          <div>
            <dt className="text-xs text-gray-400 uppercase tracking-wide font-medium">Status</dt>
            <dd className="mt-0.5"><DocStatusBadge status={doc.status} /></dd>
          </div>
          <div>
            <dt className="text-xs text-gray-400 uppercase tracking-wide font-medium">Erstellt</dt>
            <dd className="mt-0.5 text-gray-700">{formatDate(doc.created_at)}</dd>
          </div>
          <div>
            <dt className="text-xs text-gray-400 uppercase tracking-wide font-medium">Gültig bis</dt>
            <dd className="mt-0.5 text-gray-700">
              {doc.valid_until ? formatDate(doc.valid_until) : "—"}
            </dd>
          </div>
          {doc.size_bytes != null && (
            <div>
              <dt className="text-xs text-gray-400 uppercase tracking-wide font-medium">Dateigröße</dt>
              <dd className="mt-0.5 text-gray-700">
                {doc.size_bytes < 1024 * 1024
                  ? `${(doc.size_bytes / 1024).toFixed(0)} KB`
                  : `${(doc.size_bytes / (1024 * 1024)).toFixed(1)} MB`}
              </dd>
            </div>
          )}
        </dl>

        {/* Download */}
        <div className="mt-4 pt-4 border-t border-gray-100">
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
          {downloadError && (
            <div className="mt-2">
              <Alert tone="error">{downloadError}</Alert>
            </div>
          )}
        </div>
      </div>

      {/* ── Inline-Vorschau (nur generierte Dokumente) ─────────────────── */}
      {isGenerated && (
        <div className="space-y-4">
          <h2 className="text-sm font-semibold text-gray-700">Vorschau</h2>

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

          {!metaLoading && !metaError && pages.length > 0 && (
            <div className="space-y-4">
              {pages.map((pageUrl, idx) => (
                <div
                  key={idx}
                  className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden"
                  aria-label={`Seite ${idx + 1} von ${pageCount}`}
                >
                  {pageUrl === null ? (
                    <div className="flex items-center justify-center bg-gray-50 aspect-[1/1.414]">
                      <Spinner size={24} />
                    </div>
                  ) : pageUrl === false ? (
                    <div className="flex items-center justify-center bg-gray-50 aspect-[1/1.414]">
                      <span className="text-sm text-gray-400">
                        Seite {idx + 1} konnte nicht geladen werden.
                      </span>
                    </div>
                  ) : (
                    <img
                      src={pageUrl}
                      alt={`Seite ${idx + 1} von ${pageCount} – ${doc.title}`}
                      draggable={false}
                      onContextMenu={(e) => e.preventDefault()}
                      className="w-full h-auto block"
                      style={{ userSelect: "none", WebkitUserSelect: "none" }}
                    />
                  )}
                </div>
              ))}
              <p className="text-xs text-gray-400 text-center">
                {pageCount} {pageCount === 1 ? "Seite" : "Seiten"} · Vorschau (Wasserzeichen im Demo-Modus)
              </p>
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
