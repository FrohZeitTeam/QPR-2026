"use client";

/**
 * SealOptInSection — Konto-Tab „Siegel" (Issue #230).
 *
 * Toggle "Mein Siegel öffentlich im Verzeichnis listen" + Aufklärungstext.
 * Bewusst nur für Inhaber:innen: das Verzeichnis ist eine Außendarstellungs-
 * Entscheidung, keine QMB-Konfiguration.
 *
 * Verhalten:
 * - Lädt /api/seal beim Mount (eligible + code + public_listed).
 * - Toggle ist DEAKTIVIERT, solange kein gültiges Siegel vorliegt (eligible=false),
 *   weil das Verzeichnis nur grüne/gelbe Siegel listet — sonst frustriert das Opt-In.
 * - PATCH /api/org/seal-optin liefert den neuen Wert zurück; bei Fehler
 *   wird der Toggle zurückgesetzt (optimistisches UI, harter Roll-back).
 */

import { useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { SealOptInResponse, SealStatus } from "@/lib/types";

const PUBLIC_DIRECTORY_URL = "https://qpr.froehlichdienste.de/siegel";

export function SealOptInSection({ isInhaber }: { isInhaber: boolean }) {
  const [seal, setSeal] = useState<SealStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<SealStatus>("/api/seal")
      .then(setSeal)
      .catch((err: unknown) => {
        // 404 = noch kein Assessment → nicht als Fehler anzeigen, nur „kein Siegel".
        if (err instanceof ApiRequestError && err.status === 404) {
          setSeal(null);
          return;
        }
        setError("Siegel-Status konnte nicht geladen werden.");
      })
      .finally(() => setLoading(false));
  }, []);

  async function togglePublicListing(next: boolean) {
    if (!seal) return;
    setSaving(true);
    setError(null);
    // Optimistisches Update — Roll-back bei Fehler.
    const prev = seal.public_listed;
    setSeal({ ...seal, public_listed: next });
    try {
      const res = await apiFetch<SealOptInResponse>("/api/org/seal-optin", {
        method: "PATCH",
        body: JSON.stringify({ public_seal_optin: next }),
      });
      setSeal((s) => (s ? { ...s, public_listed: res.public_seal_optin } : s));
    } catch (err: unknown) {
      setSeal((s) => (s ? { ...s, public_listed: prev } : s));
      setError(
        err instanceof ApiRequestError
          ? err.message || "Änderung konnte nicht gespeichert werden."
          : "Änderung konnte nicht gespeichert werden."
      );
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <p className="text-sm text-gray-500">Lädt …</p>;
  }

  if (!seal) {
    return (
      <p className="text-sm text-gray-600">
        Sie haben noch keine Bestandsaufnahme abgeschlossen. Sobald Ihr Siegel gültig ist,
        können Sie hier entscheiden, ob es im öffentlichen Verzeichnis erscheint.
      </p>
    );
  }

  const eligible = seal.eligible;
  const checked = seal.public_listed;
  const disabled = !isInhaber || !eligible || saving;

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-gray-200 bg-gray-50 p-4">
        <label className="flex items-start gap-3 cursor-pointer">
          <input
            type="checkbox"
            checked={checked}
            disabled={disabled}
            onChange={(e) => togglePublicListing(e.currentTarget.checked)}
            className="mt-1 h-4 w-4 rounded border-gray-300 text-cta focus:ring-cta disabled:opacity-50"
            aria-describedby="seal-optin-help"
          />
          <span className="flex-1">
            <span className="block text-sm font-medium text-gray-900">
              Mein Siegel öffentlich im Verzeichnis listen
            </span>
            <span id="seal-optin-help" className="mt-1 block text-xs text-gray-600 leading-relaxed">
              Sichtbar im öffentlichen Verzeichnis{" "}
              <a
                href={PUBLIC_DIRECTORY_URL}
                target="_blank"
                rel="noopener"
                className="text-petrol-700 underline underline-offset-2 hover:text-petrol-800"
              >
                qpr.froehlichdienste.de/siegel
              </a>{" "}
              — Sie können das jederzeit ausschalten. Nur Pflegedienste mit gültigem Siegel
              (alles grün oder gelb) werden gelistet.
            </span>
          </span>
        </label>
      </div>

      {!eligible && (
        <p className="text-xs text-gray-500">
          Der Toggle ist erst aktiv, sobald Ihre Bestandsaufnahme abgeschlossen ist und kein
          Bereich auf Rot (Handlungsbedarf) steht.
        </p>
      )}

      {!isInhaber && (
        <p className="text-xs text-gray-500">
          Nur Inhaber:innen können die öffentliche Listung ändern.
        </p>
      )}

      {error && (
        <p className="text-xs text-red-600" role="alert">
          {error}
        </p>
      )}

      <p className="text-[11px] text-gray-400 leading-relaxed border-t border-gray-100 pt-3">
        Das Verzeichnis ist Backlink-/Trust-Asset für Ihren Dienst — wir veröffentlichen
        nichts ungefragt. Default ist <strong>aus</strong>. Inhalte: Name, Stadt/Bundesland
        (aus PLZ), Prüfteil, Ampel-Stand und Verifikations-Link. Keine IK-Nummern, keine
        Adressen, keine Patientendaten.
      </p>
    </div>
  );
}
