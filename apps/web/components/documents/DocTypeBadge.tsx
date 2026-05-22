"use client";

import { DOC_TYPE_LABELS } from "./constants";

interface DocTypeBadgeProps {
  docType: string;
}

export function DocTypeBadge({ docType }: DocTypeBadgeProps) {
  const label = DOC_TYPE_LABELS[docType] ?? docType;
  return (
    <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-petrol-50 text-petrol-700 border border-petrol-200">
      {label}
    </span>
  );
}
