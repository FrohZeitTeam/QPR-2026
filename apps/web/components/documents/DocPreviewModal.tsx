"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { apiFetch, apiBlob } from "@/lib/api";
import { friendlyError } from "@/lib/errors";
import { logger } from "@/lib/logger";
import type { Document } from "@/lib/types";

// ─── Backend response type ────────────────────────────────────────────────────

interface PreviewMeta {
  page_count: number;
}

// ─── Props ────────────────────────────────────────────────────────────────────

interface DocPreviewModalProps {
  doc: Document;
  onClose: () => void;
}

// ─── Concurrency-Limit (Issue #238) ──────────────────────────────────────────
//
// Bei 50-Seiten-Dokumenten würden sonst 50 parallele apiBlob-Requests laufen,
// von denen jeder im Backend einen kompletten WeasyPrint-Render triggert. Wir
// drosseln auf MAX_CONCURRENT parallele Requests via einer kleinen, eigenen
// Promise-Queue (keine zusätzliche Dependency à la p-limit). Anstehende Tasks
// landen in einer FIFO-Queue und werden abgearbeitet, sobald ein Slot frei wird.

const MAX_CONCURRENT = 3;

function createLimiter(max: number) {
  let active = 0;
  const queue: Array<() => void> = [];

  const next = () => {
    if (active >= max) return;
    const job = queue.shift();
    if (!job) return;
    active++;
    job();
  };

  return function run<T>(task: () => Promise<T>): Promise<T> {
    return new Promise<T>((resolve, reject) => {
      const job = () => {
        task()
          .then(resolve, reject)
          .finally(() => {
            active--;
            next();
          });
      };
      queue.push(job);
      next();
    });
  };
}

// ─── Component ────────────────────────────────────────────────────────────────

