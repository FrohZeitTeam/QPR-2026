"use client";

/**
 * TrialBanner — zeigt den Demo-Status der Organisation an.
 *
 * - trial_active === true  → Info-Banner (Petrol) mit verbleibenden Tagen
 * - trial_active === false → Freischalt-Aufforderung (Amber) mit Selbst-Abschluss
 *   (Stripe-Checkout) für Inhaber:innen, E-Mail als Fallback
 * - Felder fehlen (undefined/null) → kein Banner (defensiv)
 */

import { useState } from "react";
import type { Org } from "@/lib/types";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

interface TrialBannerProps {
  org: Org | null;
}

export function TrialBanner({ org }: TrialBannerProps) {
  const { user } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Defensiv: keine Felder → kein Banner
  if (!org || org.trial_active === undefined) return null;

  // Bezahlter Vollzugang / Multi / Träger-Standort → kein Testphasen-Banner.
  // (is_demo===false markiert jede Org mit aktivem Abo bzw. Standort-Freischaltung;
  //  ohne diese Prüfung zeigte ein bezahltes Abo dauerhaft „Testphase aktiv – 0 Tage".)
  if (org.is_demo === false) return null;

  if (org.trial_active) {
    // Laufender Demo-Zeitraum
    const days = org.trial_days_left;
    const daysText =
      days == null
        ? ""
        : days === 1
        ? "noch 1 Tag"
        : `noch ${days} Tag${days !== 1 ? "e" : ""}`;

    return (
      <div
        role="status"
        aria-live="polite"
        className="flex items-center gap-3 bg-[#eaf4fb] border-b border-[#2E86C1]/30 px-4 py-2.5 text-sm text-[#1A5276]"
      >
        <svg
          aria-hidden="true"
          className="h-4 w-4 shrink-0 text-[#2E86C1]"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
        <span>
          <span className="font-semibold">Testphase aktiv</span>
          {daysText ? (
            <>
              {" – "}
              <span>{daysText}</span>
            </>
          ) : null}
          . Für dauerhaften Zugriff schreiben Sie uns einfach an{" "}
          <a
            href="mailto:info@froehlichdienste.de?subject=QPR-2026%20Vollzugang%20freischalten"
            className="font-medium underline underline-offset-2 hover:opacity-80"
          >
            info@froehlichdienste.de
          </a>
          {" "}– wir helfen gern.
        </span>
      </div>
    );
  }

  // ── Demo abgelaufen → Freischalt-Aufforderung ───────────────────────────────
  const isInhaber = user?.role === "inhaber";

  async function freischalten() {
    setBusy(true);
    setError(null);
    try {
      const { url } = await apiFetch<{ url: string }>("/api/billing/checkout", { method: "POST" });
      window.location.href = url;
    } catch (e) {
      setError(
        e instanceof ApiRequestError && e.status === 503
          ? "Online-Abschluss ist gerade nicht verfügbar — bitte kontaktieren Sie uns."
          : "Freischaltung fehlgeschlagen — bitte erneut versuchen oder uns kontaktieren.",
      );
      setBusy(false);
    }
  }

  return (
    <div
      role="alert"
      aria-live="assertive"
      className="border-b border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900"
    >
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <svg
            aria-hidden="true"
            className="mt-0.5 h-5 w-5 shrink-0 text-amber-500"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M12 9v4m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"
            />
          </svg>
          <span>
            <span className="font-semibold">Testphase abgelaufen.</span> Schalten Sie den
            Vollzugang frei und arbeiten Sie nahtlos weiter — alle Ihre Daten bleiben erhalten.
            <span className="block text-xs text-amber-700 mt-0.5">
              80&nbsp;€ netto/Monat · 24&nbsp;Monate Mindestlaufzeit · Rechnung mit MwSt.
            </span>
            {error && <span className="block text-xs font-medium text-red-700 mt-1">{error}</span>}
          </span>
        </div>

        <div className="flex shrink-0 items-center gap-2 sm:pl-3">
          {isInhaber ? (
            <button
              type="button"
              onClick={freischalten}
              disabled={busy}
              className="inline-flex items-center justify-center rounded-md bg-cta px-4 py-2 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-cta-hover disabled:opacity-60"
            >
              {busy ? "Wird geöffnet …" : "Jetzt freischalten"}
            </button>
          ) : (
            <span className="text-xs text-amber-700">
              Bitte Inhaber:in um die Freischaltung bitten.
            </span>
          )}
          <a
            href="mailto:info@froehlichdienste.de?subject=QPR-2026%20Vollzugang%20freischalten"
            className="text-xs font-medium underline underline-offset-2 hover:opacity-80"
          >
            Fragen?
          </a>
        </div>
      </div>
    </div>
  );
}
