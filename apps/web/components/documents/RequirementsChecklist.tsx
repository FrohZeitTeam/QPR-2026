"use client";

import { useState } from "react";
import type { DocRequirement } from "@/lib/types";

interface Props {
  requirements: DocRequirement[];
  /** Lokaler Speicherschlüssel für den Abhak-Status (z. B. slot_key/doc_id). */
  storageKey?: string;
}

/**
 * Anforderungs-Checkliste zum Selbst-Prüfen, ob ein (eigenes oder generiertes)
 * Dokument den MD-Ansprüchen genügt. Abhaken ist rein lokal (localStorage) —
 * ein Hilfsmittel, kein verbindlicher Status.
 */
export function RequirementsChecklist({ requirements, storageKey }: Props) {
  const lsKey = storageKey ? `qpr.reqcheck.${storageKey}` : null;
  const [checked, setChecked] = useState<Record<number, boolean>>(() => {
    if (!lsKey || typeof window === "undefined") return {};
    try {
      return JSON.parse(window.localStorage.getItem(lsKey) || "{}");
    } catch {
      return {};
    }
  });

  function toggle(i: number) {
    setChecked((prev) => {
      const next = { ...prev, [i]: !prev[i] };
      if (lsKey && typeof window !== "undefined") {
        try {
          window.localStorage.setItem(lsKey, JSON.stringify(next));
        } catch {
          /* ignore quota */
        }
      }
      return next;
    });
  }

  if (!requirements || requirements.length === 0) return null;

  const done = requirements.filter((_, i) => checked[i]).length;

  return (
    <div className="mt-2 rounded-md border border-gray-200 bg-gray-50 p-3">
      <p className="text-[11px] font-semibold text-gray-600 mb-2">
        Anforderungen (Self-Check) — {done}/{requirements.length} geprüft
      </p>
      <ul className="space-y-1.5">
        {requirements.map((r, i) => (
          <li key={i} className="flex items-start gap-2 text-xs text-gray-700">
            <input
              type="checkbox"
              checked={!!checked[i]}
              onChange={() => toggle(i)}
              className="mt-0.5 h-3.5 w-3.5 rounded border-gray-300 text-[#2E86C1] focus:ring-[#2E86C1]"
            />
            <span className={checked[i] ? "line-through text-gray-400" : ""}>
              {r.text}
              {r.pn && (
                <span
                  className="ml-1 inline-flex items-center rounded bg-amber-100 px-1 text-[10px] font-medium text-amber-700"
                  title="Nur mit echten Betriebs-/Patientendaten erfüllbar — vom Dienst beizubringen"
                >
                  Praxisnachweis
                </span>
              )}
              {r.norm && (
                <span className="ml-1 text-[10px] text-gray-400">({r.norm})</span>
              )}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