export function DocPreviewModal({ doc, onClose }: DocPreviewModalProps) {
  const [mounted, setMounted] = useState(false);
  const [metaLoading, setMetaLoading] = useState(true);
  const [metaError, setMetaError] = useState<string | null>(null);
  const [pageCount, setPageCount] = useState<number>(0);

  // page index → object URL (null = noch nicht geladen, string = loaded,
  // false = error). "Noch nicht geladen" deckt sowohl "noch nicht im
  // sichtbaren Bereich" als auch "gerade in der Queue" ab — der visuelle
  // Skeleton-Spinner wird ohnehin nur gezeigt, wenn das Item sichtbar ist.
  const [pages, setPages] = useState<(string | null | false)[]>([]);

  // Aktive Seite (für ±1-Prefetch der Detail-Ansicht).
  const [currentPage, setCurrentPage] = useState<number>(0);

  // Eine Limiter-Instanz pro geöffnetem Modal — die Promise-Queue bleibt damit
  // an die Lebenszeit des Modals gebunden. useMemo, damit zwischenzeitliches
  // Re-Rendern den Limiter nicht zurücksetzt.
  const limit = useMemo(() => createLimiter(MAX_CONCURRENT), []);

  // Welche Seiten sind bereits gestartet (im Flug oder fertig)? Verhindert,
  // dass IntersectionObserver + Prefetch dieselbe Seite mehrfach in die Queue
  // werfen.
  const startedRef = useRef<Set<number>>(new Set());

  // Object-URLs zum sauberen Aufräumen bei Close.
  const objectUrlsRef = useRef<string[]>([]);

  const overlayRef = useRef<HTMLDivElement>(null);
  const pageRefs = useRef<Array<HTMLDivElement | null>>([]);

  // ── Mount guard for createPortal ──────────────────────────────────────────

  useEffect(() => {
    setMounted(true);
  }, []);

  // ── Load preview meta ──────────────────────────────────────────────────────

  useEffect(() => {
    setMetaLoading(true);
    setMetaError(null);
    apiFetch<PreviewMeta>(`/api/documents/${doc.id}/preview`)
      .then((data) => {
        setPageCount(data.page_count);
        setPages(Array(data.page_count).fill(null));
        pageRefs.current = Array(data.page_count).fill(null);
        startedRef.current = new Set();
      })
      .catch((err) => {
        setMetaError(friendlyError(err, "Vorschau konnte nicht geladen werden."));
      })
      .finally(() => setMetaLoading(false));
  }, [doc.id]);

  // ── Load individual pages (concurrency-limited) ───────────────────────────

  const loadPage = useCallback(
    (index: number) => {
      if (index < 0 || index >= pageCount) return;
      if (startedRef.current.has(index)) return;
      startedRef.current.add(index);

      limit(async () => {
        try {
          const { blob } = await apiBlob(
            `/api/documents/${doc.id}/preview/${index}`
          );
          const url = URL.createObjectURL(blob);
          objectUrlsRef.current.push(url);
          setPages((prev) => {
            const next = [...prev];
            next[index] = url;
            return next;
          });
        } catch (err) {
          logger.error(`Seite ${index + 1} konnte nicht geladen werden:`, err);
          // Bei Fehler aus 'started' wieder austragen → Retry bei erneutem
          // Scroll in den Viewport möglich.
          startedRef.current.delete(index);
          setPages((prev) => {
            const next = [...prev];
            next[index] = false;
            return next;
          });
        }
      });
    },
    [doc.id, pageCount, limit]
  );

  // ── Prefetch der aktuellen Seite ±1 ──────────────────────────────────────
  //
  // Sobald der User auf eine Seite scrollt, ziehen wir die Nachbar-Seiten vor,
  // damit das nächste Stück Scroll-Weg nicht in den Skeleton-Spinner läuft.
  // Concurrency-Limit + 'started'-Set verhindern Mehrfach-Calls.

  useEffect(() => {
    if (pageCount === 0) return;
    loadPage(currentPage);
    loadPage(currentPage - 1);
    loadPage(currentPage + 1);
  }, [currentPage, pageCount, loadPage]);

  // ── IntersectionObserver: nur sichtbare Seiten anfordern ─────────────────
  //
  // Hauptbühne (große Seiten-Bilder). Erste sichtbare Seite wird zur
  // currentPage befördert — dadurch greift oben automatisch das ±1-Prefetch.

  useEffect(() => {
    if (pageCount === 0 || typeof IntersectionObserver === "undefined") return;

    const observer = new IntersectionObserver(
      (entries) => {
        // Welche Seiten sind aktuell mindestens teilweise sichtbar?
        const visible: number[] = [];
        for (const e of entries) {
          if (!e.isIntersecting) continue;
          const idx = Number((e.target as HTMLElement).dataset.pageIdx);
          if (Number.isNaN(idx)) continue;
          visible.push(idx);
          loadPage(idx);
        }
        if (visible.length > 0) {
          // Die niedrigste sichtbare Seite ist der „aktuelle" Anker.
          setCurrentPage((prev) => {
            const lowest = Math.min(...visible);
            return lowest !== prev ? lowest : prev;
          });
        }
      },
      {
        root: null,
        // 200 px Vorlauf — Seite ist schon angefordert, bevor sie wirklich
        // sichtbar wird.
        rootMargin: "200px 0px",
        threshold: 0.01,
      }
    );

    for (const el of pageRefs.current) {
      if (el) observer.observe(el);
    }
    return () => observer.disconnect();
  }, [pageCount, loadPage]);

  // ── Revoke object URLs on close ────────────────────────────────────────────

  const handleClose = useCallback(() => {
    for (const url of objectUrlsRef.current) {
      URL.revokeObjectURL(url);
    }
    objectUrlsRef.current = [];
    onClose();
  }, [onClose]);

  // ── Escape key + focus trap ────────────────────────────────────────────────

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        handleClose();
      }
      // Basic focus trap: keep Tab inside the overlay
      if (e.key === "Tab" && overlayRef.current) {
        const focusable = overlayRef.current.querySelectorAll<HTMLElement>(
          'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
        );
        if (focusable.length === 0) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (e.shiftKey) {
          if (document.activeElement === first) {
            e.preventDefault();
            last.focus();
          }
        } else {
          if (document.activeElement === last) {
            e.preventDefault();
            first.focus();
          }
        }
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [handleClose]);

  // ── Focus close button on open ─────────────────────────────────────────────

  const closeBtnRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (mounted) {
      closeBtnRef.current?.focus();
    }
  }, [mounted]);

  // ── Prevent scroll on body ─────────────────────────────────────────────────

  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prev;
    };
  }, []);

  // ── Backdrop click ─────────────────────────────────────────────────────────

  function handleBackdropClick(e: React.MouseEvent<HTMLDivElement>) {
    if (e.target === e.currentTarget) {
      handleClose();
    }
  }

  // ── Render ─────────────────────────────────────────────────────────────────

  if (!mounted) return null;

  const modal = (
    <div
      ref={overlayRef}
      role="dialog"
      aria-modal="true"
      aria-label={`Dokumentvorschau: ${doc.title}`}
      className="fixed inset-0 z-50 flex flex-col bg-black/70 backdrop-blur-sm"
      onClick={handleBackdropClick}
    >
      {/* ── Header bar ───────────────────────────────────────────────────────── */}
      <div className="flex items-center justify-between px-4 py-3 bg-[#0d3349] text-white shrink-0 shadow-md">
        <div className="flex items-center gap-2 min-w-0">
          {/* Eye icon */}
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
          <span className="font-semibold text-sm truncate">{doc.title}</span>
          {!metaLoading && pageCount > 0 && (
            <span className="text-xs text-white/50 shrink-0">
              ({pageCount} {pageCount === 1 ? "Seite" : "Seiten"})
            </span>
          )}
        </div>
        <button
          ref={closeBtnRef}
          onClick={handleClose}
          aria-label="Vorschau schließen"
          className="ml-4 p-1.5 rounded hover:bg-white/10 transition-colors shrink-0 focus:outline-none focus:ring-2 focus:ring-[#5dade2]"
        >
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      {/* ── Demo info banner ─────────────────────────────────────────────────── */}
      <div className="flex items-center gap-2 px-4 py-2 bg-amber-700/90 text-amber-50 text-xs shrink-0" role="note">
        <svg className="w-4 h-4 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
        </svg>
        <span>
          <strong>Demo-Vorschau</strong> — Wasserzeichen eingebrannt, kein Download.
          Vollzugriff (Word&nbsp;+&nbsp;PDF) nach Freischaltung Ihres Zugangs.
        </span>
      </div>

      {/* ── Scrollable page area ─────────────────────────────────────────────── */}
      <div className="flex-1 overflow-y-auto" onClick={(e) => e.stopPropagation()}>
        <div className="flex flex-col items-center gap-6 py-8 px-4">
          {/* Loading meta */}
          {metaLoading && (
            <div className="flex flex-col items-center gap-3 text-white/70 py-16">
              <span className="w-10 h-10 border-4 border-[#5dade2] border-t-transparent rounded-full animate-spin" />
              <span className="text-sm">Vorschau wird geladen …</span>
            </div>
          )}

          {/* Meta error */}
          {metaError && (
            <div className="max-w-md w-full bg-red-900/60 border border-red-500/40 rounded-lg p-4 text-red-200 text-sm text-center">
              <p className="font-medium mb-1">Vorschau nicht verfügbar</p>
              <p>{metaError}</p>
            </div>
          )}

          {/* Pages */}
          {!metaLoading && !metaError && pages.map((pageUrl, idx) => (
            <div
              key={idx}
              ref={(el) => {
                pageRefs.current[idx] = el;
              }}
              data-page-idx={idx}
              className="w-full max-w-3xl bg-white rounded shadow-2xl overflow-hidden"
              aria-label={`Seite ${idx + 1} von ${pageCount}`}
            >
              {pageUrl === null ? (
                /* Loading skeleton — auch Platzhalter für Seiten, die noch nicht
                   im Viewport angekommen sind. Der IntersectionObserver feuert
                   loadPage(idx), sobald der Container sichtbar wird. */
                <div className="flex items-center justify-center bg-gray-100 aspect-[1/1.414]">
                  <span className="w-8 h-8 border-3 border-petrol-700 border-t-transparent rounded-full animate-spin" />
                </div>
              ) : pageUrl === false ? (
                /* Page load error */
                <div className="flex items-center justify-center bg-gray-100 aspect-[1/1.414]">
                  <span className="text-sm text-gray-400">Seite {idx + 1} konnte nicht geladen werden.</span>
                </div>
              ) : (
                /* Rendered page — copy/drag/context protection */
                <img
                  src={pageUrl}
                  alt={`Seite ${idx + 1} von ${pageCount} – ${doc.title}`}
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
              )}
            </div>
          ))}

          {/* Empty state (page_count = 0) */}
          {!metaLoading && !metaError && pageCount === 0 && (
            <div className="text-white/60 text-sm py-16">
              Dieses Dokument enthält keine Seiten.
            </div>
          )}
        </div>
      </div>
    </div>
  );

  return createPortal(modal, document.body);
}
