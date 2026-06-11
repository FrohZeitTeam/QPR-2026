"use client";

/**
 * UpgradeHint — Soft-Gate-Hinweis für gesperrte Funktionen (Phase 5).
 *
 * Zeigt ein Schloss-Icon mit „ab Pro"/„ab Integration"-Badge und einem kurzen
 * Hinweistext + optionalem mailto-Upgrade-CTA. KEIN hartes Sperren — die
 * darunterliegende Funktion wird lediglich ausgeblendet/ersetzt.
 *
 * Zwei Varianten:
 *   - variant="card"  → vollwertige Card (z. B. Konto CSV-Import, GeneratorPanel)
 *   - variant="badge" → kompaktes Inline-Schloss-Badge (z. B. DocRow-Aktion)
 */

import type { Capability } from "@/lib/capabilities";
import { lockHint } from "@/lib/capabilities";

const SUPPORT_EMAIL = "support@froehlichdienste.de";

function mailtoHref(cap: Capability): string {
  const subject = encodeURIComponent("Upgrade-Anfrage QM-Cockpit");
  const body = encodeURIComponent(
    `Hallo,\n\nwir möchten die Funktion „${cap}" nutzen (${lockHint(
      cap
    )}) und unseren QM-Cockpit-Tarif upgraden.\n\nViele Grüße`
  );
  return `mailto:${SUPPORT_EMAIL}?subject=${subject}&body=${body}`;
}

function LockIcon({ className }: { className?: string }) {
  return (
    <svg
      aria-hidden="true"
      className={className}
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
      strokeWidth={1.8}
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"
      />
    </svg>
  );
}

interface UpgradeHintProps {
  cap: Capability;
  /** Anzeigeform. Standard: "card". */
  variant?: "card" | "badge";
  /** Titel der gesperrten Funktion (nur bei variant="card"). */
  title?: string;
  /** Beschreibungstext (nur bei variant="card"). */
  description?: string;
  /** Upgrade-CTA-Button anzeigen (nur bei variant="card"). Standard: true. */
  showCta?: boolean;
}

export function UpgradeHint({
  cap,
  variant = "card",
  title,
  description,
  showCta = true,
}: UpgradeHintProps) {
  const hint = lockHint(cap); // z. B. "ab Pro"

  if (variant === "badge") {
    return (
      <span
        className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium text-gray-500 bg-gray-100 border border-gray-200"
        title={`Diese Funktion ist ${hint} verfügbar.`}
      >
        <LockIcon className="w-3 h-3 flex-shrink-0" />
        {hint}
      </span>
    );
  }

  return (
    <div className="rounded-lg border border-dashed border-gray-300 bg-gray-50 px-4 py-4">
      <div className="flex items-start gap-3">
        <div className="w-9 h-9 rounded-lg bg-gray-200/70 flex items-center justify-center flex-shrink-0">
          <LockIcon className="w-5 h-5 text-gray-500" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            {title && (
              <span className="text-sm font-semibold text-gray-700">{title}</span>
            )}
            <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold bg-gray-200 text-gray-600 uppercase tracking-wide">
              {hint}
            </span>
          </div>
          {description && (
            <p className="text-xs text-gray-500 mt-1">{description}</p>
          )}
          {showCta && (
            <div className="flex flex-wrap items-center gap-3 mt-3">
              {/* Primär in den Self-Service-Checkout — mailto nur als Rückfrage-Weg
                  (R15: mailto-CTA widersprach dem live geschalteten Stripe-Checkout). */}
              <a
                href="/konto?tab=abo"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-[#2E86C1] border border-[#2E86C1] rounded-md hover:bg-[#2E86C1] hover:text-white transition-colors"
              >
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M5 10l7-7m0 0l7 7m-7-7v18" />
                </svg>
                Tarif ansehen
              </a>
              <a
                href={mailtoHref(cap)}
                className="text-xs text-gray-500 underline hover:text-gray-700"
              >
                oder Frage per E-Mail stellen
              </a>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
