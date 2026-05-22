"use client";

import { docLifecycleConfig } from "@/lib/slot-labels";

interface DocStatusBadgeProps {
  /** Lebenszyklus-Status (entwurf|in_pruefung|freigegeben|abgelaufen|archiviert). */
  status: string;
  /** Versionsnummer; wenn gesetzt, wird „vN" angezeigt. */
  version?: number;
  className?: string;
}

/**
 * Status-Badge für den Dokument-Lebenszyklus inkl. optionaler Versionsnummer.
 */
export function DocStatusBadge({ status, version, className = "" }: DocStatusBadgeProps) {
  const cfg = docLifecycleConfig(status);
  return (
    <span className={`inline-flex items-center gap-1 ${className}`}>
      <span
        className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium ${cfg.badgeClass}`}
      >
        {cfg.label}
      </span>
      {typeof version === "number" && (
        <span
          className="inline-flex items-center px-1.5 py-0.5 rounded text-[11px] font-medium bg-gray-100 text-gray-500 tabular-nums"
          title={`Version ${version}`}
        >
          v{version}
        </span>
      )}
    </span>
  );
}
