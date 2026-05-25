"use client";

/**
 * Öffentliche Siegel-Verifikation (#18) — ohne Login erreichbar.
 * Bestätigt nur: Selbst-Vorbereitung mit QPR-2026 + Stand. KEINE amtliche Bewertung,
 * keine Detail-/Patientendaten. Liegt bewusst außerhalb der (app)/(auth)-Gruppen.
 */

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { apiFetch } from "@/lib/api";
import type { SealVerify } from "@/lib/types";
import { BrandMark } from "@/components/ui";
import { GrowthPlant } from "@/components/illustrations/GrowthPlant";

function fmt(iso: string | null): string {
  if (!iso) return "–";
  return new Date(iso).toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" });
}

export default function SiegelVerifyPage() {
  const params = useParams();
  const code = params.code ? String(params.code) : "";
  const [data, setData] = useState<SealVerify | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!code) return;
    apiFetch<SealVerify>(`/api/seal/verify/${encodeURIComponent(code)}`)
      .then(setData)
      .catch(() => setData({ valid: false, org_name: "", pruefteil: null, stand: null }))
      .finally(() => setLoading(false));
  }, [code]);

  return (
    <div className="min-h-screen bg-gradient-to-br from-petrol-50 via-white to-petrol-50 flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-white rounded-2xl shadow-xl border border-gray-100 p-8 text-center">
        <div className="flex justify-center mb-4">
          <BrandMark size={56} title="QPR-2026" />
        </div>

        {loading ? (
          <p className="text-sm text-gray-500">Siegel wird geprüft …</p>
        ) : data?.valid ? (
          <>
            <div className="mx-auto mb-1 flex justify-center" aria-hidden>
              <GrowthPlant progress={100} size={96} />
            </div>
            <div className="mx-auto mb-3 inline-flex items-center gap-1.5 rounded-full bg-ampel-gruen px-3 py-1 text-sm font-semibold text-white">
              ✓ Geprüft
            </div>
            <h1 className="text-xl font-bold text-gray-900">Gültiges QM-Prüfsiegel</h1>
            <p className="text-base font-semibold text-petrol-800 mt-2">{data.org_name}</p>
            <p className="text-sm text-gray-700 mt-1">
              hat sich mit QPR-2026 auf die MD-Qualitätsprüfung 2026
              {data.pruefteil ? ` (Teil ${data.pruefteil})` : ""} vorbereitet.
            </p>
            <p className="text-xs text-gray-500 mt-2">Stand: {fmt(data.stand)}</p>
          </>
        ) : (
          <>
            <div className="mx-auto mb-3 w-12 h-12 rounded-full bg-gray-200 text-gray-500 flex items-center justify-center text-2xl" aria-hidden>
              ?
            </div>
            <h1 className="text-xl font-bold text-gray-900">Kein gültiges Siegel</h1>
            <p className="text-sm text-gray-600 mt-2">
              Zu diesem Code liegt kein aktuell gültiges QM-Prüfsiegel vor.
            </p>
          </>
        )}

        <p className="text-[11px] text-gray-400 leading-relaxed mt-6 border-t border-gray-100 pt-4">
          Dieses Siegel bestätigt die <strong>Selbst-Vorbereitung</strong> mit QPR-2026 zum
          angegebenen Stand. Es ist <strong>keine amtliche Bewertung</strong> des Medizinischen
          Dienstes und trifft keine Aussage über das Ergebnis einer tatsächlichen Prüfung.
        </p>

        <a
          href="https://qpr.froehlichdienste.de/?ref=siegel-verify"
          className="mt-4 inline-block text-xs font-medium text-petrol-700 hover:text-petrol-800 underline underline-offset-2"
        >
          Auch Ihren Dienst auf die MD-Prüfung 2026 vorbereiten →
        </a>
        <p className="text-[11px] text-gray-400 mt-3">QPR-2026 · von Fröhlich Dienste</p>
      </div>
    </div>
  );
}
