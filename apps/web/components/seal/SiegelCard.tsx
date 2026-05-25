"use client";

/**
 * SiegelCard — QM-Prüfsiegel „vorbereitet nach QPR 2026" (#18).
 * Zeigt den Siegel-Status der eigenen Org + den öffentlichen Verifikations-Link.
 * Bewusst konservativ: Selbst-Vorbereitung, KEINE amtliche MD-Bewertung.
 */

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import type { SealStatus } from "@/lib/types";
import { BrandMark } from "@/components/ui";

function fmt(iso: string | null): string {
  if (!iso) return "–";
  return new Date(iso).toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" });
}

export function SiegelCard() {
  const [seal, setSeal] = useState<SealStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    apiFetch<SealStatus>("/api/seal")
      .then(setSeal)
      .catch(() => setSeal(null))
      .finally(() => setLoading(false));
  }, []);

  if (loading || !seal) return null;

  const verifyUrl =
    typeof window !== "undefined" ? `${window.location.origin}/siegel/${seal.code}` : "";

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5">
      <div className="flex items-start gap-4">
        <BrandMark size={44} className="shrink-0" />
        <div className="flex-1 min-w-0">
          <h2 className="text-base font-semibold text-gray-900">QM-Prüfsiegel</h2>
          {seal.eligible ? (
            <p className="text-sm text-gray-600 mt-0.5">
              Ihr Dienst ist <span className="font-medium text-green-700">vorbereitet nach QPR 2026</span> —
              Stand {fmt(seal.stand)}. Sie dürfen das Siegel auf Website, Flyer und im Angehörigengespräch zeigen.
            </p>
          ) : (
            <p className="text-sm text-gray-600 mt-0.5">
              Das Siegel wird freigeschaltet, sobald Ihre Bestandsaufnahme{" "}
              <span className="font-medium">abgeschlossen</span> ist und{" "}
              <span className="font-medium">kein Bereich auf Rot</span> (Handlungsbedarf) steht.
            </p>
          )}
        </div>
      </div>

      {seal.eligible && (
        <div className="mt-4 space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <input
              readOnly
              value={verifyUrl}
              className="flex-1 min-w-0 text-xs text-gray-600 bg-gray-50 border border-gray-200 rounded px-2.5 py-1.5"
              onFocus={(e) => e.currentTarget.select()}
            />
            <button
              type="button"
              onClick={() => {
                navigator.clipboard?.writeText(verifyUrl);
                setCopied(true);
                setTimeout(() => setCopied(false), 1500);
              }}
              className="shrink-0 text-xs font-medium px-3 py-1.5 rounded bg-cta text-white hover:bg-cta-hover transition-colors"
            >
              {copied ? "Kopiert ✓" : "Link kopieren"}
            </button>
            <a
              href={`/siegel/${seal.code}`}
              target="_blank"
              rel="noopener"
              className="shrink-0 text-xs font-medium px-3 py-1.5 rounded border border-gray-300 text-gray-700 hover:bg-gray-50"
            >
              Verifikationsseite ansehen
            </a>
          </div>
          <p className="text-[11px] text-gray-400 leading-relaxed">
            Über diesen Link kann jede:r die Echtheit prüfen. Das Siegel bestätigt die
            Selbst-Vorbereitung mit QPR-2026 zum genannten Stand — es ist keine amtliche
            Bewertung des Medizinischen Dienstes.
          </p>
        </div>
      )}
    </div>
  );
}
