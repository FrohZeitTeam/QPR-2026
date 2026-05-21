"use client";

import type { Org, User } from "@/lib/types";
import { roleLabel } from "@/lib/qb-labels";

interface AppTopbarProps {
  org: Org | null;
  user: User;
}

export function AppTopbar({ org, user }: AppTopbarProps) {
  return (
    <header className="h-14 bg-white border-b border-gray-200 flex items-center justify-between px-6 flex-shrink-0">
      {/* Left: Org name */}
      <div className="flex items-center gap-3">
        {org ? (
          <>
            <span className="font-semibold text-gray-800 text-sm">{org.name}</span>
            <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-[#eaf0f6] text-[#1A5276] border border-[#a1c3df]">
              Prüfteil {org.pruefteil}
            </span>
          </>
        ) : (
          <span className="text-gray-400 text-sm">Wird geladen …</span>
        )}
      </div>

      {/* Right: User */}
      <div className="flex items-center gap-2">
        <span className="text-sm text-gray-600">
          {user.first_name} {user.last_name}
        </span>
        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-gray-600">
          {roleLabel(user.role)}
        </span>
      </div>
    </header>
  );
}
