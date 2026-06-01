"use client";

/**
 * ChatHistorySidebar — Conversation-Liste der letzten 30 Tage,
 * gruppiert nach "Heute" / "Diese Woche" / "Aelter".
 *
 * Mockup-Vorlage: apps/marketing/.../cockpit-chat.astro (Sidebar links mit
 * Header "Historie" + "+ Neu"-Button + Items mit Petrol-Border-Left auf
 * active-Items).
 *
 * Datenquelle: das Parent (ChatWindow) liefert eine flache Liste; die
 * Gruppierung passiert hier — so kann der Hook seine Liste roh halten.
 */

import { useMemo } from "react";
import { cn } from "@/lib/cn";

export interface HistoryItem {
  id: number;
  titel: string;
  /** ISO-Timestamp (created_at oder updated_at — was die API liefert). */
  updated_at: string;
}

interface ChatHistorySidebarProps {
  items: HistoryItem[];
  activeId: number | null;
  onSelect: (id: number) => void;
  onNew: () => void;
  /** Maximale Anzahl Tage; aeltere werden weggeschnitten (Mockup: 30) */
  maxDays?: number;
}

interface Group {
  label: string;
  items: HistoryItem[];
}

function startOfDay(d: Date): Date {
  const x = new Date(d);
  x.setHours(0, 0, 0, 0);
  return x;
}

function fmtDate(iso: string): string {
  try {
    return new Intl.DateTimeFormat("de-DE", {
      day: "2-digit",
      month: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

/**
 * Gruppiert nach Heute / Diese Woche / Aelter (max 30 Tage zurueck).
 * "Diese Woche" = ab Montag der aktuellen Woche, exklusive heute.
 * Sortiert innerhalb jeder Gruppe DESC nach updated_at.
 */
function groupByAge(items: HistoryItem[], maxDays: number): Group[] {
  const now = new Date();
  const today0 = startOfDay(now);
  // Wochenstart Montag (DE): getDay() ist 0=So..6=Sa
  const dow = today0.getDay(); // 0..6
  const daysSinceMonday = (dow + 6) % 7; // Mo=0..So=6
  const weekStart = new Date(today0);
  weekStart.setDate(today0.getDate() - daysSinceMonday);
  const cutoff = new Date(today0);
  cutoff.setDate(today0.getDate() - maxDays);

  const heute: HistoryItem[] = [];
  const woche: HistoryItem[] = [];
  const aelter: HistoryItem[] = [];

  for (const it of items) {
    const d = new Date(it.updated_at);
    if (isNaN(d.getTime())) continue;
    if (d < cutoff) continue;
    if (d >= today0) heute.push(it);
    else if (d >= weekStart) woche.push(it);
    else aelter.push(it);
  }

  const sortDesc = (a: HistoryItem, b: HistoryItem) =>
    new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime();
  heute.sort(sortDesc);
  woche.sort(sortDesc);
  aelter.sort(sortDesc);

  const groups: Group[] = [];
  if (heute.length) groups.push({ label: "Heute", items: heute });
  if (woche.length) groups.push({ label: "Diese Woche", items: woche });
  if (aelter.length) groups.push({ label: "Aelter", items: aelter });
  return groups;
}

export function ChatHistorySidebar({
  items,
  activeId,
  onSelect,
  onNew,
  maxDays = 30,
}: ChatHistorySidebarProps) {
  const groups = useMemo(() => groupByAge(items, maxDays), [items, maxDays]);
  const total = groups.reduce((s, g) => s + g.items.length, 0);
  const archived = Math.max(0, items.length - total);

  return (
    <aside
      className="rounded-xl border border-gray-200 bg-white p-3"
      aria-label="Konversations-Verlauf"
    >
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-[11px] font-bold uppercase tracking-wider text-petrol-900">
          Historie
        </h2>
        <button
          type="button"
          onClick={onNew}
          className="rounded-md bg-petrol-700 px-2.5 py-1 text-xs font-semibold text-white hover:bg-petrol-800"
        >
          + Neu
        </button>
      </div>

      {groups.length === 0 ? (
        <div className="px-1 py-6 text-center">
          <div
            aria-hidden
            className="mx-auto mb-3 grid h-12 w-12 place-items-center rounded-full bg-petrol-50 text-petrol-600"
          >
            <svg
              width="22"
              height="22"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z" />
            </svg>
          </div>
          <p className="mb-3 text-xs text-gray-500">
            Noch keine Gespraeche.
          </p>
          <button
            type="button"
            onClick={onNew}
            className="inline-flex items-center gap-1.5 rounded-md bg-petrol-700 px-3 py-1.5 text-xs font-semibold text-white shadow-sm hover:bg-petrol-800"
          >
            <span aria-hidden>+</span>
            Neues Gespraech
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          {groups.map((g) => (
            <div key={g.label}>
              <div className="mb-1 px-1 text-[10px] font-semibold uppercase tracking-wider text-gray-400">
                {g.label}
              </div>
              <ul className="space-y-0.5">
                {g.items.map((it) => {
                  const active = it.id === activeId;
                  return (
                    <li key={it.id}>
                      <button
                        type="button"
                        onClick={() => onSelect(it.id)}
                        className={cn(
                          "block w-full rounded-md border-l-2 px-2.5 py-2 text-left transition-colors",
                          active
                            ? "border-petrol-700 bg-petrol-50"
                            : "border-transparent hover:bg-gray-50",
                        )}
                        aria-current={active ? "page" : undefined}
                      >
                        <div
                          className={cn(
                            "truncate text-xs text-petrol-900",
                            active ? "font-semibold" : "font-medium",
                          )}
                        >
                          {it.titel || "(unbenannt)"}
                        </div>
                        <div className="mt-0.5 text-[10px] text-gray-400">
                          {fmtDate(it.updated_at)}
                        </div>
                      </button>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </div>
      )}

      {archived > 0 && (
        <div className="mt-3 border-t border-gray-100 pt-2 text-[10px] text-gray-400">
          {archived} weitere Konversation{archived === 1 ? "" : "en"} archiviert
        </div>
      )}
    </aside>
  );
}
