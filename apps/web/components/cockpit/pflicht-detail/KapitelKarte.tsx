"use client";

/**
 * KapitelKarte — aufklappbare Abschnitts-Karte des Pflicht-Drawers
 * (Drawer-Redesign „Begleiter", Mockup drawer-b-begleiter.html).
 *
 * Ersetzt die frühere Tab-Zeile: Kapitel stapeln sich als Karten, jede mit
 * Icon, Titel, optionalem Zähler und Pfeil. Kontrolliert von außen, damit
 * der Drawer Kapitel gezielt öffnen kann (z. B. Admin-Fokus).
 */

import type { ReactNode } from "react";

interface KapitelKarteProps {
  icon: string;
  title: string;
  count?: number;
  open: boolean;
  onToggle: () => void;
  children: ReactNode;
}

export function KapitelKarte({
  icon,
  title,
  count,
  open,
  onToggle,
  children,
}: KapitelKarteProps) {
  return (
    <section className="overflow-hidden rounded-2xl border border-gray-200 bg-white">
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={open}
        className="flex w-full items-center gap-3 px-4 py-3.5 text-left"
      >
        <span
          aria-hidden
          className="grid h-8 w-8 flex-none place-items-center rounded-lg bg-petrol-50 text-base"
        >
          {icon}
        </span>
        <span className="text-sm font-bold text-petrol-900">{title}</span>
        {typeof count === "number" && count > 0 && (
          <span className="inline-grid min-w-[20px] place-items-center rounded-full bg-petrol-50 px-1.5 py-0.5 text-[11px] font-extrabold text-petrol-700">
            {count}
          </span>
        )}
        <span
          aria-hidden
          className={`ml-auto text-xs text-gray-400 transition-transform ${open ? "rotate-180" : ""}`}
        >
          ▼
        </span>
      </button>
      {open && <div className="px-4 pb-4 pl-[60px] pr-5">{children}</div>}
    </section>
  );
}
