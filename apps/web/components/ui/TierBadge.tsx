"use client";

/**
 * TierBadge — kleines Tarif-Badge mit Farbe je Tarif.
 *
 * - Zeigt das tier_label der Organisation (z. B. „Pro", „Basis").
 * - Bei aktivem Trial zusätzlich „Pro-Vorschau · noch N Tage".
 * - Defensiv: ohne Org → kein Badge.
 */

import type { Org } from "@/lib/types";
import { resolveTier, tierBadgeStyle, tierLabel } from "@/lib/capabilities";

interface TierBadgeProps {
  org: Org | null;
}

export function TierBadge({ org }: TierBadgeProps) {
  if (!org) return null;

  const tier = resolveTier(org);
  const label = tierLabel(org);
  const isTrial = tier === "trial" || org.trial_active === true;

  const days = org.trial_days_left;
  const daysText =
    days == null ? "" : days === 1 ? "noch 1 Tag" : `noch ${days} Tage`;

  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium border ${tierBadgeStyle(
        tier
      )}`}
      title={
        isTrial
          ? "Testphase: voller Funktionsumfang zum Testen freigeschaltet"
          : `Aktueller Status: ${label}`
      }
    >
      {/* Tarif-Icon */}
      <svg
        aria-hidden="true"
        className="h-3 w-3"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
        strokeWidth={2}
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z"
        />
      </svg>
      <span>{label}</span>
      {isTrial && (
        <span className="hidden sm:inline font-normal opacity-90">
          · Vollzugang testen{daysText ? ` · ${daysText}` : ""}
        </span>
      )}
    </span>
  );
}
