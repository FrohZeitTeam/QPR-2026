"use client";

import type { SeverityType } from "@/lib/types";
import { SEVERITY_LABELS } from "./constants";

interface SeverityBadgeProps {
  severity: SeverityType;
  size?: "sm" | "md";
}

const SEVERITY_STYLES: Record<SeverityType, string> = {
  niedrig: "bg-green-100 text-green-800",
  mittel: "bg-yellow-100 text-yellow-800",
  hoch: "bg-orange-100 text-orange-800",
  kritisch: "bg-red-100 text-red-800 font-semibold",
};

const SEVERITY_DOT: Record<SeverityType, string> = {
  niedrig: "bg-green-500",
  mittel: "bg-yellow-500",
  hoch: "bg-orange-500",
  kritisch: "bg-red-600",
};

export function SeverityBadge({ severity, size = "md" }: SeverityBadgeProps) {
  const label = SEVERITY_LABELS[severity] ?? severity;
  const styleClass = SEVERITY_STYLES[severity] ?? "bg-gray-100 text-gray-700";
  const dotClass = SEVERITY_DOT[severity] ?? "bg-gray-400";
  const padding = size === "sm" ? "px-1.5 py-0.5 text-xs" : "px-2.5 py-1 text-sm";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-medium ${padding} ${styleClass}`}
    >
      <span className={`w-2 h-2 rounded-full flex-shrink-0 ${dotClass}`} />
      {label}
    </span>
  );
}
