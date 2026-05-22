"use client";

import type { MappeCoverage, CoverageByQb, AmpelValue } from "@/lib/types";
import { AmpelBadge } from "@/components/ui/Ampel";
import { qbLabel } from "@/lib/qb-labels";

// ─── Helpers ────────────────────────────────────────────────────────────────

/** Ampel-Stufe je QB-Coverage. */
function qbAmpel(qb: CoverageByQb): AmpelValue {
  if (qb.slots_required === 0) return "n/a";
  if (qb.coverage_percent >= 100) return "gruen";
  if (qb.coverage_percent > 0) return "gelb";
  return "rot";
}

// ─── Progress ring ────────────────────────────────────────────────────────────

interface RingProps {
  percent: number;
  draftPercent: number;
}

function CoverageRing({ percent, draftPercent }: RingProps) {
  const size = 132;
  const stroke = 12;
  const r = (size - stroke) / 2;
  const circ = 2 * Math.PI * r;
  const clamp = (n: number) => Math.max(0, Math.min(100, n));
  const pct = clamp(percent);
  const draftPct = clamp(Math.max(draftPercent, percent)); // Entwurf-Ring umfasst freigegeben

  const color = pct >= 100 ? "#2e8b57" : pct > 0 ? "#2e86c1" : "#d1d5db";

  return (
    <div className="relative flex-shrink-0" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        {/* Track */}
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#eef2f6" strokeWidth={stroke} />
        {/* Entwurf-Fortschritt (heller) */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="#cfe3f2"
          strokeWidth={stroke}
          strokeDasharray={circ}
          strokeDashoffset={circ - (draftPct / 100) * circ}
          strokeLinecap="round"
        />
        {/* Freigegeben-Fortschritt */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeDasharray={circ}
          strokeDashoffset={circ - (pct / 100) * circ}
          strokeLinecap="round"
          className="transition-all duration-500"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-2xl font-bold tabular-nums text-petrol-800">{Math.round(pct)}%</span>
        <span className="text-[11px] text-gray-400">vollständig</span>
      </div>
    </div>
  );
}

// ─── Warning chip lists ────────────────────────────────────────────────────────

interface ChipListProps {
  title: string;
  count: number;
  items: { key: string; label: string; sub?: string }[];
  tone: "red" | "yellow" | "blue" | "gray";
  emptyHint: string;
  onItemClick?: (key: string) => void;
}

function ChipList({ title, count, items, tone, emptyHint, onItemClick }: ChipListProps) {
  const toneClass: Record<ChipListProps["tone"], string> = {
    red: "bg-red-50 border-red-200 text-red-800",
    yellow: "bg-yellow-50 border-yellow-200 text-yellow-800",
    blue: "bg-blue-50 border-blue-200 text-blue-800",
    gray: "bg-gray-50 border-gray-200 text-gray-700",
  };
  const badgeClass: Record<ChipListProps["tone"], string> = {
    red: "bg-red-100 text-red-800",
    yellow: "bg-yellow-100 text-yellow-800",
    blue: "bg-blue-100 text-blue-800",
    gray: "bg-gray-200 text-gray-700",
  };

  return (
    <div className={`rounded-lg border p-3 ${toneClass[tone]}`}>
      <div className="flex items-center gap-2 mb-2">
        <span className="text-sm font-semibold">{title}</span>
        <span className={`inline-flex items-center justify-center min-w-5 h-5 px-1.5 rounded-full text-xs font-bold tabular-nums ${badgeClass[tone]}`}>
          {count}
        </span>
      </div>
      {items.length === 0 ? (
        <p className="text-xs opacity-70">{emptyHint}</p>
      ) : (
        <ul className="space-y-1">
          {items.slice(0, 6).map((it) => (
            <li key={it.key} className="text-xs leading-snug">
              {onItemClick ? (
                <button
                  type="button"
                  onClick={() => onItemClick(it.key)}
                  className="text-left hover:underline"
                  title="Zum Slot springen"
                >
                  {it.label}
                  {it.sub && <span className="opacity-60"> · {it.sub}</span>}
                </button>
              ) : (
                <span>
                  {it.label}
                  {it.sub && <span className="opacity-60"> · {it.sub}</span>}
                </span>
              )}
            </li>
          ))}
          {items.length > 6 && (
            <li className="text-xs opacity-60">+ {items.length - 6} weitere</li>
          )}
        </ul>
      )}
    </div>
  );
}

// ─── CoverageHeader ─────────────────────────────────────────────────────────

interface CoverageHeaderProps {
  coverage: MappeCoverage;
  /** „Fehlt noch"-Slots (leere Pflicht-Slots) — aus den Slots abgeleitet. */
  missing: { slot_key: string; qb_key: string; title: string }[];
  /** „In Arbeit"-Slots (Entwurf/Eigendokument) — aus den Slots abgeleitet. */
  inProgress: { slot_key: string; qb_key: string; title: string }[];
  /** Klick auf einen Eintrag scrollt zum Slot. */
  onJumpToSlot?: (slotKey: string) => void;
}

export function CoverageHeader({ coverage, missing, inProgress, onJumpToSlot }: CoverageHeaderProps) {
  const { overall, by_qb, warnings } = coverage;

  const expiringItems = [
    ...warnings.expired.map((w) => ({
      key: w.slot_key,
      label: `${w.title} (abgelaufen)`,
      sub: qbLabel(w.qb_key).replace(/ –.*$/, ""),
    })),
    ...warnings.expiring_soon.map((w) => ({
      key: w.slot_key,
      label: w.title,
      sub: qbLabel(w.qb_key).replace(/ –.*$/, ""),
    })),
  ];
  const expiringCount = warnings.expired.length + warnings.expiring_soon.length;

  return (
    <div className="bg-white rounded-xl border border-petrol-700/20 shadow-sm p-5 space-y-5">
      {/* ── Top: Ring + per-QB ampels ──────────────────────────────────────── */}
      <div className="flex flex-col lg:flex-row gap-6 items-center lg:items-start">
        <div className="flex items-center gap-4">
          <CoverageRing percent={overall.coverage_percent} draftPercent={overall.draft_coverage_percent} />
          <div className="text-sm text-gray-600 space-y-1">
            <p className="text-base font-semibold text-gray-900">
              Mappe zu {Math.round(overall.coverage_percent)} % vollständig
            </p>
            <p className="tabular-nums">
              <strong className="text-ampel-gruen">{overall.slots_fulfilled}</strong>
              {" von "}
              <strong>{overall.slots_required}</strong> Pflicht-Slots freigegeben
            </p>
            {overall.slots_in_progress > 0 && (
              <>
                <p className="tabular-nums text-gray-500">
                  {overall.slots_in_progress} in Arbeit (inkl. Entwurf {Math.round(overall.draft_coverage_percent)} %)
                </p>
                <p className="text-xs text-gray-400">
                  Entwürfe zählen erst nach Freigabe als erfüllt.
                </p>
              </>
            )}
          </div>
        </div>

        <div className="flex-1 w-full">
          <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
            Qualitätsbereiche
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {by_qb.map((qb) => (
              <div
                key={qb.qb_key}
                className="flex items-center gap-2 rounded-lg border border-gray-100 bg-gray-50 px-3 py-2"
              >
                <AmpelBadge value={qbAmpel(qb)} size="sm" showLabel={false} score={null} />
                <span className="text-xs font-medium text-gray-700 flex-1 truncate" title={qbLabel(qb.qb_key)}>
                  {qbLabel(qb.qb_key)}
                </span>
                <span className="text-xs tabular-nums text-gray-500 flex-shrink-0">
                  {qb.slots_fulfilled}/{qb.slots_required}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ── Bottom: three lists ────────────────────────────────────────────── */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        <ChipList
          title="Fehlt noch"
          count={missing.length}
          items={missing.map((m) => ({
            key: m.slot_key,
            label: m.title,
            sub: qbLabel(m.qb_key).replace(/ –.*$/, ""),
          }))}
          tone="red"
          emptyHint="Keine offenen Pflicht-Slots."
          onItemClick={onJumpToSlot}
        />
        <ChipList
          title="Läuft ab / abgelaufen"
          count={expiringCount}
          items={expiringItems}
          tone="yellow"
          emptyHint="Keine ablaufenden Nachweise."
          onItemClick={onJumpToSlot}
        />
        <ChipList
          title="In Arbeit"
          count={inProgress.length}
          items={inProgress.map((m) => ({
            key: m.slot_key,
            label: m.title,
            sub: qbLabel(m.qb_key).replace(/ –.*$/, ""),
          }))}
          tone="blue"
          emptyHint="Keine Entwürfe in Arbeit."
          onItemClick={onJumpToSlot}
        />
      </div>
    </div>
  );
}
