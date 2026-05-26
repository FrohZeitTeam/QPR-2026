"use client";

import { useEffect, useRef, useState } from "react";
import { apiBlob, apiFetch, apiUrl, ApiRequestError } from "@/lib/api";
import { friendlyError } from "@/lib/errors";
import type { Document, Org, GeneratorTemplateVariant } from "@/lib/types";
import { DocTypeBadge } from "./DocTypeBadge";
import { QbBadge } from "./QbBadge";
import { ExpiryBadge } from "./ExpiryBadge";
import { EditDocModal } from "./EditDocModal";
import { DocPreviewModal } from "./DocPreviewModal";
import { DocStatusBadge } from "./DocStatusBadge";
import { WorkflowActions } from "./WorkflowActions";
import { hasCapability } from "@/lib/capabilities";
import { UpgradeHint } from "@/components/ui/UpgradeHint";

interface DocRowProps {
  doc: Document;
  org?: Org | null;
  /**
   * Map template_id -> Dual-Use-Varianten. Wird in der dokumente-Page einmalig
   * aus /api/generator/templates geladen und durchgereicht.
   */
  variantsByTemplate?: Record<string, GeneratorTemplateVariant[]>;
  onUpdated: (updated: Document) => void;
  onDeleted: (id: number) => void;
  /**
   * Nach einer Workflow-Mutation (submit/release/reject/archive/new-version):
   * Coverage + Slots + Dokumentliste neu laden. Ein Vollständiges Refetch ist
   * nötig, weil sich die sichtbare Versionsmenge ändern kann.
   */
  onWorkflowChanged: () => void;
}

