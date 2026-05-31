"use client";

/**
 * UpdateBadge — Glocken-Icon im Top-Header mit Zaehler ungelesener
 * Atlas-Updates (Issue #276).
 *
 * - Pollt /api/updates beim Mount und alle 5 Minuten.
 * - Klick oeffnet den UpdateDrawer.
 * - Versteckt das Badge, wenn keine ungelesenen Updates vorliegen
 *   (kein 0-Counter).
 *
 * Auth-Kontext (Cookie) muss vorhanden sein — sonst gibt apiFetch 401, das
 * fangen wir lautlos ab. Vor dem Login wird die Komponente eh nicht gerendert.
 */
import { useCallback, useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { UpdateDrawer } from "@/components/UpdateDrawer";

interface UpdateNotification {
  id: number;
  atlas_update_id: number;
  atlas_version: string;
  neu_hinzugefuegt: string[];
  gelesen: boolean;
  gelesen_am: string | null;
  created_at: string;
}

interface UpdatesResponse {
  items: UpdateNotification[];
  ungelesen_count: number;
}

const POLL_INTERVAL_MS = 5 * 60 * 1000;

export function UpdateBadge() {
  const [items, setItems] = useState<UpdateNotification[]>([]);
  const [count, setCount] = useState<number>(0);
  const [open, setOpen] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const data = await apiFetch<UpdatesResponse>("/api/updates");
      setItems(data.items);
      setCount(data.ungelesen_count);
    } catch (err) {
      // 401 vor Login / 5xx waehrend Refresh — kein UI-Alarm noetig.
      if (err instanceof ApiRequestError && err.status === 401) {
        return;
      }
    }
  }, []);

  useEffect(() => {
    void refresh();
    const id = window.setInterval(() => void refresh(), POLL_INTERVAL_MS);
    return () => window.clearInterval(id);
  }, [refresh]);

  const handleMarkRead = useCallback(
    async (notificationId: number) => {
      try {
        await apiFetch(`/api/updates/${notificationId}/gelesen`, {
          method: "PUT",
        });
        await refresh();
      } catch {
        // Best-effort — UI bleibt offen, der naechste Poll korrigiert.
      }
    },
    [refresh],
  );

  if (count === 0 && !open) {
    // Glocke trotzdem zeigen — wir wollen, dass Nutzer wissen, wo sie ist,
    // aber OHNE Badge-Punkt.
    return (
      <BellButton count={0} onClick={() => setOpen(true)} />
    );
  }

  return (
    <>
      <BellButton count={count} onClick={() => setOpen(true)} />
      <UpdateDrawer
        open={open}
        items={items}
        onClose={() => setOpen(false)}
        onMarkRead={handleMarkRead}
      />
    </>
  );
}


interface BellButtonProps {
  count: number;
  onClick: () => void;
}

function BellButton({ count, onClick }: BellButtonProps) {
  const label =
    count > 0
      ? `${count} ungelesene Atlas-Updates`
      : "Atlas-Updates ansehen";
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      title={label}
      className="relative inline-flex h-9 w-9 items-center justify-center rounded-md text-gray-500 hover:text-gray-700 hover:bg-gray-100 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
    >
      <svg
        className="w-5 h-5"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
        strokeWidth={1.8}
        aria-hidden="true"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          d="M15 17h5l-1.4-1.4A2 2 0 0118 14.2V11a6 6 0 10-12 0v3.2c0 .53-.21 1.04-.59 1.4L4 17h5m6 0a3 3 0 11-6 0"
        />
      </svg>
      {count > 0 && (
        <span
          className="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] rounded-full bg-red-600 text-white text-[10px] font-bold flex items-center justify-center px-1"
          aria-hidden="true"
        >
          {count > 9 ? "9+" : count}
        </span>
      )}
    </button>
  );
}
