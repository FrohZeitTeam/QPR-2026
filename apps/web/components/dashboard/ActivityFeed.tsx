"use client";

/**
 * ActivityFeed — mittlere Spalte: 5 neueste Events.
 *
 * Versucht /api/me/activity zu laden; wenn der Endpunkt (noch) 404/501
 * zurueckliefert, faellt die Komponente auf einen statischen Mock-Stream
 * zurueck. So bleibt das Dashboard nutzbar, waehrend der Activity-Stream
 * Backend-seitig noch entsteht (geplant: Sprint X).
 */

import { useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";

interface ActivityEvent {
  id: string | number;
  icon: string;
  text: string;
  detail: string;
  time: string;
}

const MOCK_EVENTS: ActivityEvent[] = [
  { id: "mock-1", time: "vor 2h", icon: "📎", text: "Datei hochgeladen", detail: "Erste-Hilfe-Schein 2026.pdf" },
  { id: "mock-2", time: "heute 09:15", icon: "🧠", text: "Inferenz aktualisiert", detail: "1 neue Pflicht erkannt" },
  { id: "mock-3", time: "gestern 16:42", icon: "📨", text: "Delegation erstellt", detail: "Hygiene-Belehrung §43 IfSG" },
  { id: "mock-4", time: "vor 3 Tagen", icon: "📚", text: "Atlas-Update", detail: "7 Pflichten in Review-Status" },
  { id: "mock-5", time: "vor 5 Tagen", icon: "📸", text: "Mappen-Snapshot erstellt", detail: "Pruefungsmappe v3" },
];

export function ActivityFeed() {
  const [events, setEvents] = useState<ActivityEvent[]>(MOCK_EVENTS);
  const [isMock, setIsMock] = useState(true);

  useEffect(() => {
    let cancelled = false;
    apiFetch<ActivityEvent[]>("/api/me/activity")
      .then((rows) => {
        if (!cancelled && Array.isArray(rows) && rows.length > 0) {
          setEvents(rows.slice(0, 5));
          setIsMock(false);
        }
      })
      .catch((e) => {
        // 404/501 = Endpunkt noch nicht da — bleibt beim Mock, keine Alarm-UI.
        if (e instanceof ApiRequestError && (e.status === 404 || e.status === 501 || e.status === 401)) {
          return;
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5 flex flex-col">
      <div className="flex items-center justify-between mb-3.5">
        <h3 className="text-base font-bold text-petrol-900 m-0">Aktivitaet</h3>
        <span className="text-xs text-gray-400">{isMock ? "Beispiel-Stream" : "letzte 5 Events"}</span>
      </div>
      <ul className="m-0 p-0 list-none flex flex-col gap-3 flex-1">
        {events.map((ev) => (
          <li
            key={ev.id}
            className="flex items-start gap-2.5 p-2.5 rounded border-l-2 border-gray-200 bg-gray-50"
          >
            <span className="text-lg flex-none leading-tight">{ev.icon}</span>
            <div className="flex-1 min-w-0">
              <div className="text-xs font-semibold text-petrol-900">{ev.text}</div>
              <div className="text-[0.75rem] text-gray-500 leading-relaxed">{ev.detail}</div>
            </div>
            <span className="text-[0.6875rem] text-gray-400 whitespace-nowrap flex-none">{ev.time}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
