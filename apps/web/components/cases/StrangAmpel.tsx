"use client";

import type { StrangResult } from "@/lib/types";
import { AMPEL_DOT, AMPEL_LABEL } from "./constants";

const STRANG_LABEL: Record<string, string> = {
  ergebnisqualitaet: "Ergebnisqualität",
  schutz: "Schutz (beschreibend)",
  info: "Hinweise",
};

const STRANG_HINT: Record<string, string> = {
  ergebnisqualitaet:
    "A/B/C/D-Denken. Selbsteinschätzung – keine MD-Bewertung, keine Note.",
  schutz: "Beschreibend, ausdrücklich nicht benotet (QB4).",
  info: "Weiche Hinweise, ändern die Ergebnis-Ampel nicht.",
};

export function StrangAmpel({
  straenge,
}: {
  straenge: Record<string, StrangResult>;
}) {
  const order = ["ergebnisqualitaet", "schutz", "info"];
  return (
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
      {order
        .filter((k) => straenge[k])
        .map((k) => {
          const sr = straenge[k];
          return (
            <div
              key={k}
              className="bg-white rounded-lg border border-gray-200 p-4"
            >
              <div className="flex items-center gap-2">
                <span
                  className={`w-3.5 h-3.5 rounded-full ${
                    AMPEL_DOT[sr.ampel] ?? "bg-gray-300"
                  }`}
                />
                <span className="text-sm font-semibold text-gray-700">
                  {STRANG_LABEL[k] ?? k}
                </span>
              </div>
              <p className="text-xs text-gray-500 mt-1">
                {AMPEL_LABEL[sr.ampel] ?? sr.ampel}
              </p>
              <p className="text-[11px] text-gray-400 mt-2">{STRANG_HINT[k]}</p>
            </div>
          );
        })}
    </div>
  );
}
