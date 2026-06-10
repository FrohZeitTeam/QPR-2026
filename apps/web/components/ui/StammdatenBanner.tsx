"use client";

/**
 * StammdatenBanner — Nudge bei unvollständigen Org-Stammdaten (IK/Anschrift).
 *
 * Persona-Befund (×12, R4–R12): fehlende IK-Nummer/Anschrift erscheinen als
 * "[bitte im Org-Profil eintragen]"-Platzhalter auf dem Mappe-Deckblatt und in
 * Dokument-Kopfzeilen — das erste, was MD-Prüfer:innen sehen. Der Banner zeigt
 * sich nur, solange Felder fehlen, und führt direkt ins Konto.
 */

import Link from "next/link";
import type { Org } from "@/lib/types";

interface StammdatenBannerProps {
  org: Org | null;
}

export function missingStammdaten(org: Org | null): string[] {
  if (!org) return [];
  const missing: string[] = [];
  if (!org.ik_number?.trim()) missing.push("IK-Nummer");
  if (!org.street?.trim()) missing.push("Straße");
  if (!org.postal_code?.trim() || !org.city?.trim()) missing.push("PLZ/Ort");
  return missing;
}

export function StammdatenBanner({ org }: StammdatenBannerProps) {
  const missing = missingStammdaten(org);
  if (missing.length === 0) return null;

  return (
    <div
      role="status"
      className="flex items-start gap-3 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900"
      data-testid="stammdaten-banner"
    >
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
          d="M12 9v3.75m0 3.75h.008v.008H12v-.008zM21 12a9 9 0 11-18 0 9 9 0 0118 0z"
        />
      </svg>

      <p className="leading-relaxed">
        <span className="font-semibold">Stammdaten unvollständig: {missing.join(", ")}.&nbsp;</span>
        Fehlende Angaben erscheinen als Platzhalter auf dem Mappe-Deckblatt und in den
        Dokument-Kopfzeilen — für Prüfer:innen sofort sichtbar.{" "}
        <Link href="/konto" className="font-semibold underline underline-offset-2 hover:text-amber-700">
          Jetzt im Konto ergänzen
        </Link>
      </p>
    </div>
  );
}
