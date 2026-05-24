"use client";

/**
 * WelcomeCard — freundlicher First-Run-Einstieg nach der Registrierung.
 *
 * Zeigt Neulingen einmalig eine ermutigende „So funktioniert's in 3 Schritten"-
 * Karte mit klarem primärem CTA. Wird nach dem Schließen pro Org/User in
 * localStorage gemerkt (`qpr_welcome_dismissed:{orgId}:{userId}`) und danach
 * nicht erneut angezeigt.
 *
 * Bewusst KEIN Modal: prominent oben auf dem Dashboard, aber nicht blockierend.
 */

import { useEffect, useState } from "react";
import { ButtonLink } from "@/components/ui";

interface WelcomeCardProps {
  /** Ziel des primären CTAs „Jetzt starten" (Readiness-Check). */
  assessmentId: number;
  /** Org-ID zum Scopen des Dismiss-Flags (mehrere Orgs/Geräte). */
  orgId: number;
  /** User-ID zum Scopen des Dismiss-Flags. */
  userId: number;
}

const STORAGE_PREFIX = "qpr_welcome_dismissed";

function storageKey(orgId: number, userId: number): string {
  return `${STORAGE_PREFIX}:${orgId}:${userId}`;
}

const STEPS: { title: string; description: string; icon: React.ReactNode }[] = [
  {
    title: "Readiness-Check ausfüllen",
    description:
      "Beantworten Sie die Fragen in Ihrem Tempo – Sie können jederzeit pausieren und später weitermachen.",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
  },
  {
    title: "Lücken sehen",
    description:
      "Sie erhalten eine klare Übersicht, wo noch etwas fehlt – verständlich erklärt, ohne Fachchinesisch.",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
        <path strokeLinecap="round" strokeLinejoin="round" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
      </svg>
    ),
  },
  {
    title: "Dokumente erzeugen & Mappe bauen",
    description:
      "Schließen Sie Lücken per Klick: passende Dokumente entstehen, und Ihre Prüfungsmappe wächst Schritt für Schritt.",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
      </svg>
    ),
  },
];

export function WelcomeCard({ assessmentId, orgId, userId }: WelcomeCardProps) {
  // Start versteckt; nach dem Mount entscheidet localStorage, ob gezeigt wird.
  // Verhindert SSR/Hydration-Mismatch und ein kurzes Aufblitzen.
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    try {
      const dismissed = window.localStorage.getItem(storageKey(orgId, userId));
      if (!dismissed) setVisible(true);
    } catch {
      // localStorage nicht verfügbar (z. B. Privatmodus) → einfach anzeigen.
      setVisible(true);
    }
  }, [orgId, userId]);

  function dismiss() {
    setVisible(false);
    try {
      window.localStorage.setItem(storageKey(orgId, userId), "1");
    } catch {
      // Ignorieren – ohne Persistenz bleibt es ein rein optisches Schließen.
    }
  }

  if (!visible) return null;

  return (
    <section
      aria-labelledby="welcome-card-title"
      className="relative bg-petrol-50 rounded-xl border border-petrol-200 p-6 sm:p-8"
    >
      {/* Schließen — Touch-Target ≥44px */}
      <button
        type="button"
        onClick={dismiss}
        aria-label="Willkommens-Hinweis ausblenden"
        className="absolute top-2 right-2 inline-flex h-11 w-11 items-center justify-center rounded-lg text-petrol-700/70 hover:bg-white/70 hover:text-petrol-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-1 transition-colors"
      >
        <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
        </svg>
      </button>

      {/* Intro */}
      <div className="pr-10">
        <p className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-petrol-600">
          <span aria-hidden className="text-base leading-none">👋</span>
          Willkommen an Bord
        </p>
        <h2 id="welcome-card-title" className="mt-1.5 text-lg sm:text-xl font-semibold text-petrol-800">
          So funktioniert&apos;s in 3 Schritten
        </h2>
        <p className="mt-1 text-sm text-petrol-700/80 max-w-2xl">
          Schön, dass Sie da sind! In wenigen Schritten haben Sie Ihren Vorbereitungsstand
          im Blick. Lassen Sie uns gemeinsam loslegen – ganz entspannt, in Ihrem Tempo.
        </p>
      </div>

      {/* 3 Schritte */}
      <ol className="mt-6 grid grid-cols-1 sm:grid-cols-3 gap-4">
        {STEPS.map((step, i) => (
          <li
            key={step.title}
            className="relative bg-white rounded-lg border border-petrol-100 p-4 flex flex-col gap-2"
          >
            <div className="flex items-center gap-3">
              <span className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-petrol-100 text-petrol-700">
                {step.icon}
              </span>
              <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-petrol-500 text-xs font-bold text-white">
                {i + 1}
              </span>
            </div>
            <p className="text-sm font-semibold text-gray-800 leading-snug">{step.title}</p>
            <p className="text-xs text-gray-500 leading-snug">{step.description}</p>
          </li>
        ))}
      </ol>

      {/* CTA */}
      <div className="mt-6 flex flex-col sm:flex-row sm:items-center gap-3">
        <ButtonLink
          href={`/readiness/${assessmentId}/bestandsaufnahme`}
          size="lg"
          rightIcon={
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
            </svg>
          }
        >
          Jetzt starten
        </ButtonLink>
        <button
          type="button"
          onClick={dismiss}
          className="inline-flex items-center justify-center min-h-[44px] px-2 text-sm font-medium text-petrol-700 hover:text-petrol-800 hover:underline underline-offset-2 focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-1 rounded-md transition-colors"
        >
          Später – nicht mehr anzeigen
        </button>
      </div>
    </section>
  );
}
