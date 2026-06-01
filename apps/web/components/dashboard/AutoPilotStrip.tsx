"use client";

/**
 * AutoPilotStrip — 4-Col Status-Tiles mit laufenden Routinen
 * (DGUV-Aushaenge, Weiterbildung, Update-Push, Voice-Memo).
 *
 * Aktuell statische Werte (Mockup-Treue); spaetere Iteration zieht
 * die Werte aus /api/cockpit/autopilot.
 */

export interface AutoPilotTile {
  label: string;
  value: string;
  tone: "green" | "amber" | "grey";
  icon: string;
}

const DEFAULT_TILES: AutoPilotTile[] = [
  { label: "DGUV-Aushaenge", value: "naechste Generierung in 1 Monat", tone: "green", icon: "📋" },
  { label: "Weiterbildung", value: "1 Frist laeuft naechsten Monat ab", tone: "amber", icon: "🎓" },
  { label: "Update-Push", value: "Aktuell — 0 ungelesen", tone: "green", icon: "🔔" },
  { label: "Voice-Memo", value: "letzte vor 8 Tagen", tone: "grey", icon: "🎙️" },
];

const STATUS_DOT: Record<AutoPilotTile["tone"], string> = {
  green: "bg-green-500",
  amber: "bg-amber-500",
  grey: "bg-gray-300",
};

const BORDER_LEFT: Record<AutoPilotTile["tone"], string> = {
  green: "border-l-green-500",
  amber: "border-l-amber-500",
  grey: "border-l-gray-300",
};

interface Props {
  tiles?: AutoPilotTile[];
}

export function AutoPilotStrip({ tiles = DEFAULT_TILES }: Props) {
  return (
    <section className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
      <div className="flex items-baseline justify-between mb-3.5">
        <h2 className="text-xl font-bold text-petrol-900 m-0">Auto-Pilot</h2>
        <span className="text-xs text-gray-400">laufende Routinen</span>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3.5">
        {tiles.map((tile) => (
          <div
            key={tile.label}
            className={`relative p-3.5 rounded-lg bg-gray-50 border border-gray-200 border-l-[3px] ${BORDER_LEFT[tile.tone]}`}
          >
            <div className="text-xl mb-1.5">{tile.icon}</div>
            <div className="text-[0.6875rem] font-bold uppercase tracking-wider text-gray-600 mb-1">
              {tile.label}
            </div>
            <div className="text-xs font-semibold text-petrol-900 leading-relaxed">
              {tile.value}
            </div>
            <span
              className={`absolute top-3.5 right-3.5 w-2.5 h-2.5 rounded-full ${STATUS_DOT[tile.tone]}`}
              aria-hidden="true"
            />
          </div>
        ))}
      </div>
    </section>
  );
}
