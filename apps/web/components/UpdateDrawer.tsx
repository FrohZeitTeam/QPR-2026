"use client";

/**
 * UpdateDrawer — Side-Panel mit Liste neuer Atlas-Pflichten (Issue #276).
 *
 * Zeigt fuer jede ungelesene Notification:
 *   - Atlas-Version (gekuerzter SHA)
 *   - Datum
 *   - Liste der neuen pflicht_ids als Links ins Cockpit
 *   - "Als gelesen markieren"-Button
 *
 * Klick auf einen Pflicht-Link schliesst den Drawer und navigiert in die
 * Atlas-Detail-Ansicht im Cockpit. Sluggify ist nicht noetig — Pflicht-IDs
 * sind URL-safe Slugs.
 */
import Link from "next/link";
import { useEffect, useRef } from "react";

interface UpdateNotification {
  id: number;
  atlas_update_id: number;
  atlas_version: string;
  neu_hinzugefuegt: string[];
  gelesen: boolean;
  gelesen_am: string | null;
  created_at: string;
}

interface UpdateDrawerProps {
  open: boolean;
  items: UpdateNotification[];
  onClose: () => void;
  onMarkRead: (notificationId: number) => void | Promise<void>;
}

export function UpdateDrawer({
  open,
  items,
  onClose,
  onMarkRead,
}: UpdateDrawerProps) {
  const panelRef = useRef<HTMLDivElement>(null);

  // ESC schliesst den Drawer.
  useEffect(() => {
    if (!open) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-40"
      role="dialog"
      aria-modal="true"
      aria-label="Neue Atlas-Pflichten"
    >
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/30 backdrop-blur-[1px]"
        onClick={onClose}
      />
      <div
        ref={panelRef}
        className="absolute top-0 right-0 h-full w-full sm:w-[420px] bg-white shadow-xl flex flex-col"
      >
        <header className="flex items-center justify-between px-5 py-4 border-b border-gray-200">
          <h2 className="text-base font-semibold text-gray-900">
            Atlas-Updates
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Schliessen"
            className="rounded-md p-1.5 text-gray-500 hover:bg-gray-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
          >
            <svg
              className="w-5 h-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={1.8}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </header>

        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
          {items.length === 0 ? (
            <p className="text-sm text-gray-500">
              Keine neuen Atlas-Pflichten. Du bist auf dem aktuellen Stand.
            </p>
          ) : (
            items.map((note) => (
              <UpdateItem
                key={note.id}
                note={note}
                onMarkRead={() => onMarkRead(note.id)}
                onClose={onClose}
              />
            ))
          )}
        </div>
      </div>
    </div>
  );
}


function UpdateItem({
  note,
  onMarkRead,
  onClose,
}: {
  note: UpdateNotification;
  onMarkRead: () => void;
  onClose: () => void;
}) {
  const shortSha = note.atlas_version.slice(0, 7);
  const dateLabel = new Date(note.created_at).toLocaleDateString("de-DE");

  return (
    <article className="rounded-lg border border-gray-200 p-4">
      <header className="flex items-center justify-between mb-2">
        <div className="text-xs text-gray-500">
          <span>Atlas {shortSha}</span>
          <span className="mx-1.5">·</span>
          <span>{dateLabel}</span>
        </div>
        <button
          type="button"
          onClick={onMarkRead}
          className="text-xs text-gray-500 hover:text-gray-700 hover:underline"
        >
          Als gelesen markieren
        </button>
      </header>
      <p className="text-sm font-medium text-gray-900 mb-2">
        {note.neu_hinzugefuegt.length === 1
          ? "Eine neue Pflicht"
          : `${note.neu_hinzugefuegt.length} neue Pflichten`}{" "}
        im Atlas:
      </p>
      <ul className="space-y-1">
        {note.neu_hinzugefuegt.map((pflichtId) => (
          <li key={pflichtId}>
            <Link
              href={`/cockpit/atlas/${encodeURIComponent(pflichtId)}`}
              onClick={onClose}
              className="text-sm text-cta hover:underline break-all"
            >
              {pflichtId}
            </Link>
          </li>
        ))}
      </ul>
    </article>
  );
}
