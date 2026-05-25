"use client";

import { useRouter } from "next/navigation";
import type { Org, User } from "@/lib/types";
import { roleLabel } from "@/lib/qb-labels";
import { InfoTooltip } from "@/components/ui/InfoTooltip";
import { GLOSSARY } from "@/lib/glossary";
import { TierBadge } from "@/components/ui/TierBadge";
import { OrgSwitcher } from "@/components/OrgSwitcher";
import { useAuth } from "@/lib/auth-context";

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

  async function handleLogout() {
    await logout();
    router.push("/login");
  }

  return (
    <header className="h-14 bg-white border-b border-gray-200 flex items-center justify-between px-4 sm:px-6 flex-shrink-0">
      {/* Left: Hamburger (mobile) + Org name */}
      <div className="flex items-center gap-3">
        {/* Hamburger button — visible only on < lg */}
        <button
          type="button"
          onClick={onMenuOpen}
          aria-label="Menü öffnen"
          aria-expanded={menuOpen}
          aria-controls="app-sidebar-drawer"
          className="lg:hidden p-2 rounded-md text-gray-500 hover:text-gray-700 hover:bg-gray-100 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta min-h-[44px] min-w-[44px] flex items-center justify-center"
        >
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>

        {org ? (
          <>
            <span className="font-semibold text-gray-800 text-sm truncate max-w-[40vw] sm:max-w-[260px]" title={org.name}>{org.name}</span>
            <span className="hidden sm:inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-petrol-50 text-petrol-700 border border-petrol-200 shrink-0">
              Prüfteil {org.pruefteil}
              <InfoTooltip
                placement="bottom"
                text={org.pruefteil === "1a" ? GLOSSARY.Pruefteil1a : GLOSSARY.Pruefteil1b}
              />
            </span>
            <span className="hidden sm:contents">
              <TierBadge org={org} />
            </span>
            <OrgSwitcher />
          </>
        ) : (
          <span className="text-gray-400 text-sm">Wird geladen …</span>
        )}
      </div>

      {/* Right: User */}
      <div className="flex items-center gap-2">
        <span className="hidden sm:inline text-sm text-gray-600">
          {user.first_name} {user.last_name}
        </span>
        <span className="hidden sm:inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-gray-600">
          {roleLabel(user.role)}
        </span>
        <button
          type="button"
          onClick={handleLogout}
          className="inline-flex items-center gap-1.5 ml-1 px-2.5 py-1.5 rounded-md text-sm text-gray-600 hover:text-gray-900 hover:bg-gray-100 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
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
