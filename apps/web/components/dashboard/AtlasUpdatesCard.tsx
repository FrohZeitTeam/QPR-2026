"use client";

/**
 * AtlasUpdatesCard — rechte Spalte: Atlas-Updates aus /api/updates.
 *
 * Nutzt dieselbe Datenquelle wie UpdateBadge — ein Klick auf „Im Cockpit
 * pruefen" springt ins Cockpit. Drawer-Logik bleibt in UpdateBadge (Header);
 * hier nur Karten-Ansicht der jeweils 3 juengsten Updates.
 */

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";

interface UpdateNotification {
  id: number;
  atlas_update_id: number;
  atlas_version: string;
  neu_hinzugefuegt: string[];
  gelesen: boolean;
  created_at: string;
}

interface UpdatesResponse {
  items: UpdateNotification[];
  ungelesen_count: number;
}

function shortAtlasVersion(v: string): string {
  return v.length > 12 ? v.slice(0, 7) : v;
}

function relTime(iso: string): string {
  try {
    const diffMs = Date.now() - new Date(iso).getTime();
    const days = Math.floor(diffMs / (1000 * 60 * 60 * 24));
    if (days <= 0) return "heute";
    if (days === 1) return "gestern";
    if (days < 7) return `vor ${days} Tagen`;
    return new Intl.DateTimeFormat("de-DE", { day: "2-digit", month: "2-digit" }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export function AtlasUpdatesCard() {
  const [items, setItems] = useState<UpdateNotification[]>([]);
  const [ungelesen, setUngelesen] = useState(0);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    apiFetch<UpdatesResponse>("/api/updates")
      .then((data) => {
        setItems(data.items.slice(0, 3));
        setUngelesen(data.ungelesen_count);
        setLoaded(true);
      })
      .catch((e) => {
        if (e instanceof ApiRequestError) {
          setLoaded(true);
        }
      });
  }, []);

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5 flex flex-col">
      <div className="flex items-center justify-between mb-3.5">
        <h3 className="flex items-center text-base font-bold text-petrol-900 m-0">
          {ungelesen > 0 && (
            <span className="inline-block w-2 h-2 rounded-full bg-cta mr-2 animate-pulse" aria-hidden="true" />
          )}
          Atlas-Updates
        </h3>
        <span className="text-xs text-gray-400">
          {ungelesen > 0 ? `${ungelesen} ungelesen` : "aktuell"}
        </span>
      </div>

      {items.length === 0 ? (
        <div className="text-sm text-gray-500 p-4 bg-petrol-50 rounded">
          {loaded ? "Keine neuen Atlas-Updates." : "Wird geladen …"}
        </div>
      ) : (
        <ul className="m-0 mb-4 p-0 list-none flex flex-col gap-2.5 flex-1">
          {items.map((u) => (
            <li
              key={u.id}
              className="flex items-start gap-2.5 p-3 rounded bg-petrol-50 border border-petrol-100"
            >
              <span className="text-xl flex-none">🆕</span>
              <div className="flex-1 min-w-0">
                <div className="text-xs font-bold text-petrol-900">
                  {u.neu_hinzugefuegt.length} neue Pflicht
                  {u.neu_hinzugefuegt.length === 1 ? "" : "en"}
                </div>
                <div className="text-[0.6875rem] text-gray-500 leading-relaxed">
                  {relTime(u.created_at)} · Atlas {shortAtlasVersion(u.atlas_version)}
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}

      <Link
        href="/cockpit/atlas"
        className="block w-full text-center py-2.5 px-4 text-sm font-semibold text-petrol-700 bg-white border border-petrol-300 rounded hover:bg-petrol-50 transition-colors"
      >
        Im Cockpit pruefen
      </Link>
    </div>
  );
}
