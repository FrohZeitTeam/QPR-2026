"use client";

import { useRouter } from "next/navigation";
import type { Org, User } from "@/lib/types";
import { roleLabel } from "@/lib/qb-labels";
import { TierBadge } from "@/components/ui/TierBadge";
import { OrgSwitcher } from "@/components/OrgSwitcher";
import { UpdateBadge } from "@/components/UpdateBadge";
import { useAuth } from "@/lib/auth-context";
import { useTutorial } from "@/components/tutorial/TutorialWizard";

interface AppTopbarProps {
  org: Org | null;
  user: User;
  /** Mobile: callback to open the sidebar drawer */
  onMenuOpen?: () => void;
  /** Mobile: whether the sidebar drawer is open (for aria-expanded) */
  menuOpen?: boolean;
}

export function AppTopbar({ org, user, onMenuOpen, menuOpen = false }: AppTopbarProps) {
  const { logout } = useAuth();
  const router = useRouter();
  const { openTutorial } = useTutorial();

  async function handleLogout() {
    await logout();
    router.push("/login");
  }

  const initials =
    `${(user.first_name?.[0] ?? "").toUpperCase()}${(user.last_name?.[0] ?? "").toUpperCase()}` || "?";

  return (
    <header className="h-16 bg-white border-b border-gray-200/80 shadow-[0_1px_2px_rgba(14,58,79,0.04)] flex items-center justify-between gap-3 px-4 sm:px-6 flex-shrink-0">
      {/* Left: Hamburger (mobile) + Org-Identität (einzeilig) */}
      <div className="flex items-center gap-2.5 min-w-0">
        {/* Hamburger button — visible only on < lg */}
        <button
          type="button"
          onClick={onMenuOpen}
          aria-label="Menü öffnen"
          aria-expanded={menuOpen}
          aria-controls="app-sidebar-drawer"
          data-coach="mobile-menu"
          className="lg:hidden p-2 rounded-md text-gray-500 hover:text-gray-700 hover:bg-gray-100 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta min-h-[44px] min-w-[44px] flex items-center justify-center"
        >
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>

        {org ? (
          <>
            {/* Einrichtungs-Icon */}
            <span className="hidden sm:flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-petrol-50 text-petrol-700 ring-1 ring-petrol-100" aria-hidden="true">
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.7}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M3 21h18M6 21V5a1 1 0 011-1h7a1 1 0 011 1v16M15 21V9h3a1 1 0 011 1v11M9 7h.01M9 11h.01M9 15h.01" />
              </svg>
            </span>
            <span
              className="font-semibold text-gray-900 text-sm sm:text-[15px] truncate max-w-[44vw] sm:max-w-[320px]"
              title={org.name}
            >
              {org.name}
            </span>
            <OrgSwitcher />
          </>
        ) : (
          <span className="text-gray-400 text-sm">Wird geladen …</span>
        )}
      </div>

      {/* Right: Testphase + Nutzer-Identität + Abmelden (eine Reihe) */}
      <div className="flex items-center gap-2 sm:gap-3 shrink-0">
        {/* Atlas-Update-Glocke (Issue #276) — fuer alle Eingeloggten sichtbar. */}
        <UpdateBadge />
        {org && (
          <span className="hidden sm:contents">
            <TierBadge org={org} />
          </span>
        )}
        {/* Tour-Retrigger: 🎓 oeffnet den TutorialWizard erneut.
            Bewusst neben Nutzer-Identitaet — die "Tour wiederholen"-Geste
            erwartet man dort, wo Account-/Hilfe-Aktionen sitzen. */}
        <button
          type="button"
          onClick={() => openTutorial()}
          aria-label="Tour wiederholen"
          title="Tour wiederholen"
          className="hidden sm:inline-flex items-center justify-center h-9 w-9 rounded-md text-gray-500 hover:text-petrol-700 hover:bg-petrol-50 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
        >
          <span aria-hidden className="text-lg leading-none">🎓</span>
        </button>
        <div className="hidden sm:flex items-center gap-2.5">
          <span
            className="flex h-9 w-9 items-center justify-center rounded-full bg-petrol-50 text-petrol-700 text-xs font-bold ring-1 ring-petrol-100"
            aria-hidden="true"
          >
            {initials}
          </span>
          <div className="leading-tight">
            <div className="text-sm font-medium text-gray-800 max-w-[180px] truncate">
              {user.first_name} {user.last_name}
            </div>
            <div className="text-[11px] text-gray-500">{roleLabel(user.role)}</div>
          </div>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="inline-flex items-center gap-1.5 rounded-md border border-gray-200 px-2.5 py-1.5 text-sm text-gray-600 hover:text-gray-900 hover:bg-gray-50 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
          aria-label="Abmelden"
          title="Abmelden"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8} aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
          </svg>
          <span className="hidden sm:inline">Abmelden</span>
        </button>
      </div>
    </header>
  );
}
