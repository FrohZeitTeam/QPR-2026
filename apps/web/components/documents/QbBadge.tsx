"use client";

import { QB_LABELS } from "./constants";

interface QbBadgeProps {
  qbKey: string | null;
}

const QB_COLORS: Record<string, string> = {
  QB1: "bg-blue-100 text-blue-800",
  QB2: "bg-purple-100 text-purple-800",
  QB3: "bg-orange-100 text-orange-800",
  QB4: "bg-teal-100 text-teal-800",
  QB5: "bg-green-100 text-green-800",
};

export function QbBadge({ qbKey }: QbBadgeProps) {
  if (!qbKey) {
    return (
      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-gray-500">
        –
      </span>
    );
  }

  const shortLabel = qbKey; // e.g. "QB1"
  const colorClass = QB_COLORS[qbKey] ?? "bg-gray-100 text-gray-700";
  const fullLabel = QB_LABELS[qbKey];

  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold ${colorClass}`}
      title={fullLabel}
    >
      {shortLabel}
    </span>
  );
}
