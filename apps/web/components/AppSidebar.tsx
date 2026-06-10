"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import type { User } from "@/lib/types";
import { apiFetch } from "@/lib/api";
import { BrandMark } from "@/components/ui";

// Portfolio-Eintrag (#100) — nur sichtbar, wenn der Nutzer ≥2 Orgs verwaltet.
const PORTFOLIO_ITEM = {
  label: "Portfolio",
  href: "/portfolio",
  icon: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M4 5h6v6H4V5zm10 0h6v6h-6V5zM4 15h6v4H4v-4zm10 0h6v4h-6v-4z" />
    </svg>
  ),
};

// R&D-Eintrag — nur fuer Inhaber:innen sichtbar (Backend gate auf inhaber/qmb).
const RND_ITEM = {
  label: "R&D",
  href: "/admin/research",
  icon: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
    </svg>
  ),
};

// Atlas-Reife — Reifegrad-Workspace, nur sichtbar bei is_admin.
const ATLAS_REIFE_ITEM = {
  label: "Atlas-Reife",
  href: "/admin/atlas-reife",
  icon: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4l3 3M4 12a8 8 0 1116 0 8 8 0 01-16 0z" />
      <path strokeLinecap="round" strokeLinejoin="round" d="M9 21h6" />
    </svg>
  ),
};

// ─── Nav-Gruppen ──────────────────────────────────────────────────────────────
// Die Gruppierung erzählt den Produkt-Kreislauf (UI/UX-Plan §2):
// Was gilt für mich → Was fehlt → Beleg es → Bleib prüfungsfähig.

interface NavItem {
  label: string;
  href: string;
  icon: React.ReactNode;
}

interface NavGroup {
  title: string | null;
  items: NavItem[];
}

const ICONS = {
  start: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0h6" />
    </svg>
  ),
  cockpit: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h16M4 18h10" />
      <circle cx="18.5" cy="18" r="2.5" />
      <path strokeLinecap="round" d="M18.5 16.8v1.2l.8.8" />
    </svg>
  ),
  updates: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
    </svg>
  ),
  autopilot: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
    </svg>
  ),
  readiness: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
    </svg>
  ),
  fachgespraech: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-4 4v-4z" />
    </svg>
  ),
  dokumente: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
    </svg>
  ),
  mappe: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2V7z" />
      <path strokeLinecap="round" d="M3 11h18" />
    </svg>
  ),
  import: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2M12 4v12m0-12l-4 4m4-4l4 4" />
    </svg>
  ),
  mitarbeiter: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M17 20h5v-2a4 4 0 00-3-3.87M9 20H4v-2a4 4 0 013-3.87m6-1.13a4 4 0 10-4-4 4 4 0 004 4zm6 0a3 3 0 10-2.7-4.3" />
    </svg>
  ),
  delegationen: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
    </svg>
  ),
  ereignisse: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
    </svg>
  ),
  faelle: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
    </svg>
  ),
  konto: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
    </svg>
  ),
};

