"use client";

import type { MappeCoverage, CoverageByQb } from "@/lib/types";
import { qbLabel, qbInfo, type Pruefteil } from "@/lib/qb-labels";

// ─── Helpers ────────────────────────────────────────────────────────────────

/**
 * Zerlegt einen QB in drei Segmente (vollständig / in Arbeit / fehlend) aus den
 * realen status_counts. Vollständig = slots_fulfilled (deckt freigegeben +
 * läuft_ab). In Arbeit = entwurf + eigendokument. Fehlend = Rest (leer/abgelaufen).
 */
function qbSegments(qb: CoverageByQb) {
  const sc = qb.status_counts ?? {};
  const full = qb.slots_fulfilled;
  const prog = (sc.entwurf ?? 0) + (sc.eigendokument ?? 0);
  const miss = Math.max(0, qb.slots_required - full - prog);
  return { full, prog, miss, total: qb.slots_required };
}

/** QB-Kürzel aus dem amtlichen Titel ("QB 5 – …" → "QB 5"). */
function qbShort(qbKey: string): string {
  const m = qbLabel(qbKey).match(/^QB\s*\d+/);
  return m ? m[0] : qbKey;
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
  const pruefteil = (coverage.pruefteil as Pruefteil) ?? "1a";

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
          <div className="flex items-baseline gap-2 mb-3">
            <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wide">
              Mappen-Abdeckung je Qualitätsbereich
            </h3>
            <span className="text-xs text-gray-400 tabular-nums">
              {overall.slots_fulfilled} von {overall.slots_required} Soll-Einträgen vollständig
            </span>
          </div>
          {/* QB-Heatmap: pro Bereich Ampel-Segmente (vollständig / in Arbeit / fehlend) */}
          <div className="grid gap-3 grid-cols-2 sm:grid-cols-3 lg:grid-cols-5">
            {by_qb.map((qb) => {
              const seg = qbSegments(qb);
              const info = qbInfo(qb.qb_key, pruefteil);
              // Ribbon-Stufe: alles voll → vollständig, sonst Lücken → "Lücken",
              // teils erfüllt/in Arbeit → "in Arbeit".
              const ribbon =
                seg.total > 0 && seg.full >= seg.total
                  ? { label: "vollständig", cls: "bg-ampel-gruen", border: "border-green-200" }
                  : seg.miss > 0
                  ? { label: "Lücken", cls: "bg-ampel-rot", border: "border-gray-200" }
                  : { label: "in Arbeit", cls: "bg-ampel-gelb", border: "border-gray-200" };
              const pct = (n: number) => (seg.total > 0 ? (n / seg.total) * 100 : 0);
              return (
                <div
                  key={qb.qb_key}
                  className={`relative overflow-hidden rounded-xl border bg-white p-3 ${ribbon.border}`}
                  title={qbLabel(qb.qb_key, pruefteil)}
                >
                  <span className={`absolute top-0 right-0 rounded-bl-lg px-2 py-0.5 text-[10px] font-bold text-white ${ribbon.cls}`}>
                    {ribbon.label}
                  </span>
                  <div className="flex items-center gap-1.5 mb-2 pr-12">
                    <span className="text-base leading-none" aria-hidden>{info.icon}</span>
                    <span className="text-[11px] font-bold uppercase tracking-wide text-gray-500">
                      {qbShort(qb.qb_key)}
                    </span>
                  </div>
                  {/* Segment-Balken */}
                  <div className="flex h-2 w-full overflow-hidden rounded-full bg-gray-100 mb-2">
                    {seg.full > 0 && <span className="h-full bg-ampel-gruen" style={{ width: `${pct(seg.full)}%` }} />}
                    {seg.prog > 0 && <span className="h-full bg-ampel-gelb" style={{ width: `${pct(seg.prog)}%` }} />}
                    {seg.miss > 0 && <span className="h-full bg-ampel-rot" style={{ width: `${pct(seg.miss)}%` }} />}
                  </div>
                  {/* Legende mit Zahlen */}
                  <div className="space-y-0.5 text-[11px] text-gray-600">
                    <div className="flex items-center gap-1.5">
                      <span className="h-2 w-2 flex-shrink-0 rounded-sm bg-ampel-gruen" />
                      <span className="flex-1">Vollständig</span>
                      <b className="tabular-nums">{seg.full}</b>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className="h-2 w-2 flex-shrink-0 rounded-sm bg-ampel-gelb" />
                      <span className="flex-1">In Arbeit</span>
                      <b className="tabular-nums">{seg.prog}</b>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className="h-2 w-2 flex-shrink-0 rounded-sm bg-ampel-rot" />
                      <span className="flex-1">Fehlend</span>
                      <b className="tabular-nums">{seg.miss}</b>
                    </div>
                  </div>
                </div>
              );
            })}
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
