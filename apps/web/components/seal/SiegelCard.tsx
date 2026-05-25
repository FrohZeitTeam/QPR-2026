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

/** Ziel des Backlinks im einbettbaren Siegel — die öffentliche Landingpage. */
const LANDING_URL = "https://qpr.froehlichdienste.de";

function fmt(iso: string | null): string {
  if (!iso) return "–";
  return new Date(iso).toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" });
}

/**
 * Selbst-tragender HTML-Schnipsel für die Website des Dienstes: das Siegel als
 * Inline-SVG (lädt keine externen Assets) + Backlink auf unsere Landingpage.
 * Der Backlink (Angebot an den Dienst, SEO für uns) zeigt mit ?ref=siegel.
 */
function buildEmbedSnippet(verifyUrl: string): string {
  return `<a href="${LANDING_URL}/?ref=siegel" target="_blank" rel="noopener" title="Vorbereitet nach QPR 2026 — Verifikation: ${verifyUrl}" style="display:inline-flex;align-items:center;gap:10px;padding:8px 14px;border:1px solid #e5e7eb;border-radius:10px;background:#fff;text-decoration:none;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1A5276;line-height:1.2">
  <svg width="34" height="34" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
    <rect width="40" height="40" rx="9" fill="#1A5276"/>
    <rect x="7" y="7" width="11" height="11" rx="3" fill="#2ECC71"/>
    <rect x="22" y="7" width="11" height="11" rx="3" fill="#F4C20D"/>
    <rect x="7" y="22" width="11" height="11" rx="3" fill="#E67E22"/>
    <rect x="22" y="22" width="11" height="11" rx="3" fill="#E74C3C"/>
  </svg>
  <span style="display:inline-flex;flex-direction:column">
    <strong style="font-size:13px;font-weight:600">Vorbereitet nach QPR 2026</strong>
    <span style="font-size:11px;color:#6b7280">Qualität fürs Pflege-Audit · QPR-2026</span>
  </span>
</a>`;
}

export function SiegelCard() {
  const [seal, setSeal] = useState<SealStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);
  const [embedCopied, setEmbedCopied] = useState(false);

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

          <div className="mt-2 border-t border-gray-100 pt-3">
            <div className="flex items-center justify-between gap-2">
              <div className="min-w-0">
                <h3 className="text-sm font-semibold text-gray-900">Auf Ihrer Website einbinden</h3>
                <p className="text-[11px] text-gray-500 mt-0.5">
                  Fertiger HTML-Code für Footer oder „Über uns" — zeigt das Siegel und verlinkt zurück.
                </p>
              </div>
              <button
                type="button"
                onClick={() => {
                  navigator.clipboard?.writeText(buildEmbedSnippet(verifyUrl));
                  setEmbedCopied(true);
                  setTimeout(() => setEmbedCopied(false), 1500);
                }}
                className="shrink-0 text-xs font-medium px-3 py-1.5 rounded bg-cta text-white hover:bg-cta-hover transition-colors"
              >
                {embedCopied ? "Kopiert ✓" : "Code kopieren"}
              </button>
            </div>

            {/* Live-Vorschau des einbettbaren Siegels */}
            <div className="mt-3 flex items-center justify-center rounded-lg bg-gray-50 border border-gray-100 py-4">
              <span className="inline-flex items-center gap-2.5 rounded-[10px] border border-gray-200 bg-white px-3.5 py-2 no-underline">
                <BrandMark size={34} className="shrink-0" />
                <span className="flex flex-col leading-tight">
                  <strong className="text-[13px] font-semibold text-petrol-800">Vorbereitet nach QPR 2026</strong>
                  <span className="text-[11px] text-gray-500">Qualität fürs Pflege-Audit · QPR-2026</span>
                </span>
              </span>
            </div>

            <textarea
              readOnly
              rows={3}
              value={buildEmbedSnippet(verifyUrl)}
              onFocus={(e) => e.currentTarget.select()}
              className="mt-2 w-full text-[10px] font-mono text-gray-500 bg-gray-50 border border-gray-200 rounded px-2.5 py-2 resize-none"
            />
          </div>
        </div>
      )}
    </div>
  );
}
