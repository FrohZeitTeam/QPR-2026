"use client";

/**
 * DokumenteTabBar — 4-Tab-Navigation für die neue Dokumente-Page.
 *
 * Tabs:
 *   - atlas:      Atlas-Vorlagen (read-only Templates aus apps/backend/atlas/templates)
 *   - generated:  Generierte Dokumente (Phase-1-4 QPR-Pfad — bisherige Behavior)
 *   - uploads:    Eigene Uploads (Batch-Upload + Org-Files)
 *   - drafts:     Drafts im Editor (document_template_drafts-Tabelle)
 *
 * Counter werden vom Parent gereicht; ein Counter mit Wert null = lädt noch.
 */

export type DokumenteTabKey = "atlas" | "generated" | "uploads" | "drafts";

export interface DokumenteTabBarCounts {
  atlas: number | null;
  generated: number | null;
  uploads: number | null;
  drafts: number | null;
}

interface DokumenteTabBarProps {
  active: DokumenteTabKey;
  onChange: (next: DokumenteTabKey) => void;
  counts: DokumenteTabBarCounts;
}

interface TabDef {
  key: DokumenteTabKey;
  label: string;
  testid: string;
}

const TABS: TabDef[] = [
  { key: "atlas", label: "Atlas-Vorlagen", testid: "tab-atlas" },
  { key: "generated", label: "Generierte Dokumente", testid: "tab-generated" },
  { key: "uploads", label: "Eigene Uploads", testid: "tab-uploads" },
  { key: "drafts", label: "Drafts im Editor", testid: "tab-drafts" },
];

function renderCount(value: number | null): string {
  if (value === null) return "…";
  return String(value);
}

export function DokumenteTabBar({ active, onChange, counts }: DokumenteTabBarProps) {
  return (
    <div className="border-b border-gray-200 flex gap-6 overflow-x-auto" role="tablist" data-tour="dokumente-tabs">
      {TABS.map((t) => {
        const isActive = active === t.key;
        const c = counts[t.key];
        return (
          <button
            key={t.key}
            role="tab"
            aria-selected={isActive}
            onClick={() => onChange(t.key)}
            data-testid={t.testid}
            className={`pb-2 text-sm font-medium border-b-2 transition-colors whitespace-nowrap ${
              isActive
                ? "border-petrol-700 text-petrol-700"
                : "border-transparent text-gray-500 hover:text-gray-700"
            }`}
          >
            {t.label}{" "}
            <span className={`ml-0.5 ${isActive ? "text-petrol-700/70" : "text-gray-400"}`}>
              ({renderCount(c)})
            </span>
          </button>
        );
      })}
    </div>
  );
}
