import Link from "next/link";
import { BrandMark } from "@/components/ui";

/** Branded 404 — ersetzt Next.js' Default-„404 | This page could not be found". */
export default function NotFound() {
  return (
    <div className="min-h-[70vh] flex items-center justify-center p-4">
      <div className="w-full max-w-md text-center">
        <svg width="160" height="120" viewBox="0 0 160 120" fill="none" role="img" aria-label="Seite nicht gefunden" className="mx-auto">
          <rect x="26" y="20" width="108" height="74" rx="8" fill="#EAF0F6" stroke="#1A5276" strokeWidth="2" />
          <rect x="26" y="20" width="108" height="16" rx="8" fill="#1A5276" />
          <circle cx="36" cy="28" r="2.2" fill="#fff" opacity="0.8" />
          <circle cx="44" cy="28" r="2.2" fill="#fff" opacity="0.8" />
          <circle cx="52" cy="28" r="2.2" fill="#fff" opacity="0.8" />
          <text x="80" y="74" textAnchor="middle" fontSize="30" fontWeight="800" fill="#1A5276" fontFamily="Inter, system-ui, sans-serif">404</text>
        </svg>

        <div className="mt-6 flex justify-center">
          <BrandMark size={36} />
        </div>
        <h1 className="mt-4 text-xl font-bold text-petrol-800">Diese Seite gibt es nicht</h1>
        <p className="mt-2 text-sm text-gray-600">
          Der Link ist vielleicht veraltet oder die Seite wurde verschoben.
        </p>
        <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-2 rounded-md bg-cta px-4 py-2 text-sm font-medium text-white hover:bg-cta-hover transition-colors"
          >
            Zur Übersicht
          </Link>
          <Link
            href="/readiness"
            className="inline-flex items-center gap-2 rounded-md border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 transition-colors"
          >
            Zum Readiness-Check
          </Link>
        </div>
      </div>
    </div>
  );
}