const NAV_GROUPS: NavGroup[] = [
  {
    title: null, // Überblick — ohne sichtbaren Header, ganz oben
    items: [{ label: "Start", href: "/dashboard", icon: ICONS.start }],
  },
  {
    title: "Pflichten",
    items: [
      { label: "Pflichten-Cockpit", href: "/cockpit/atlas", icon: ICONS.cockpit },
      { label: "Updates & Fristen", href: "/laufend", icon: ICONS.updates },
      { label: "Auto-Pilot", href: "/cockpit/auto-pilot", icon: ICONS.autopilot },
    ],
  },
  {
    title: "Prüfung",
    items: [
      { label: "MD-Readiness-Check", href: "/readiness", icon: ICONS.readiness },
      { label: "Prüfungstermin", href: "/cockpit/pruefung", icon: ICONS.updates },
      { label: "Fachgespräch üben", href: "/fachgespraech", icon: ICONS.fachgespraech },
    ],
  },
  {
    title: "Dokumente",
    items: [
      { label: "Dokumente & Vorlagen", href: "/dokumente", icon: ICONS.dokumente },
      { label: "Prüfungsmappe", href: "/cockpit/mappe", icon: ICONS.mappe },
      { label: "Bestand importieren", href: "/import", icon: ICONS.import },
    ],
  },
  {
    title: "Team",
    items: [
      { label: "Mitarbeiter & Schulungen", href: "/mitarbeiter", icon: ICONS.mitarbeiter },
      { label: "Delegationen", href: "/cockpit/delegationen", icon: ICONS.delegationen },
    ],
  },
  {
    title: "Betrieb",
    items: [
      { label: "Ereignislog", href: "/ereignisse", icon: ICONS.ereignisse },
      { label: "Fälle & Plausibilität", href: "/faelle", icon: ICONS.faelle },
    ],
  },
  {
    title: null, // Fußbereich
    items: [{ label: "Konto & Branding", href: "/konto", icon: ICONS.konto }],
  },
];

// Spotlight-Tour-Hooks pro Route. Stabile Schluessel — werden von
// `lib/tutorial-flows.ts` als CSS-Selector referenziert. Routen ohne Eintrag
// erhalten kein data-tour-Attribut (undefined wird nicht gerendert).
const TOUR_HOOK_BY_HREF: Record<string, string | undefined> = {
  "/dashboard": "nav-dashboard",
  "/cockpit/atlas": "nav-atlas",
  "/cockpit/chat": "nav-chat",
  "/cockpit/mappe": "nav-mappe",
  "/dokumente": "mappe-link", // Sidebar fasst Dokumente & Mappe zusammen.
  "/onboarding/profil": "nav-profil",
};

// ─── Component ────────────────────────────────────────────────────────────────

interface AppSidebarProps {
  user: User;
  /** Mobile: whether the drawer is open */
  mobileOpen?: boolean;
  /** Mobile: callback to close the drawer */
  onClose?: () => void;
}

