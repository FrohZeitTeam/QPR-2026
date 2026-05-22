"use client";

import type { AnswerStatus } from "@/lib/types";

// ─── Config ───────────────────────────────────────────────────────────────────

export const STATUS_CONFIG: Record<
  AnswerStatus,
  { label: string; shortLabel: string; colorClass: string; selectedClass: string; ringClass: string }
> = {
  erfuellt: {
    label: "Erfüllt",
    shortLabel: "Erfüllt",
    colorClass: "text-green-700",
    selectedClass: "bg-green-100 border-green-500 text-green-800",
    ringClass: "ring-green-400",
  },
  teilweise: {
    label: "Teilweise",
    shortLabel: "Teilw.",
    colorClass: "text-yellow-700",
    selectedClass: "bg-yellow-100 border-yellow-500 text-yellow-800",
    ringClass: "ring-yellow-400",
  },
  offen: {
    label: "Offen",
    shortLabel: "Offen",
    colorClass: "text-red-700",
    selectedClass: "bg-red-100 border-red-500 text-red-800",
    ringClass: "ring-red-400",
  },
  nicht_zutreffend: {
    label: "Nicht zutreffend",
    shortLabel: "n.z.",
    colorClass: "text-gray-500",
    selectedClass: "bg-gray-100 border-gray-400 text-gray-700",
    ringClass: "ring-gray-300",
  },
};

const STATUS_ORDER: AnswerStatus[] = [
  "erfuellt",
  "teilweise",
  "offen",
  "nicht_zutreffend",
];

// ─── Props ────────────────────────────────────────────────────────────────────

interface StatusSelectorProps {
  value: AnswerStatus | null;
  onChange: (status: AnswerStatus) => void;
  disabled?: boolean;
}

// ─── Component ────────────────────────────────────────────────────────────────

export function StatusSelector({ value, onChange, disabled }: StatusSelectorProps) {
  return (
    <div className="flex flex-wrap gap-1.5" role="group" aria-label="Status auswählen">
      {STATUS_ORDER.map((status) => {
        const cfg = STATUS_CONFIG[status];
        const isSelected = value === status;
        return (
          <button
            key={status}
            type="button"
            disabled={disabled}
            onClick={() => onChange(status)}
            aria-pressed={isSelected}
            title={
              status === "nicht_zutreffend"
                ? "Wählen, wenn dieser Prüfpunkt für Ihren Dienst strukturell nicht relevant ist. (n.z. wird aus dem Score-Nenner ausgeschlossen.)"
                : undefined
            }
            className={`
              px-3 py-1 rounded border text-xs font-medium transition-all
              focus:outline-none focus:ring-2 focus:ring-offset-1 ${cfg.ringClass}
              disabled:opacity-50 disabled:cursor-not-allowed
              ${
                isSelected
                  ? `${cfg.selectedClass} border-2 shadow-sm`
                  : "bg-white border-gray-200 text-gray-600 hover:border-gray-400 hover:bg-gray-50"
              }
            `}
          >
            {cfg.label}
          </button>
        );
      })}
    </div>
  );
}
