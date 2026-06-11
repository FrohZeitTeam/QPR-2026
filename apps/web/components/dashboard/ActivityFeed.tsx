"use client";

/**
 * ActivityFeed — mittlere Spalte: die letzten Org-Aktivitäten.
 *
 * Liest GET /api/me/activity (Audit-Log, org-gescoped). Zeigt NIE erfundene
 * Daten: ohne Einträge gibt es einen ehrlichen Empty-State (R15: der frühere
 * „Beispiel-Stream" mit Fake-Events hat Vertrauen gekostet).
 */

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

interface ActivityItem {
  id: number;
  action: string;
  label: string;
  detail: string | null;
  at: string;
}

/** Icon nach Action-Familie — rein dekorativ. */
function iconFor(action: string): string {
  if (action.startsWith("document.") || action.startsWith("doc.")) return "📄";
  if (action.startsWith("delegation.")) return "📨";
  if (action.startsWith("staff.")) return "👥";
  if (action.startsWith("protokoll.")) return "📋";
  if (action.startsWith("weiterbildung.")) return "🎓";
  if (action.startsWith("readiness.") || action.startsWith("intake.")) return "✅";
  if (action.startsWith("pruefung.")) return "📅";
  if (action.startsWith("mappe.")) return "📁";
  if (action.startsWith("auto_pilot.")) return "🤖";
  if (action.startsWith("case.") || action.startsWith("event")) return "🚨";
  if (action.startsWith("org.") || action.startsWith("profil.")) return "🏠";
  if (action.startsWith("billing.")) return "💳";
  return "🕘";
}

/** Relative deutsche Zeitangabe ("gerade eben", "vor 3 Std.", "vor 2 Tagen"). */
function relTime(iso: string): string {
  const then = new Date(iso).getTime();
  if (!Number.isFinite(then)) return "";
  const mins = Math.round((Date.now() - then) / 60000);
  if (mins < 2) return "gerade eben";
  if (mins < 60) return `vor ${mins} Min.`;
  const hours = Math.round(mins / 60);
  if (hours < 24) return `vor ${hours} Std.`;
  const days = Math.round(hours / 24);
  if (days === 1) return "gestern";
  if (days < 14) return `vor ${days} Tagen`;
  return new Date(iso).toLocaleDateString("de-DE");
}

export function ActivityFeed() {
  const [items, setItems] = useState<ActivityItem[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    apiFetch<ActivityItem[]>("/api/me/activity?limit=5")
      .then((rows) => {
        if (!cancelled) setItems(Array.isArray(rows) ? rows : []);
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5 flex flex-col">
      <div className="flex items-center justify-between mb-3.5">
        <h3 className="text-base font-bold text-petrol-900 m-0">Aktivität</h3>
        {items && items.length > 0 && (
          <span className="text-xs text-gray-400">letzte {items.length} Einträge</span>
        )}
      </div>

      {failed ? (
        <p className="text-sm text-gray-500 m-0">
          Aktivitäten konnten nicht geladen werden.
        </p>
      ) : items === null ? (
        <div className="flex flex-col gap-3" aria-hidden>
          {[0, 1, 2].map((i) => (
            <div key={i} className="h-12 rounded bg-gray-100 animate-pulse" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <p className="text-sm text-gray-500 m-0">
          Noch keine Aktivität — sobald Sie Dokumente erzeugen, Schulungen
          dokumentieren oder Termine setzen, erscheint es hier.
        </p>
      ) : (
        <ul className="m-0 p-0 list-none flex flex-col gap-3 flex-1">
          {items.map((ev) => (
            <li
              key={ev.id}
              className="flex items-start gap-2.5 p-2.5 rounded border-l-2 border-gray-200 bg-gray-50"
            >
              <span className="text-lg flex-none leading-tight" aria-hidden>
                {iconFor(ev.action)}
              </span>
              <div className="flex-1 min-w-0">
                <div className="text-xs font-semibold text-petrol-900">{ev.label}</div>
                {ev.detail && (
                  <div className="text-[0.75rem] text-gray-500 leading-relaxed truncate">
                    {ev.detail}
                  </div>
                )}
              </div>
              <span className="text-[0.6875rem] text-gray-400 whitespace-nowrap flex-none">
                {relTime(ev.at)}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
