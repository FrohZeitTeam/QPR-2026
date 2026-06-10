"use client";

/**
 * Route-Fehler-Boundary (#Fehlerseite). Ersetzt Next.js' minimalen Default
 * ("This page couldn't load") durch eine ruhige, markenkonforme Seite.
 *
 * Sonderfall: Nach einem Deploy ändern sich die Chunk-Hashes — ein noch offener
 * Tab wirft dann einen ChunkLoadError. Den fangen wir ab und laden EINMAL
 * automatisch neu (Guard gegen Endlosschleife via sessionStorage).
 */

import { useEffect } from "react";
import Link from "next/link";
import { BrandMark } from "@/components/ui";

function isChunkError(error: Error): boolean {
  const s = `${error?.name ?? ""} ${error?.message ?? ""}`;
  return /ChunkLoadError|Loading chunk|Loading CSS chunk|dynamically imported module/i.test(s);
}

export default function RouteError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  const chunk = typeof error !== "undefined" && isChunkError(error);

  useEffect(() => {
    if (!chunk) return;
    // Nur einmal automatisch neu laden, sonst Loop-Schutz.
    const KEY = "qpr_chunk_reloaded";
    if (typeof window !== "undefined" && !sessionStorage.getItem(KEY)) {
      sessionStorage.setItem(KEY, "1");
      window.location.reload();
    }
  }, [chunk]);

  return (
    <div className="min-h-[70vh] flex items-center justify-center p-4">
      <div className="w-full max-w-md text-center">
        <ErrorIllustration />

        <div className="mt-6 flex justify-center">
          <BrandMark size={36} />
        </div>

        {chunk ? (
          <>
            <h1 className="mt-4 text-xl font-bold text-petrol-800">Neue Version verfügbar</h1>
            <p className="mt-2 text-sm text-gray-600">
              QM-Cockpit wurde gerade aktualisiert. Wir laden die Seite einmal neu — einen Moment …
            </p>
          </>
        ) : (
          <>
            <h1 className="mt-4 text-xl font-bold text-petrol-800">Diese Seite konnte nicht geladen werden</h1>
            <p className="mt-2 text-sm text-gray-600">
              Da ist etwas schiefgegangen. Ihre Daten sind sicher gespeichert — meist hilft schon
              ein erneuter Versuch.
            </p>
          </>
        )}

        <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
          <button
            type="button"
            onClick={() => reset()}
            className="inline-flex items-center gap-2 rounded-md bg-cta px-4 py-2 text-sm font-medium text-white hover:bg-cta-hover transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-2"
          >
            Erneut versuchen
          </button>
          <button
            type="button"
            onClick={() => { if (typeof window !== "undefined") window.location.reload(); }}
            className="inline-flex items-center gap-2 rounded-md border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 transition-colors"
          >
            Seite neu laden
          </button>
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-2 rounded-md px-4 py-2 text-sm font-medium text-petrol-700 hover:underline"
          >
            Zur Übersicht
          </Link>
        </div>

        {error?.digest && (
          <p className="mt-6 text-[11px] text-gray-400">
            Fehler-Kennung: {error.digest} · Bei Fragen bitte angeben.
          </p>
        )}
      </div>
    </div>
  );
}

/** Ruhige Illustration (kein Alarmrot) — getrennte Verbindung, freundlich. */
function ErrorIllustration() {
  return (
    <svg
      width="160"
      height="120"
      viewBox="0 0 160 120"
      fill="none"
      role="img"
      aria-label="Seite konnte nicht geladen werden"
      className="mx-auto"
    >
      {/* Fenster/Karte */}
      <rect x="26" y="20" width="108" height="74" rx="8" fill="#EAF0F6" stroke="#1A5276" strokeWidth="2" />
      <rect x="26" y="20" width="108" height="16" rx="8" fill="#1A5276" />
      <circle cx="36" cy="28" r="2.2" fill="#fff" opacity="0.8" />
      <circle cx="44" cy="28" r="2.2" fill="#fff" opacity="0.8" />
      <circle cx="52" cy="28" r="2.2" fill="#fff" opacity="0.8" />
      {/* getrenntes Kabel (statt Inhalt) */}
      <path d="M62 64 H74" stroke="#1A5276" strokeWidth="4" strokeLinecap="round" />
      <path d="M86 64 H98" stroke="#1A5276" strokeWidth="4" strokeLinecap="round" />
      <circle cx="78" cy="64" r="3" fill="#CA6F1E" />
      <circle cx="82" cy="64" r="3" fill="#CA6F1E" />
      {/* Reload-Bogen */}
      <path d="M70 50 a10 10 0 1 1 -3 7" stroke="#2E8B57" strokeWidth="3" strokeLinecap="round" fill="none" />
      <path d="M67 44 l1 8 l8 -2 z" fill="#2E8B57" />
      <line x1="48" y1="78" x2="84" y2="78" stroke="#A1C3DF" strokeWidth="3" strokeLinecap="round" />
      <line x1="48" y1="86" x2="70" y2="86" stroke="#A1C3DF" strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}