function formatDateTime(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

/**
 * Farbiges Dateityp-Icon (Kürzel + Ampelfarbe) aus content_type/Dateiendung.
 * Rein präsentativ — leitet sich aus vorhandenen Dokumentdaten ab.
 */
function fileTypeChip(filename: string, contentType: string): { label: string; cls: string } {
  const ext = filename.split(".").pop()?.toLowerCase() ?? "";
  const ct = contentType.toLowerCase();
  if (ext === "pdf" || ct.includes("pdf")) return { label: "PDF", cls: "bg-[#d04437]" };
  if (ext === "docx" || ext === "doc" || ct.includes("word") || ct.includes("officedocument.word"))
    return { label: "DOC", cls: "bg-petrol-600" };
  if (ext === "xlsx" || ext === "xls" || ct.includes("sheet") || ct.includes("excel"))
    return { label: "XLS", cls: "bg-ampel-gruen" };
  if (["png", "jpg", "jpeg", "gif", "webp"].includes(ext) || ct.startsWith("image/"))
    return { label: "IMG", cls: "bg-cta" };
  return { label: ext ? ext.slice(0, 3).toUpperCase() : "DOC", cls: "bg-gray-400" };
}

/**
 * Ableitung des Demo-Status: bevorzuge org.is_demo, fallback auf trial_active.
 * Ist org nicht geladen, nehmen wir kein Demo an (defensiv).
 */
function resolveIsDemo(org?: Org | null): boolean {
  if (!org) return false;
  if (typeof org.is_demo === "boolean") return org.is_demo;
  // Fallback: trial_active
  if (typeof org.trial_active === "boolean") return org.trial_active;
  return false;
}

/** Macht aus einem Titel einen dateinamentauglichen Slug. */
function slugify(value: string): string {
  return (
    value
      .normalize("NFKD")
      .replace(/[̀-ͯ]/g, "")
      .replace(/[^a-zA-Z0-9]+/g, "_")
      .replace(/^_+|_+$/g, "")
      .toLowerCase() || "dokument"
  );
}

export function DocRow({ doc, org, variantsByTemplate, onUpdated, onDeleted, onWorkflowChanged }: DocRowProps) {
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [downloadingDocx, setDownloadingDocx] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [showEdit, setShowEdit] = useState(false);
  const [showPreview, setShowPreview] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  // ── Dual-Use-Varianten („Weitere Formate") ──────────────────────────────────
  const [variantsOpen, setVariantsOpen] = useState(false);
  const [variantLoading, setVariantLoading] = useState<string | null>(null);
  const variantsMenuRef = useRef<HTMLDivElement | null>(null);

  const isDemo = resolveIsDemo(org);
  const isGenerated = doc.is_generated === true;
  const ftype = fileTypeChip(doc.original_filename, doc.content_type);

  // Capability-Gating (soft, additiv zur is_demo-Logik). Trial hat Pro-Caps.
  const canWordExport = hasCapability(org, "word_export");
  const canDualUse = hasCapability(org, "dual_use");

  // Template-ID des Dokuments: bevorzugt generator_template_id, sonst bound_template_id
  const templateId = doc.generator_template_id ?? doc.bound_template_id ?? null;
  const variants: GeneratorTemplateVariant[] =
    isGenerated && templateId ? variantsByTemplate?.[templateId] ?? [] : [];
  const hasVariants = variants.length > 0;

  // Menü bei Klick außerhalb schließen
  useEffect(() => {
    if (!variantsOpen) return;
    function onDocClick(e: MouseEvent) {
      if (variantsMenuRef.current && !variantsMenuRef.current.contains(e.target as Node)) {
        setVariantsOpen(false);
      }
    }
    window.document.addEventListener("mousedown", onDocClick);
    return () => window.document.removeEventListener("mousedown", onDocClick);
  }, [variantsOpen]);

  async function handleVariant(variant: GeneratorTemplateVariant) {
    setActionError(null);
    setVariantsOpen(false);
    const path = `/api/documents/${doc.id}/render?variant=${encodeURIComponent(variant.key)}`;

    // Demo-Tarif: Backend liefert inline-PDF → in neuem Tab öffnen (kein Download).
    if (isDemo) {
      window.open(apiUrl(path), "_blank", "noopener,noreferrer");
      return;
    }

    // Bezahlt: als Datei herunterladen.
    setVariantLoading(variant.key);
    try {
      const { blob, filename } = await apiBlob(path);
      const fallbackName = `${slugify(doc.title)}_${slugify(variant.key)}.pdf`;
      const url = URL.createObjectURL(blob);
      const a = window.document.createElement("a");
      a.href = url;
      a.download = filename || fallbackName;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setActionError(friendlyError(err, "Variante konnte nicht erzeugt werden."));
    } finally {
      setVariantLoading(null);
    }
  }

  // ── PDF / Online-Ansicht ──────────────────────────────────────────────────

  function handlePdfOrPreview() {
    if (isDemo && isGenerated) {
      // Im Demo: In-App-Bildviewer öffnen (kein Download, kein neuer Tab)
      setActionError(null);
      setShowPreview(true);
      return;
    }
    // Außerhalb Demo: normaler PDF-Download
    handlePdfDownload();
  }

  async function handlePdfDownload() {
    setDownloadingPdf(true);
    setActionError(null);
    try {
      const { blob, filename } = await apiBlob(`/api/documents/${doc.id}/download`);
      const url = URL.createObjectURL(blob);
      const a = window.document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setActionError(friendlyError(err, "Download fehlgeschlagen."));
    } finally {
      setDownloadingPdf(false);
    }
  }

  // ── Word-Download ─────────────────────────────────────────────────────────

  async function handleDocxDownload() {
    if (isDemo) {
      // Sollte nicht erreichbar sein (Button deaktiviert), aber defensiv abfangen
      setActionError("Word-Download ist im Demo nicht verfügbar. Bitte schalten Sie Ihren Zugang frei.");
      return;
    }
    setDownloadingDocx(true);
    setActionError(null);
    try {
      const { blob, filename } = await apiBlob(`/api/documents/${doc.id}/docx`);
      const url = URL.createObjectURL(blob);
      const a = window.document.createElement("a");
      a.href = url;
      // Sicherstellen, dass die Datei mit .docx endet
      a.download = filename.endsWith(".docx") ? filename : `${filename}.docx`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setActionError(friendlyError(err, "Word-Download fehlgeschlagen."));
    } finally {
      setDownloadingDocx(false);
    }
  }

  // ── Löschen ───────────────────────────────────────────────────────────────

  async function handleDelete() {
    if (!confirmDelete) {
      setConfirmDelete(true);
      return;
    }
    setDeleting(true);
    setActionError(null);
    try {
      await apiFetch(`/api/documents/${doc.id}`, { method: "DELETE" });
      onDeleted(doc.id);
    } catch (err) {
      setActionError(err instanceof ApiRequestError ? err.detail : "Löschen fehlgeschlagen.");
      setDeleting(false);
      setConfirmDelete(false);
    }
  }

  // ── Labels & Tooltips ─────────────────────────────────────────────────────

  const pdfButtonLabel =
    isDemo && isGenerated ? "Online ansehen" : "PDF herunterladen";
  const pdfButtonTitle =
    isDemo && isGenerated
      ? "Demo-Vorschau: wasserzeichengeschützt, kein Download"
      : "PDF herunterladen";

  return (
    <>
      {showEdit && (
        <EditDocModal
          doc={doc}
          onClose={() => setShowEdit(false)}
          onSaved={(updated) => {
            setShowEdit(false);
            onUpdated(updated);
          }}
        />
      )}
      {showPreview && (
        <DocPreviewModal
          doc={doc}
          onClose={() => setShowPreview(false)}
        />
      )}
      <tr className="hover:bg-gray-50 transition-colors">
        <td className="px-4 py-3">
          <div className="flex items-center gap-3">
            <span
              className={`flex-shrink-0 grid place-items-center w-[34px] h-10 rounded text-[10px] font-bold text-white ${ftype.cls}`}
              aria-hidden
            >
              {ftype.label}
            </span>
            <div className="min-w-0">
              <div className="font-medium text-gray-800 text-sm truncate">{doc.title}</div>
              <div className="text-xs text-gray-400 mt-0.5 truncate">
                {doc.original_filename} · {formatBytes(doc.size_bytes)}
              </div>
            </div>
          </div>
        </td>
        <td className="px-4 py-3">
          <DocTypeBadge docType={doc.doc_type} />
        </td>
        <td className="px-4 py-3">
          <QbBadge qbKey={doc.qb_key} />
        </td>
        <td className="px-4 py-3">
          <DocStatusBadge status={doc.status} version={doc.version} />
        </td>
        <td className="px-4 py-3">
          <ExpiryBadge validUntil={doc.valid_until} />
        </td>
        <td className="px-4 py-3 text-sm text-gray-500">
          {formatDateTime(doc.created_at)}
        </td>
        <td className="px-4 py-3">
          <div className="flex flex-wrap items-center gap-1">
            {/* PDF / Online-Ansicht */}
            <button
              onClick={handlePdfOrPreview}
              disabled={downloadingPdf}
              title={pdfButtonTitle}
              aria-label={pdfButtonLabel}
              className={`flex items-center gap-1 px-2 py-1 rounded text-xs font-medium transition-colors disabled:opacity-50 ${
                isDemo && isGenerated
                  ? "bg-amber-50 text-amber-800 border border-amber-200 hover:bg-amber-100"
                  : "bg-petrol-50 text-petrol-700 hover:bg-petrol-100 hover:text-cta"
              }`}
            >
              {downloadingPdf ? (
                <span className="w-3.5 h-3.5 border-2 border-current border-t-transparent rounded-full animate-spin" />
              ) : isDemo && isGenerated ? (
                /* Auge-Icon für „Online ansehen" */
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M2.036 12.322a1.012 1.012 0 010-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.964-7.178z" />
                  <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
              ) : (
                /* Download-Icon */
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                </svg>
              )}
              <span className="hidden sm:inline">{pdfButtonLabel}</span>
            </button>

            {/* Demo-Wasserzeichen-Hinweis direkt unter dem Button — nur für generierte Docs im Demo */}
            {isDemo && isGenerated && (
              <span
                className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] text-amber-700 bg-amber-50 border border-amber-100"
                title="Im Demo werden generierte Dokumente mit Wasserzeichen angezeigt und sind nicht kopierbar."
              >
                <svg className="w-3 h-3 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
                Demo
              </span>
            )}

            {/* Word-Button — nur für generierte Dokumente; Capability: word_export */}
            {isGenerated && !canWordExport && (
              <span className="inline-flex items-center gap-1">
                <span className="flex items-center gap-1 px-2 py-1 rounded text-xs font-medium bg-gray-100 text-gray-400 border border-gray-200 cursor-not-allowed">
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
                  </svg>
                  <span className="hidden sm:inline">Word (.docx)</span>
                </span>
                <UpgradeHint cap="word_export" variant="badge" />
              </span>
            )}
            {isGenerated && canWordExport && (
              <button
                onClick={isDemo ? undefined : handleDocxDownload}
                disabled={isDemo || downloadingDocx}
                title={
                  isDemo
                    ? "Im Demo nicht verfügbar — nach Freischaltung als Word herunterladen"
                    : "Word-Dokument (.docx) herunterladen"
                }
                aria-label={isDemo ? "Word-Download im Demo nicht verfügbar" : "Word (.docx) herunterladen"}
                aria-disabled={isDemo}
                className={`flex items-center gap-1 px-2 py-1 rounded text-xs font-medium transition-colors ${
                  isDemo
                    ? "bg-gray-100 text-gray-400 border border-gray-200 cursor-not-allowed"
                    : "bg-petrol-50 text-petrol-700 hover:bg-petrol-100 hover:text-cta disabled:opacity-50"
                }`}
              >
                {downloadingDocx ? (
                  <span className="w-3.5 h-3.5 border-2 border-current border-t-transparent rounded-full animate-spin" />
                ) : (
                  /* Word-Icon (W) */
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
                  </svg>
                )}
                <span className="hidden sm:inline">Word (.docx)</span>
              </button>
            )}

            {/* Weitere Formate (Dual-Use) — Capability fehlt: Schloss-Badge */}
            {hasVariants && !canDualUse && (
              <span className="inline-flex items-center gap-1">
                <span className="flex items-center gap-1 px-2 py-1 rounded text-xs font-medium bg-gray-100 text-gray-400 border border-gray-200 cursor-not-allowed">
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M3.75 3.75v4.5m0-4.5h4.5m-4.5 0L9 9M3.75 20.25v-4.5m0 4.5h4.5m-4.5 0L9 15M20.25 3.75h-4.5m4.5 0v4.5m0-4.5L15 9m5.25 11.25h-4.5m4.5 0v-4.5m0 4.5L15 15" />
                  </svg>
                  <span className="hidden sm:inline">Weitere Formate</span>
                </span>
                <UpgradeHint cap="dual_use" variant="badge" />
              </span>
            )}

            {/* Weitere Formate (Dual-Use-Varianten) — nur wenn Varianten existieren */}
            {hasVariants && canDualUse && (
              <div className="relative" ref={variantsMenuRef}>
                <button
                  type="button"
                  onClick={() => setVariantsOpen((v) => !v)}
                  disabled={variantLoading !== null}
                  title="Weitere Formate (z. B. Aushang, Notfallkarte, Formular)"
                  aria-label="Weitere Formate"
                  aria-haspopup="menu"
                  aria-expanded={variantsOpen}
                  className="flex items-center gap-1 px-2 py-1 rounded text-xs font-medium transition-colors disabled:opacity-50 bg-petrol-50 text-petrol-700 hover:bg-petrol-100 hover:text-cta"
                >
                  {variantLoading !== null ? (
                    <span className="w-3.5 h-3.5 border-2 border-current border-t-transparent rounded-full animate-spin" />
                  ) : (
                    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M3.75 3.75v4.5m0-4.5h4.5m-4.5 0L9 9M3.75 20.25v-4.5m0 4.5h4.5m-4.5 0L9 15M20.25 3.75h-4.5m4.5 0v4.5m0-4.5L15 9m5.25 11.25h-4.5m4.5 0v-4.5m0 4.5L15 15" />
                    </svg>
                  )}
                  <span className="hidden sm:inline">Weitere Formate</span>
                  <svg className={`w-3 h-3 transition-transform ${variantsOpen ? "rotate-180" : ""}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
                  </svg>
                </button>

                {variantsOpen && (
                  <div
                    role="menu"
                    className="absolute right-0 z-20 mt-1 w-56 rounded-lg border border-gray-200 bg-white shadow-lg py-1"
                  >
                    {variants.map((variant) => (
                      <button
                        key={variant.key}
                        type="button"
                        role="menuitem"
                        onClick={() => handleVariant(variant)}
                        disabled={variantLoading !== null}
                        title={
                          isDemo
                            ? `${variant.label} im Browser öffnen (Demo-Vorschau)`
                            : `${variant.label} als PDF herunterladen`
                        }
                        className="w-full flex items-center gap-2 px-3 py-2 text-left text-xs text-gray-700 hover:bg-petrol-50 hover:text-petrol-700 disabled:opacity-50 transition-colors"
                      >
                        {isDemo ? (
                          <svg className="w-3.5 h-3.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                            <path strokeLinecap="round" strokeLinejoin="round" d="M2.036 12.322a1.012 1.012 0 010-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.964-7.178z" />
                            <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                          </svg>
                        ) : (
                          <svg className="w-3.5 h-3.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                            <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                          </svg>
                        )}
                        <span className="flex-1 truncate">{variant.label}</span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Bearbeiten */}
            <button
              onClick={() => setShowEdit(true)}
              title="Bearbeiten"
              aria-label="Dokument bearbeiten"
              className="p-1.5 rounded hover:bg-petrol-50 text-gray-500 hover:text-petrol-700 transition-colors"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
              </svg>
            </button>

            {/* Löschen */}
            {confirmDelete ? (
              <div className="flex items-center gap-1">
                <button
                  onClick={handleDelete}
                  disabled={deleting}
                  className="px-2 py-1 text-xs font-medium text-white bg-red-600 rounded hover:bg-red-700 disabled:opacity-50 transition-colors"
                >
                  {deleting ? "…" : "Löschen"}
                </button>
                <button
                  onClick={() => setConfirmDelete(false)}
                  className="px-2 py-1 text-xs font-medium text-gray-600 bg-gray-100 rounded hover:bg-gray-200 transition-colors"
                >
                  Abbruch
                </button>
              </div>
            ) : (
              <button
                onClick={() => setConfirmDelete(true)}
                title="Löschen"
                aria-label="Dokument löschen"
                className="p-1.5 rounded hover:bg-red-50 text-gray-400 hover:text-red-600 transition-colors"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              </button>
            )}
          </div>

          {/* Workflow-Aktionen (Lebenszyklus) */}
          <div className="mt-2">
            <WorkflowActions
              docId={doc.id}
              status={doc.status}
              version={doc.version}
              title={doc.title}
              doc={doc}
              onChanged={onWorkflowChanged}
            />
          </div>

          {actionError && (
            <p className="text-xs text-red-600 mt-1 max-w-xs">{actionError}</p>
          )}
        </td>
      </tr>
    </>
  );
}
