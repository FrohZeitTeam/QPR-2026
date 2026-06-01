"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { apiBlob, ApiRequestError } from "@/lib/api";
import { logger } from "@/lib/logger";

// ─── Props ────────────────────────────────────────────────────────────────────

interface TemplatePreviewModalProps {
  templateId: string;
  templateTitle: string;
  onClose: () => void;
}

// ─── Component (Issue #233) ───────────────────────────────────────────────────
//
// Vorab-Vorschau einer Vorlage VOR dem Generieren. Lädt genau eine PNG-Seite
// (erste Seite, Demo-Render mit Wasserzeichen) vom Backend on demand. Bei
// Render-/Netzfehler zeigt das Modal einen freundlichen Hinweis statt eines
// Stacktraces — der Nutzer kann trotzdem den Generator nutzen.
//
// Bewusst KEIN Multi-Seiten-Browsing wie im DocPreviewModal: hier geht es nur
// um eine erste Vorstellung — die volle Vorschau gibt es nach dem Generieren
// am bestehenden Dokumenten-Eintrag.

export function TemplatePreviewModal({
  templateId,
  templateTitle,
  onClose,
}: TemplatePreviewModalProps) {
  const [mounted, setMounted] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [imgUrl, setImgUrl] = useState<string | null>(null);
  const [zoomed, setZoomed] = useState(false);

  const objectUrlRef = useRef<string | null>(null);
  const overlayRef = useRef<HTMLDivElement>(null);
  const closeBtnRef = useRef<HTMLButtonElement>(null);

  // ── Mount guard for createPortal ──────────────────────────────────────────

  useEffect(() => {
    setMounted(true);
  }, []);

  // ── Lazy-Load: PNG erst nach Modal-Open ziehen ────────────────────────────

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);

    apiBlob(`/api/generator/templates/${encodeURIComponent(templateId)}/preview`)
      .then(({ blob }) => {
        if (cancelled) return;
        const url = URL.createObjectURL(blob);
        objectUrlRef.current = url;
        setImgUrl(url);
      })
      .catch((err) => {
        if (cancelled) return;
        // Backend-Fallback (503) ODER Netzfehler ODER 404 (gesperrte Vorlage)
        // → immer derselbe freundliche Hinweis. Stacktrace bleibt in der
        // Konsole zur Diagnose.
        if (!(err instanceof ApiRequestError)) {
          logger.error("Vorschau konnte nicht geladen werden:", err);
        }
        setError("Vorschau gerade nicht verfügbar.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [templateId]);

  // ── Object-URL beim Schließen freigeben ───────────────────────────────────

  const handleClose = useCallback(() => {
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current);
      objectUrlRef.current = null;
    }
    onClose();
  }, [onClose]);

  // ── Escape-Taste schließt das Modal ───────────────────────────────────────

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") handleClose();
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [handleClose]);

  // ── Fokus auf Close-Button beim Öffnen ────────────────────────────────────

  useEffect(() => {
    if (mounted) closeBtnRef.current?.focus();
  }, [mounted]);

  // ── Body-Scroll während Modal sperren ─────────────────────────────────────

  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prev;
    };
  }, []);

  function handleBackdropClick(e: React.MouseEvent<HTMLDivElement>) {
    if (e.target === e.currentTarget) handleClose();
  }

  if (!mounted) return null;

  const modal = (
    <div
      ref={overlayRef}
      role="dialog"
      aria-modal="true"
      aria-label={`Vorschau der Vorlage: ${templateTitle}`}
      className="fixed inset-0 z-50 flex flex-col bg-black/70 backdrop-blur-sm"
      onClick={handleBackdropClick}
    >
      {/* ── Header ────────────────────────────────────────────────────────── */}
      <div className="flex items-center justify-between px-4 py-3 bg-[#0d3349] text-white shrink-0 shadow-md">
        <div className="flex items-center gap-2 min-w-0">
          <svg
            className="w-5 h-5 text-[#5dade2] shrink-0"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={1.5}
            aria-hidden="true"
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M2.036 12.322a1.012 1.012 0 010-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.964-7.178z" />
            <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
          <span className="font-semibold text-sm truncate">
            Vorschau: {templateTitle}
          </span>
          <span className="text-xs text-white/50 shrink-0">(1. Seite)</span>
        </div>
        <div className="flex items-center gap-1">
          {imgUrl && (
            <button
              type="button"
              onClick={() => setZoomed((z) => !z)}
              aria-label={zoomed ? "Zoom verkleinern" : "Zoom vergrößern"}
              className="p-1.5 rounded hover:bg-white/10 transition-colors shrink-0 focus:outline-none focus:ring-2 focus:ring-[#5dade2]"
            >
              {zoomed ? (
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-4.35-4.35M11 8v6m-3-3h6m4 0a7 7 0 11-14 0 7 7 0 0114 0z" />
                  <path strokeLinecap="round" strokeLinejoin="round" d="M8 11h6" />
                </svg>
              ) : (
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-4.35-4.35M11 8v6m-3-3h6m4 0a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
              )}
            </button>
          )}
          <button
            ref={closeBtnRef}
            onClick={handleClose}
            aria-label="Vorschau schließen"
            className="ml-1 p-1.5 rounded hover:bg-white/10 transition-colors shrink-0 focus:outline-none focus:ring-2 focus:ring-[#5dade2]"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      </div>

      {/* ── Demo-Info-Banner ──────────────────────────────────────────────── */}
      <div className="flex items-center gap-2 px-4 py-2 bg-amber-700/90 text-amber-50 text-xs shrink-0" role="note">
        <svg className="w-4 h-4 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
        </svg>
        <span>
          <strong>Vorab-Vorschau</strong> — erste Seite, Wasserzeichen
          eingebrannt. Der vollständige Entwurf entsteht erst beim Klick auf
          „Entwurf erzeugen“.
        </span>
      </div>

      {/* ── Inhalt ────────────────────────────────────────────────────────── */}
      <div
        className="flex-1 overflow-auto"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex flex-col items-center gap-4 py-8 px-4">
          {loading && (
            <div className="flex flex-col items-center gap-3 text-white/70 py-16">
              <span className="w-10 h-10 border-4 border-[#5dade2] border-t-transparent rounded-full animate-spin" />
              <span className="text-sm">Vorschau wird geladen …</span>
            </div>
          )}

          {!loading && error && (
            <div className="max-w-md w-full bg-red-900/60 border border-red-500/40 rounded-lg p-5 text-red-100 text-sm text-center">
              <p className="font-medium mb-2">Vorschau gerade nicht verfügbar</p>
              <p className="text-red-200/90 mb-3">
                Die Vorab-Vorschau konnte für diese Vorlage gerade nicht erzeugt
                werden. Sie können den Entwurf trotzdem direkt generieren — er
                wird automatisch in die Prüfungsmappe gelegt.
              </p>
              <a
                href="/docs/vorlagen-vorschau"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-block text-xs text-red-100 underline hover:text-white"
              >
                Mehr zur Vorlagen-Vorschau in der Doku
              </a>
            </div>
          )}

          {!loading && !error && imgUrl && (
            <div
              className={`bg-white rounded shadow-2xl overflow-hidden transition-all ${
                zoomed ? "w-full max-w-5xl" : "w-full max-w-2xl"
              }`}
            >
              {/* Wasserzeichen ist eingebrannt — trotzdem Drag/Kontextmenü
                  sperren wie im DocPreviewModal, damit die UX konsistent ist. */}
              <img
                src={imgUrl}
                alt={`Vorschau der Vorlage „${templateTitle}“ (erste Seite)`}
                draggable={false}
                onContextMenu={(e) => e.preventDefault()}
                onDragStart={(e) => e.preventDefault()}
                className="w-full h-auto block"
                style={{
                  userSelect: "none",
                  WebkitUserSelect: "none",
                  // @ts-expect-error vendor prefix not in CSSProperties
                  WebkitUserDrag: "none",
                  pointerEvents: "none",
                }}
              />
            </div>
          )}
        </div>
      </div>
    </div>
  );

  return createPortal(modal, document.body);
}
