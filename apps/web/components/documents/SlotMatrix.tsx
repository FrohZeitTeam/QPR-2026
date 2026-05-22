"use client";

import { useEffect, useState } from "react";
import type { MappeSlot } from "@/lib/types";
import { qbLabel } from "@/lib/qb-labels";
import { SlotCard } from "./SlotCard";

interface SlotMatrixProps {
  slots: MappeSlot[];
  onChanged: () => void;
  /** Slot, der angesprungen werden soll → zugehöriger Bereich öffnet + scrollt. */
  focusSlot?: string | null;
}

export function SlotMatrix({ slots, onChanged, focusSlot }: SlotMatrixProps) {
  // Nach QB gruppieren, Reihenfolge der QBs stabil (QB1..QB5, dann Rest)
  const groups = new Map<string, MappeSlot[]>();
  for (const slot of slots) {
    const list = groups.get(slot.qb_key) ?? [];
    list.push(slot);
    groups.set(slot.qb_key, list);
  }
  const qbKeys = Array.from(groups.keys()).sort();

  // Akkordeon: standardmäßig nur der erste Bereich offen → kurze Seite.
  const [open, setOpen] = useState<Set<string>>(() => new Set(qbKeys.slice(0, 1)));
  function toggle(qb: string) {
    setOpen((prev) => {
      const next = new Set(prev);
      if (next.has(qb)) next.delete(qb);
      else next.add(qb);
      return next;
    });
  }

  // „Lücke anspringen": passenden Bereich öffnen und hinscrollen.
  useEffect(() => {
    if (!focusSlot) return;
    const target = slots.find((s) => s.slot_key === focusSlot);
    if (!target) return;
    setOpen((prev) => new Set(prev).add(target.qb_key));
    requestAnimationFrame(() => {
      document
        .getElementById(`slot-${focusSlot}`)
        ?.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  }, [focusSlot, slots]);

  if (slots.length === 0) {
    return (
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-10 text-center text-sm text-gray-500">
        Keine Slots definiert.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {qbKeys.map((qbKey) => {
        const qbSlots = groups.get(qbKey)!;
        const fulfilled = qbSlots.filter(
          (s) => s.status === "freigegeben" || s.status === "laeuft_ab"
        ).length;
        const required = qbSlots.filter((s) => s.required).length;
        const isOpen = open.has(qbKey);
        const allDone = required > 0 && fulfilled >= required;
        return (
          <section
            key={qbKey}
            className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden"
          >
            <button
              type="button"
              onClick={() => toggle(qbKey)}
              aria-expanded={isOpen}
              className="w-full flex items-center gap-3 px-4 py-3 text-left hover:bg-gray-50 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
            >
              <h3 className="text-sm font-semibold text-petrol-800 flex-1 min-w-0">
                {qbLabel(qbKey)}
              </h3>
              <span
                className={`text-xs tabular-nums px-1.5 py-0.5 rounded shrink-0 ${
                  allDone ? "text-green-700 bg-green-50" : "text-gray-500 bg-gray-100"
                }`}
              >
                {fulfilled}/{required} freigegeben
              </span>
              <svg
                className={`w-4 h-4 text-gray-400 shrink-0 transition-transform ${isOpen ? "rotate-180" : ""}`}
                fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}
              >
                <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
              </svg>
            </button>
            {isOpen && (
              <div className="px-4 pb-4 pt-1 border-t border-gray-100 space-y-2">
                {qbSlots.map((slot) => (
                  <SlotCard key={slot.slot_key} slot={slot} onChanged={onChanged} />
                ))}
              </div>
            )}
          </section>
        );
      })}
    </div>
  );
}
