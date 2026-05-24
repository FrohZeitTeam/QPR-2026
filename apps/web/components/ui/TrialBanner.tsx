"use client";

/**
 * TrialBanner — zeigt den Demo-Status der Organisation an.
 *
 * - trial_active === true  → Info-Banner (Petrol) mit verbleibenden Tagen
 * - trial_active === false → Warnbanner (Amber) "Demo abgelaufen"
 * - Felder fehlen (undefined/null) → kein Banner (defensiv)
 */

import type { Org } from "@/lib/types";

interface TrialBannerProps {
  org: Org | null;
}

export function TrialBanner({ org }: TrialBannerProps) {
  // Defensiv: keine Felder → kein Banner
  if (!org || org.trial_active === undefined) return null;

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
        {/* Info-Icon */}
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

  // Demo abgelaufen
  return (
    <div
      role="alert"
      aria-live="assertive"
      className="flex items-start gap-3 bg-amber-50 border-b border-amber-300 px-4 py-2.5 text-sm text-amber-900"
    >
      {/* Warn-Icon */}
      <svg
        aria-hidden="true"
        className="mt-0.5 h-4 w-4 shrink-0 text-amber-500"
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
        <span className="font-semibold">Testphase abgelaufen — Schreibzugriff gesperrt.</span>{" "}
        Bitte schalten Sie Ihren Vollzugang frei (info@froehlichdienste.de).
      </span>
    </div>
  );
}