export function AppSidebar({ user, mobileOpen = false, onClose }: AppSidebarProps) {
  const pathname = usePathname();
  const drawerRef = useRef<HTMLElement>(null);

  // Portfolio nur zeigen, wenn der Nutzer mehrere Orgs verwaltet (#100).
  const [showPortfolio, setShowPortfolio] = useState(false);
  useEffect(() => {
    apiFetch<{ org_id: number }[]>("/api/me/orgs")
      .then((orgs) => setShowPortfolio(Array.isArray(orgs) && orgs.length >= 2))
      .catch(() => setShowPortfolio(false));
  }, []);
  // Gruppen zusammensetzen: Mandanten-Eintrag (#100) in den Überblick,
  // Admin-Werkzeuge (R&D, Atlas-Reife) als eigene Gruppe ganz unten.
  // Backend prueft is_admin nochmal via require_admin — Sidebar nur Komfort.
  const groups: NavGroup[] = NAV_GROUPS.map((g, i) =>
    i === 0 && showPortfolio
      ? { ...g, items: [...g.items, { ...PORTFOLIO_ITEM, label: "Mandanten" }] }
      : g,
  );
  if (user.is_admin) {
    groups.push({ title: "Intern", items: [RND_ITEM, ATLAS_REIFE_ITEM] });
  }

  // Close on Escape key
  useEffect(() => {
    if (!mobileOpen) return;
    function handleKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose?.();
    }
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [mobileOpen, onClose]);

  // Trap focus inside drawer when open; return focus on close (WCAG 2.1.2)
  useEffect(() => {
    if (!mobileOpen) return;
    const el = drawerRef.current;
    if (!el) return;

    const FOCUSABLE = 'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])';

    // Focus first element when drawer opens
    const firstFocusable = el.querySelector<HTMLElement>(FOCUSABLE);
    firstFocusable?.focus();

    // Keep focus inside the drawer while it is open
    function trapFocus(e: KeyboardEvent) {
      if (e.key !== "Tab") return;
      const focusable = Array.from(el!.querySelectorAll<HTMLElement>(FOCUSABLE)).filter(
        (n) => !n.closest("[hidden]") && !n.hasAttribute("disabled")
      );
      if (focusable.length === 0) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (e.shiftKey) {
        if (document.activeElement === first) {
          e.preventDefault();
          last.focus();
        }
      } else {
        if (document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    }

    document.addEventListener("keydown", trapFocus);
    return () => document.removeEventListener("keydown", trapFocus);
  }, [mobileOpen]);

  // Close on route change (mobile)
  useEffect(() => {
    if (mobileOpen) onClose?.();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pathname]);

  const navContent = (
    <>
      {/* Logo / Brand */}
      <div className="px-6 py-5 border-b border-petrol-700 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <BrandMark size={34} className="shrink-0" />
          <div>
            <span className="text-white font-bold text-xl tracking-tight">
              QM-Cockpit
            </span>
            <p className="text-petrol-200 text-xs mt-0.5">von Fröhlich Dienste</p>
          </div>
        </div>
        {/* Close button — only shown on mobile */}
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            className="lg:hidden p-1.5 rounded-md text-petrol-200 hover:text-white hover:bg-petrol-700 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-white"
            aria-label="Menü schließen"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        )}
      </div>

      {/* Navigation — gruppiert entlang des Produkt-Kreislaufs */}
      <nav
        className="flex-1 px-3 py-3 overflow-y-auto"
        aria-label="Hauptnavigation"
        data-tour="sidebar"
      >
        {groups.map((group, gi) => (
          <div key={group.title ?? `g${gi}`} className={gi > 0 ? "mt-4" : undefined}>
            {group.title && (
              <p className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-wider text-petrol-200/80 select-none">
                {group.title}
              </p>
            )}
            <div className="space-y-0.5">
              {group.items.map((item) => {
                const isActive =
                  pathname === item.href ||
                  (item.href !== "/dashboard" && pathname.startsWith(item.href));
                const tourHook = TOUR_HOOK_BY_HREF[item.href];
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    aria-current={isActive ? "page" : undefined}
                    data-coach-nav={item.href}
                    data-tour={tourHook}
                    className={`flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium transition-colors min-h-[44px] focus:outline-none focus-visible:ring-2 focus-visible:ring-white ${
                      isActive
                        ? "bg-cta text-white"
                        : "text-petrol-100 hover:bg-petrol-700 hover:text-white"
                    }`}
                  >
                    {item.icon}
                    {item.label}
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* User info */}
      <div className="px-4 py-4 border-t border-petrol-700">
        <p className="text-petrol-200 text-xs truncate">
          {user.first_name} {user.last_name}
        </p>
        <p className="text-petrol-300 text-xs truncate">{user.email}</p>
      </div>
    </>
  );

  return (
    <>
      {/* ── Desktop sidebar (always visible on lg+) ─────────────────────────── */}
      <aside className="hidden lg:flex w-64 min-h-screen bg-petrol-600 flex-col flex-shrink-0">
        {navContent}
      </aside>

      {/* ── Mobile drawer (off-canvas) ───────────────────────────────────────── */}
      {/* Backdrop */}
      <div
        aria-hidden="true"
        onClick={onClose}
        className={`lg:hidden fixed inset-0 z-40 bg-black/50 transition-opacity duration-300 ${
          mobileOpen ? "opacity-100 pointer-events-auto" : "opacity-0 pointer-events-none"
        }`}
      />

      {/* Drawer panel */}
      <aside
        ref={drawerRef}
        aria-expanded={mobileOpen}
        aria-label="Navigation"
        className={`lg:hidden fixed top-0 left-0 z-50 h-full w-72 bg-petrol-600 flex flex-col shadow-xl transform transition-transform duration-300 ease-in-out ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {navContent}
      </aside>
    </>
  );
}
