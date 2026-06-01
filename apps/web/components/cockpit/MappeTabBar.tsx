"use client";

/**
 * MappeTabBar — Tab-Switch zwischen "Editor" und "Snapshots (N)".
 *
 * Folgt dem Mockup `cockpit-mappe.astro`: aktive Tab bekommt eine
 * 3px Petrol-Unterstreichung und weissen Hintergrund.
 */

import { cn } from "@/lib/cn";

export type MappeTab = "editor" | "snapshots";

interface MappeTabBarProps {
  active: MappeTab;
  onChange: (tab: MappeTab) => void;
  snapshotCount: number;
}

export function MappeTabBar({ active, onChange, snapshotCount }: MappeTabBarProps) {
  return (
    <div
      role="tablist"
      aria-label="Mappen-Werkzeuge"
      className="flex border-b border-petrol-100 bg-gray-50"
    >
      <button
        role="tab"
        type="button"
        aria-selected={active === "editor"}
        onClick={() => onChange("editor")}
        className={cn(
          "cursor-pointer border-b-[3px] px-5 py-3 text-sm font-medium transition-colors",
          active === "editor"
            ? "border-petrol-600 bg-white font-semibold text-petrol-700"
            : "border-transparent text-gray-500 hover:bg-white/60",
        )}
      >
        Editor
      </button>
      <button
        role="tab"
        type="button"
        aria-selected={active === "snapshots"}
        onClick={() => onChange("snapshots")}
        className={cn(
          "inline-flex cursor-pointer items-center gap-1.5 border-b-[3px] px-5 py-3 text-sm font-medium transition-colors",
          active === "snapshots"
            ? "border-petrol-600 bg-white font-semibold text-petrol-700"
            : "border-transparent text-gray-500 hover:bg-white/60",
        )}
      >
        Snapshots
        <span className="rounded-full bg-petrol-50 px-1.5 py-0.5 text-[11px] font-semibold text-petrol-700">
          {snapshotCount}
        </span>
      </button>
    </div>
  );
}
