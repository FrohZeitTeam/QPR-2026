"use client";

import type { AmpelValue, QbScoreDetail } from "@/lib/types";
import { AmpelBadge } from "@/components/ui/Ampel";

// ─── Props ────────────────────────────────────────────────────────────────────

interface QbTabItem {
  qbKey: string;
  qbTitle: string;
  score: QbScoreDetail | null;
  answeredCount: number;
  totalCount: number;
}

interface QbTabsProps {
  tabs: QbTabItem[];
  activeQb: string;
  onSelect: (qbKey: string) => void;
  /**
   * "sidebar" (default): vertical list, shown on the left on desktop.
   * "horizontal": compact horizontal scrollable strip for narrow viewports.
   */
  variant?: "sidebar" | "horizontal";
}

// ─── Component ────────────────────────────────────────────────────────────────

export function QbTabs({ tabs, activeQb, onSelect, variant = "sidebar" }: QbTabsProps) {
  if (variant === "horizontal") {
    return (
      <nav
        aria-label="Qualitätsbereiche"
        className="flex gap-2 overflow-x-auto pb-1 -mx-1 px-1 scrollbar-none"
        style={{ scrollbarWidth: "none" }}
      >
        {tabs.map((tab) => {
          const isActive = tab.qbKey === activeQb;
          const ampel: AmpelValue = (tab.score?.ampel as AmpelValue) ?? "n/a";
          const pct =
            tab.totalCount > 0
              ? Math.round((tab.answeredCount / tab.totalCount) * 100)
              : 0;

          return (
            <button
              key={tab.qbKey}
              type="button"
              onClick={() => onSelect(tab.qbKey)}
              className={`flex-shrink-0 flex items-center gap-2 px-3 py-2 rounded-lg border text-xs font-medium transition-colors min-h-[44px] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E86C1] ${
                isActive
                  ? "bg-[#eaf0f6] border-[#2E86C1] text-[#1A5276]"
                  : "bg-white border-gray-200 text-gray-600 hover:bg-gray-50 hover:border-gray-300"
              }`}
            >
              <span className="font-bold">{tab.qbKey}</span>
              <AmpelBadge value={ampel} size="sm" showLabel={false} />
              <span className="tabular-nums text-gray-500">{pct}%</span>
            </button>
          );
        })}
      </nav>
    );
  }

  // Sidebar (vertical) variant
  return (
    <nav className="flex flex-col gap-1" aria-label="Qualitätsbereiche">
      {tabs.map((tab) => {
        const isActive = tab.qbKey === activeQb;
        const ampel: AmpelValue = (tab.score?.ampel as AmpelValue) ?? "n/a";
        const pct =
          tab.totalCount > 0
            ? Math.round((tab.answeredCount / tab.totalCount) * 100)
            : 0;

        return (
          <button
            key={tab.qbKey}
            type="button"
            onClick={() => onSelect(tab.qbKey)}
            className={`w-full text-left px-3 py-3 rounded-md transition-colors border focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E86C1] ${
              isActive
                ? "bg-[#eaf0f6] border-[#2E86C1] text-[#1A5276]"
                : "bg-white border-gray-200 text-gray-700 hover:bg-gray-50 hover:border-gray-300"
            }`}
          >
            <div className="flex items-center justify-between gap-2 mb-1.5">
              <span className="text-xs font-bold uppercase tracking-wide">
                {tab.qbKey}
              </span>
              <AmpelBadge value={ampel} size="sm" showLabel={true} />
            </div>
            <p className="text-xs leading-snug line-clamp-2 mb-2 font-medium">
              {tab.qbTitle}
            </p>
            {/* Progress bar */}
            <div className="flex items-center gap-2">
              <div className="flex-1 h-1.5 bg-gray-200 rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all ${
                    pct === 100
                      ? "bg-[#2E8B57]"
                      : pct > 50
                      ? "bg-[#C6892A]"
                      : "bg-[#2E86C1]"
                  }`}
                  style={{ width: `${pct}%` }}
                />
              </div>
              <span className="text-xs text-gray-500 tabular-nums shrink-0">
                {tab.answeredCount}/{tab.totalCount}
              </span>
            </div>
          </button>
        );
      })}
    </nav>
  );
}
