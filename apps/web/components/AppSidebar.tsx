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

// ─── Nav items ────────────────────────────────────────────────────────────────

const NAV_ITEMS = [
  {
    label: "Dashboard",
    href: "/dashboard",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0h6" />
      </svg>
    ),
  },
  {
    label: "Readiness-Check",
    href: "/readiness",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
  },
  {
    label: "Dokumente & Mappe",
    href: "/dokumente",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
      </svg>
    ),
  },
  {
    label: "Laufend aktuell halten",
    href: "/laufend",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
  },
  {
    label: "Fachgespräch üben",
    href: "/fachgespraech",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-4 4v-4z" />
      </svg>
    ),
  },
  {
    label: "Ereignislog",
    href: "/ereignisse",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
      </svg>
    ),
  },
  {
    label: "Fälle & Plausibilität",
    href: "/faelle",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
      </svg>
    ),
  },
  {
    label: "Mitarbeiter",
    href: "/mitarbeiter",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M17 20h5v-2a4 4 0 00-3-3.87M9 20H4v-2a4 4 0 013-3.87m6-1.13a4 4 0 10-4-4 4 4 0 004 4zm6 0a3 3 0 10-2.7-4.3" />
      </svg>
    ),
  },
  {
    label: "Konto",
    href: "/konto",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
      </svg>
    ),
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
  const baseItems = showPortfolio
    ? [NAV_ITEMS[0], PORTFOLIO_ITEM, ...NAV_ITEMS.slice(1)]
    : NAV_ITEMS;
  // R&D-Menupunkt nur fuer is_admin-User (ADMIN_EMAILS-Whitelist, entkoppelt
  // von role=inhaber — sonst saehen alle Kunden den internen Bereich).
  // Backend prueft das Flag nochmal via require_admin — Sidebar nur Komfort.
  // Sprint 3: zusaetzlich Atlas-Reife — der Reifegrad-Workspace, gleiches
  // Gate.
  const navItems = user.is_admin
    ? [...baseItems, RND_ITEM, ATLAS_REIFE_ITEM]
    : baseItems;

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
              QPR-2026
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

      {/* Navigation */}
      <nav
        className="flex-1 px-3 py-4 space-y-1"
        aria-label="Hauptnavigation"
        data-tour="sidebar"
      >
        {navItems.map((item) => {
          const isActive =
            pathname === item.href ||
            (item.href !== "/dashboard" && pathname.startsWith(item.href));
          // Mapping fuer Spotlight-Tour: pro NAV-Route ein stabiles Hook.
          // Die Tutorial-Flows referenzieren diese Selektoren in
          // lib/tutorial-flows.ts.
          const tourHook = TOUR_HOOK_BY_HREF[item.href];
          return (
            <Link
              key={item.href}
              href={item.href}
              aria-current={isActive ? "page" : undefined}
              data-coach-nav={item.href}
              data-tour={tourHook}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium transition-colors min-h-[44px] focus:outline-none focus-visible:ring-2 focus-visible:ring-white ${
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
