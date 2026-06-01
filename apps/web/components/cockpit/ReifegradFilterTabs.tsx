"use client";

/**
 * ReifegradFilterTabs — Tab-Bar mit "Alle / Freigegeben / In Review / Tier-A nur".
 *
 * Aktive Tab ist petrol-Fuellung, inaktive sind transparent. Jeder Tab traegt
 * eine Counter-Pille rechts vom Label. Der State lebt im Parent (Dashboard);
 * diese Komponente ist rein praesentativ + onChange.
 */

export type ReifegradTab = "alle" | "freigegeben" | "review" | "tier-a";

interface ReifegradFilterTabsProps {
  active: ReifegradTab;
  onChange: (next: ReifegradTab) => void;
  counts: Record<ReifegradTab, number>;
}

const TABS: { key: ReifegradTab; label: string }[] = [
  { key: "alle", label: "Alle" },
  { key: "freigegeben", label: "Freigegeben" },
  { key: "review", label: "In Review" },
  { key: "tier-a", label: "Tier-A nur" },
];

export function ReifegradFilterTabs({
  active,
  onChange,
  counts,
}: ReifegradFilterTabsProps) {
  return (
    <div role="tablist" aria-label="Reifegrad-Filter" className="flex flex-wrap gap-1" data-tour="reifegrad-filter">
      {TABS.map((t) => {
        const isActive = active === t.key;
        return (
          <button
            key={t.key}
            type="button"
            role="tab"
            aria-selected={isActive}
            onClick={() => onChange(t.key)}
            className={`inline-flex items-center gap-1.5 rounded-full border px-4 py-1.5 text-sm font-medium transition-colors ${
              isActive
                ? "border-petrol-700 bg-petrol-700 text-white"
                : "border-transparent text-gray-600 hover:bg-petrol-50 hover:text-petrol-700"
            }`}
          >
            <span>{t.label}</span>
            <span
              className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                isActive ? "bg-white/20 text-white" : "bg-gray-100 text-gray-600"
              }`}
            >
              {counts[t.key]}
            </span>
          </button>
        );
      })}
    </div>
  );
}
