"use client";

import type { QbScoreDetail, Pruefteil } from "@/lib/types";
import { statusTone, statusShortLabel, TONE_CHIP_CLASS, qbInfo, type StatusTone } from "@/lib/qb-labels";

// ─── Verteilungs-Anzeige (typ-bewusst) ────────────────────────────────────────

/** Reihenfolge, in der Status-Chips angezeigt werden. */
const STATUS_DISPLAY_ORDER = [
  "A", "B", "C", "D",
  "ja", "nein", "tnz",
  "erfuellt", "teilweise", "nicht_zutreffend",
  "entfaellt", "offen",
];

function dotClass(tone: StatusTone): string {
  return tone === "gruen"
    ? "bg-ampel-gruen"
    : tone === "gelb"
    ? "bg-ampel-gelb"
    : tone === "orange"
    ? "bg-ampel-orange"
    : tone === "rot"
    ? "bg-ampel-rot"
    : "bg-gray-400";
}

/** Kurz-Verteilungstext für einen QB, abhängig vom Bewertungstyp. */
function distributionLabel(score: QbScoreDetail | null, totalCount: number): string {
  if (!score) return "Nicht bewertet";
  // #73: Ein QB ohne jede beantwortete Frage ist unberührt → „noch nicht bewertet",
  // nie ein irreführender „0/15 ja"-Zähler.
  if (score.items_answered === 0) return "Noch nicht bewertet";
  const c = score.counts ?? {};
  const sum = (...keys: string[]) => keys.reduce((acc, k) => acc + (c[k] ?? 0), 0);

  if (score.bewertungstyp === "binaer") {
    const ja = sum("ja", "erfuellt");
    const relevant = totalCount - sum("tnz", "nicht_zutreffend", "entfaellt");
    return relevant > 0 ? `${ja}/${relevant} ja` : "—";
  }
  if (score.bewertungstyp === "freitext") {
    const offen = sum("offen") + (totalCount - Object.values(c).reduce((a, b) => a + b, 0));
    const bearbeitet = totalCount - offen;
    return offen > 0 ? `${bearbeitet} bearbeitet · ${offen} offen` : "bearbeitet";
  }
  // ABCD: kompakte Verteilung
  const parts: string[] = [];
  for (const key of STATUS_DISPLAY_ORDER) {
    if (c[key]) parts.push(`${c[key]}× ${statusShortLabel(key)}`);
  }
  return parts.length > 0 ? parts.join(" · ") : "Nicht bewertet";
}

/** Verteilungs-Chips als kleine farbige Pillen. */
function DistributionChips({ score }: { score: QbScoreDetail | null }) {
  if (!score || !score.counts) return null;
  const entries = STATUS_DISPLAY_ORDER.filter((k) => score.counts[k]).map((k) => ({
    key: k,
    count: score.counts[k],
  }));
  if (entries.length === 0) return null;
  const worst = score.worst;
  return (
    <div className="flex flex-wrap gap-1">
      {entries.map(({ key, count }) => {
        const tone = statusTone(key);
        const isWorst = key === worst;
        return (
          <span
            key={key}
            className={`inline-flex items-center gap-1 text-[11px] font-medium px-1.5 py-0.5 rounded ${TONE_CHIP_CLASS[tone]} ${
              isWorst ? "ring-1 ring-offset-0 ring-current" : ""
            }`}
          >
            {count}× {statusShortLabel(key)}
          </span>
        );
      })}
    </div>
  );
}

// ─── Props ────────────────────────────────────────────────────────────────────

interface QbTabItem {
  qbKey: string;
  qbTitle: string;
  score: QbScoreDetail | null;
  answeredCount: number;
  totalCount: number;
}

interface QbTabsProps {
  tabs: QbTabItem[];
  activeQb: string;
  onSelect: (qbKey: string) => void;
  /** Prüfteil für warme Klartext-Namen + Icons. */
  pruefteil?: Pruefteil;
  /**
   * "sidebar" (default): vertical list, shown on the left on desktop.
   * "horizontal": compact horizontal scrollable strip for narrow viewports.
   */
  variant?: "sidebar" | "horizontal";
}

// ─── Component ────────────────────────────────────────────────────────────────

export function QbTabs({ tabs, activeQb, onSelect, pruefteil = "1a", variant = "sidebar" }: QbTabsProps) {
  if (variant === "horizontal") {
    return (
      <nav
        aria-label="Qualitätsbereiche"
        className="flex gap-2 overflow-x-auto pb-1 -mx-1 px-1 scrollbar-none"
        style={{ scrollbarWidth: "none" }}
      >
        {tabs.map((tab) => {
          const isActive = tab.qbKey === activeQb;
          const tone = statusTone(tab.score?.worst);

          return (
            <button
              key={tab.qbKey}
              type="button"
              aria-current={isActive || undefined}
              onClick={() => onSelect(tab.qbKey)}
              className={`flex-shrink-0 flex items-center gap-2 px-3 py-2 rounded-lg border text-xs font-medium transition-colors min-h-[44px] focus:outline-none focus-visible:ring-2 focus-visible:ring-cta ${
                isActive
                  ? "bg-petrol-50 border-petrol-500 text-petrol-800"
                  : "bg-white border-gray-200 text-gray-600 hover:bg-gray-50 hover:border-gray-300"
              }`}
            >
              <span className={`w-2.5 h-2.5 rounded-full shrink-0 ${dotClass(tone)}`} />
              <span aria-hidden>{qbInfo(tab.qbKey, pruefteil).icon}</span>
              <span className="font-bold">{tab.qbKey}</span>
              <span className="text-gray-500 truncate max-w-[140px]">
                {distributionLabel(tab.score, tab.totalCount)}
              </span>
            </button>
          );
        })}
      </nav>
    );
  }

  // Sidebar (vertical) variant
  return (
    <nav className="flex flex-col gap-1" aria-label="Qualitätsbereiche">
      {tabs.map((tab) => {
        const isActive = tab.qbKey === activeQb;
        const tone = statusTone(tab.score?.worst);

        return (
          <button
            key={tab.qbKey}
            type="button"
            aria-current={isActive ? "true" : undefined}
            onClick={() => onSelect(tab.qbKey)}
            className={`w-full text-left px-3 py-3 rounded-md transition-colors border focus:outline-none focus-visible:ring-2 focus-visible:ring-cta ${
              isActive
                ? "bg-petrol-50 border-petrol-500 text-petrol-800"
                : "bg-white border-gray-200 text-gray-700 hover:bg-gray-50 hover:border-gray-300"
            }`}
          >
            <div className="flex items-center justify-between gap-2 mb-1.5">
              <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide">
                <span aria-hidden>{qbInfo(tab.qbKey, pruefteil).icon}</span>
                {tab.qbKey}
              </span>
              <span className="inline-flex items-center gap-1.5 text-xs text-gray-500">
                <span className={`w-2.5 h-2.5 rounded-full shrink-0 ${dotClass(tone)}`} />
                {tab.answeredCount}/{tab.totalCount}
              </span>
            </div>
            <p className="text-sm leading-snug mb-0.5 font-semibold text-gray-800">{qbInfo(tab.qbKey, pruefteil).friendly}</p>
            <p className="text-[11px] leading-snug line-clamp-1 mb-2 text-gray-500">{tab.qbTitle}</p>
            {/* Verteilung statt Prozent-Balken */}
            <DistributionChips score={tab.score} />
            {!tab.score?.counts ||
            Object.keys(tab.score.counts).length === 0 ? (
              <span className="text-[11px] text-gray-400">Noch nicht bewertet</span>
            ) : null}
          </button>
        );
      })}
    </nav>
  );
}
