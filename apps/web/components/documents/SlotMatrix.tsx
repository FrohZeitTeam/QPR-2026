"use client";

import type { MappeSlot } from "@/lib/types";
import { qbLabel } from "@/lib/qb-labels";
import { SlotCard } from "./SlotCard";

interface SlotMatrixProps {
  slots: MappeSlot[];
  onChanged: () => void;
}

export function SlotMatrix({ slots, onChanged }: SlotMatrixProps) {
  // Nach QB gruppieren, Reihenfolge der QBs stabil (QB1..QB5, dann Rest)
  const groups = new Map<string, MappeSlot[]>();
  for (const slot of slots) {
    const list = groups.get(slot.qb_key) ?? [];
    list.push(slot);
    groups.set(slot.qb_key, list);
  }
  const qbKeys = Array.from(groups.keys()).sort();

  if (slots.length === 0) {
    return (
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-10 text-center text-sm text-gray-500">
        Keine Slots definiert.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {qbKeys.map((qbKey) => {
        const qbSlots = groups.get(qbKey)!;
        const fulfilled = qbSlots.filter(
          (s) => s.status === "freigegeben" || s.status === "laeuft_ab"
        ).length;
        const required = qbSlots.filter((s) => s.required).length;
        return (
          <section key={qbKey}>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold text-petrol-800">{qbLabel(qbKey)}</h3>
              <span className="text-xs tabular-nums text-gray-400">
                {fulfilled}/{required} freigegeben
              </span>
            </div>
            <div className="space-y-2">
              {qbSlots.map((slot) => (
                <SlotCard key={slot.slot_key} slot={slot} onChanged={onChanged} />
              ))}
            </div>
          </section>
        );
      })}
    </div>
  );
}
