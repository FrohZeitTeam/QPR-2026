"use client";

import type { Org, User } from "@/lib/types";
import { roleLabel } from "@/lib/qb-labels";
import { InfoTooltip } from "@/components/ui/InfoTooltip";
import { GLOSSARY } from "@/lib/glossary";
import { TierBadge } from "@/components/ui/TierBadge";

interface AppTopbarProps {
  org: Org | null;
  user: User;
  /** Mobile: callback to open the sidebar drawer */
  onMenuOpen?: () => void;
  /** Mobile: whether the sidebar drawer is open (for aria-expanded) */
  menuOpen?: boolean;
}

export function AppTopbar({ org, user, onMenuOpen, menuOpen = false }: AppTopbarProps) {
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
          className="lg:hidden p-2 rounded-md text-gray-500 hover:text-gray-700 hover:bg-gray-100 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E86C1] min-h-[44px] min-w-[44px] flex items-center justify-center"
        >
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>

        {org ? (
          <>
            <span className="font-semibold text-gray-800 text-sm">{org.name}</span>
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-[#eaf0f6] text-[#1A5276] border border-[#a1c3df]">
              Prüfteil {org.pruefteil}
              <InfoTooltip
                text={org.pruefteil === "1a" ? GLOSSARY.Pruefteil1a : GLOSSARY.Pruefteil1b}
              />
            </span>
            <TierBadge org={org} />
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
        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-gray-600">
          {roleLabel(user.role)}
        </span>
      </div>
    </header>
  );
}
