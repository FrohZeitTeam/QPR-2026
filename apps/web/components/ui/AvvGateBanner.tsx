"use client";

/**
 * AvvGateBanner — dezenter Warnbanner für fehlende AVV-Akzeptanz.
 *
 * Kann auf beliebigen Seiten importiert und genutzt werden, z. B. /dokumente.
 * Zeigt sich nur, wenn avvAccepted === false.
 */

import Link from "next/link";

interface AvvGateBannerProps {
  avvAccepted: boolean;
  /**
   * Ziel der Verlinkung, wenn der Banner auf einer ANDEREN Seite steht.
   * Standard: /konto?tab=recht (öffnet direkt den Tab „Recht & Daten").
   */
  anchorHref?: string;
  /**
   * Wird der Banner auf der Konto-Seite selbst gezeigt, schaltet onSelect den
   * Tab direkt um (zuverlässig, ohne auf hashchange angewiesen zu sein).
   * Hat Vorrang vor anchorHref.
   */
  onSelect?: () => void;
}

export function AvvGateBanner({
  avvAccepted,
  anchorHref = "/konto?tab=recht",
  onSelect,
}: AvvGateBannerProps) {
  if (avvAccepted) return null;

  const ctaClass =
    "font-medium underline underline-offset-2 hover:text-amber-700 transition-colors";
  const cta = onSelect ? (
    <button type="button" onClick={onSelect} className={ctaClass}>
      Jetzt ansehen &amp; bestätigen →
    </button>
  ) : (
    <Link href={anchorHref} className={ctaClass}>
      Jetzt ansehen &amp; bestätigen →
    </Link>
  );

  return (
    <div
      role="alert"
      aria-live="polite"
      className="flex items-start gap-3 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900"
    >
      {/* Icon */}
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

      <p className="leading-relaxed">
        <span className="font-semibold">Noch ein kurzer Schritt zum Datenschutz:&nbsp;</span>
        Bevor Sie echte Daten von Pflegebedürftigen hochladen, bestätigen Sie bitte einmalig
        die Auftragsverarbeitungs-Vereinbarung (AVV) – die rechtliche Grundlage, damit wir diese
        Daten in Ihrem Auftrag sicher verarbeiten dürfen. Das dauert nur einen Moment.{" "}
        {cta}
      </p>
    </div>
  );
}
