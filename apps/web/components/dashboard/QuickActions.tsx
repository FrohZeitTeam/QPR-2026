"use client";

/**
 * QuickActions — 3 Schnellzugriff-Cards (Express, Chat, Snapshot) im Stil
 * des Dashboard-Mockups. Linkziele sind die Cockpit-Routen.
 */

import Link from "next/link";

interface QaCardProps {
  href: string;
  icon: string;
  title: string;
  sub: string;
  variant?: "express" | "chat" | "snapshot";
}

function QaCard({ href, icon, title, sub, variant = "snapshot" }: QaCardProps) {
  const iconBg =
    variant === "express"
      ? "bg-cta text-white"
      : variant === "chat"
        ? "bg-petrol-100 text-petrol-700"
        : "bg-amber-100 text-amber-800";
  return (
    <Link
      href={href}
      className="flex items-center gap-3.5 p-4 bg-white border-2 border-gray-200 rounded-xl shadow-sm transition-all hover:border-petrol-500 hover:-translate-y-0.5 hover:shadow-md"
    >
      <span className={`grid place-items-center h-11 w-11 rounded-lg text-2xl flex-none ${iconBg}`}>
        {icon}
      </span>
      <span className="min-w-0 flex-1">
        <span className="block text-sm font-bold text-petrol-900">{title}</span>
        <span className="block text-xs text-gray-600 leading-relaxed">{sub}</span>
      </span>
      <span className="text-cta text-xl font-semibold flex-none">→</span>
    </Link>
  );
}

interface Props {
  /** Optionaler Express-Pfad-Override (Default: /onboarding/express). */
  expressHref?: string;
  /** Optionaler Sub-Text fuer den Express-Card (Setup-Fortschritt). */
  expressSub?: string;
}

export function QuickActions({
  expressHref = "/onboarding/express",
  expressSub = "Express-Setup — Tier-A in 15-20 Min.",
}: Props) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      <QaCard
        variant="express"
        href={expressHref}
        icon="⚡"
        title="Express-Modus weitermachen"
        sub={expressSub}
      />
      <QaCard
        variant="chat"
        href="/cockpit/chat"
        icon="💬"
        title="Fragen?"
        sub="KI-Dialog: Was muss ich fuer Brandschutz tun?"
      />
      <QaCard
        variant="snapshot"
        href="/cockpit/mappe"
        icon="📸"
        title="Snapshot fuer MD-Pruefung"
        sub="Pruefungsmappe sichern"
      />
    </div>
  );
}
