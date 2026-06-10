"use client";

/**
 * ChatFab — schwebender Schnellzugriff auf den QM-Chat (UI/UX-Plan §2).
 *
 * Der Chat ist ein Werkzeug, kein Ziel — er gehört nicht in die
 * Hauptnavigation, sondern als ständiger Begleiter unten rechts.
 * Auf der Chat-Seite selbst wird der Button ausgeblendet.
 */

import Link from "next/link";
import { usePathname } from "next/navigation";

export function ChatFab() {
  const pathname = usePathname();
  if (pathname.startsWith("/cockpit/chat")) return null;

  return (
    <Link
      href="/cockpit/chat"
      aria-label="QM-Chat öffnen — Fragen zu Pflichten und Prüfung"
      title="QM-Chat: Fragen zu Pflichten und Prüfung"
      className="fixed bottom-5 right-5 z-30 flex h-12 w-12 items-center justify-center rounded-full bg-petrol-700 text-white shadow-lg transition-transform hover:scale-105 hover:bg-petrol-600 focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-2"
    >
      <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.7}>
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-4 4v-4z"
        />
      </svg>
    </Link>
  );
}
