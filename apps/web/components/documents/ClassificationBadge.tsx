"use client";

import { classificationLabel, classificationTooltip } from "@/lib/generator-labels";

interface ClassificationBadgeProps {
  classification: string;
}

/**
 * Zeigt die Vorlage-Klassifikation als nutzerfreundliches Badge mit Info-Tooltip an.
 */
export function ClassificationBadge({ classification }: ClassificationBadgeProps) {
  const label = classificationLabel(classification);
  const tooltip = classificationTooltip(classification);

  const isKI = classification === "KI" || classification === "HYBRID";

  return (
    <span className="inline-flex items-center gap-1">
      <span
        className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${
          isKI
            ? "bg-amber-50 text-amber-700 border-amber-200"
            : "bg-[#eaf0f6] text-[#1A5276] border-[#a1c3df]"
        }`}
      >
        {label}
      </span>
      {tooltip && (
        <span className="relative group">
          <button
            type="button"
            aria-label={`Information zu: ${label}`}
            className="flex items-center justify-center w-4 h-4 rounded-full bg-gray-200 text-gray-500 hover:bg-gray-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E86C1] transition-colors text-xs font-bold leading-none"
          >
            ?
          </button>
          {/* Tooltip */}
          <span
            role="tooltip"
            className="pointer-events-none absolute bottom-full left-1/2 -translate-x-1/2 mb-2 z-50 w-64 rounded-lg bg-gray-900 text-white text-xs px-3 py-2 leading-relaxed shadow-lg opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity"
          >
            {tooltip}
            {/* Arrow */}
            <span className="absolute top-full left-1/2 -translate-x-1/2 border-4 border-transparent border-t-gray-900" />
          </span>
        </span>
      )}
    </span>
  );
}
