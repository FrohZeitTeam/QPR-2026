"use client";

import type { EventStatusType } from "@/lib/types";
import { STATUS_LABELS } from "./constants";

interface StatusBadgeProps {
  status: EventStatusType;
  size?: "sm" | "md";
}

const STATUS_STYLES: Record<EventStatusType, string> = {
  offen: "bg-blue-100 text-blue-800",
  in_bearbeitung: "bg-yellow-100 text-yellow-800",
  erledigt: "bg-green-100 text-green-800",
};

export function StatusBadge({ status, size = "md" }: StatusBadgeProps) {
  const label = STATUS_LABELS[status] ?? status;
  const styleClass = STATUS_STYLES[status] ?? "bg-gray-100 text-gray-700";
  const padding = size === "sm" ? "px-1.5 py-0.5 text-xs" : "px-2.5 py-1 text-sm";

  return (
    <span className={`inline-flex items-center rounded-full font-medium ${padding} ${styleClass}`}>
      {label}
    </span>
  );
}
