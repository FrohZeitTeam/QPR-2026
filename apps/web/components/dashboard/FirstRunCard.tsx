"use client";

/**
 * FirstRunCard — drei geführte Schritte statt kalter Landung (UI/UX-Plan §3).
 *
 * Persona-Befund: Neue Nutzer:innen landen auf roter Ampel mit Dutzenden
 * "offenen Lücken" und brechen in Minute 1 ab. Diese Karte gibt der ersten
 * Sitzung eine Reihenfolge und endet bewusst im Generator-Aha (<5 s zum PDF).
 *
 * Sichtbar nur, solange das Atlas-Profil leer ist (kein Inferenz-Match) und
 * nicht weggeklickt wurde (localStorage, org-scoped via orgKey-Konvention).
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/lib/auth-context";

interface FirstRunCardProps {
  /** Anzahl der Pflichten mit Inferenz-/Manuell-Status — 0 ⇒ Profil leer. */
  matched: number;
}

const STEPS = [
  {
    nr: "1",
    title: "Profil vervollständigen",
    text: "Anschrift, IK-Nummer und ein paar Fragen zu Ihrem Dienst — etwa 5 Minuten.",
    href: "/onboarding/profil",
    cta: "Profil starten",
  },
  {
    nr: "2",
    title: "Pflichtenlage ansehen",
    text: "Das Cockpit zeigt, was für Ihren Dienst gilt — mit Status-Vorschlägen, die Sie jederzeit übersteuern können.",
    href: "/cockpit/atlas",
    cta: "Zum Cockpit",
  },
  {
    nr: "3",
    title: "Erstes Dokument erzeugen",
    text: "Zum Beispiel Ihr Hygieneplan — mit Ihren Stammdaten befüllt, fertig in unter einer Minute.",
    href: "/dokumente?tab=generated",
    cta: "Zum Generator",
  },
] as const;

export function FirstRunCard({ matched }: FirstRunCardProps) {
  const { user } = useAuth();
  const storageKey = `firstrun_dismissed_${user?.org_id ?? "x"}`;
  const [dismissed, setDismissed] = useState(true); // erst nach Mount entscheiden

  useEffect(() => {
    try {
      setDismissed(window.localStorage.getItem(storageKey) === "1");
    } catch {
      setDismissed(false);
    }
  }, [storageKey]);

  if (dismissed || matched > 0) return null;

  function dismiss() {
    try {
      window.localStorage.setItem(storageKey, "1");
    } catch {
      /* localStorage gesperrt — Karte bleibt diese Session sichtbar */
    }
    setDismissed(true);
  }

  return (
    <section
      aria-label="Erste Schritte"
      className="rounded-xl border border-petrol-200 bg-gradient-to-br from-petrol-50/70 to-white p-5"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="m-0 text-lg font-bold text-petrol-900">
            In drei Schritten prüfungsfähig
          </h2>
          <p className="m-0 mt-1 text-sm text-gray-600">
            Der schnellste Weg zu Ihrer ersten vorzeigbaren Mappe.
          </p>
        </div>
        <button
          type="button"
          onClick={dismiss}
          className="shrink-0 rounded-md p-1.5 text-gray-400 hover:bg-gray-100 hover:text-gray-600 focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
          aria-label="Erste Schritte ausblenden"
          title="Ausblenden"
        >
          <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <ol className="m-0 mt-4 grid list-none grid-cols-1 gap-3 p-0 md:grid-cols-3">
        {STEPS.map((step) => (
          <li
            key={step.nr}
            className="flex flex-col rounded-lg border border-gray-200 bg-white p-4"
          >
            <span
              aria-hidden
              className="grid h-7 w-7 place-items-center rounded-full bg-petrol-700 text-sm font-bold text-white"
            >
              {step.nr}
            </span>
            <h3 className="m-0 mt-2.5 text-sm font-semibold text-petrol-900">{step.title}</h3>
            <p className="m-0 mt-1 flex-1 text-xs leading-relaxed text-gray-600">{step.text}</p>
            <Link
              href={step.href}
              className="mt-3 inline-flex items-center gap-1 text-sm font-medium text-cta hover:underline"
            >
              {step.cta}
              <span aria-hidden>→</span>
            </Link>
          </li>
        ))}
      </ol>
    </section>
  );
}
