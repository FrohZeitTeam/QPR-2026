"use client";

import Link from "next/link";
import type { Event } from "@/lib/types";
import { SeverityBadge } from "./SeverityBadge";
import { StatusBadge } from "./StatusBadge";
import { EventTypeIcon } from "./EventTypeIcon";
import { EVENT_TYPE_LABELS } from "./constants";

interface EventRowProps {
  event: Event;
}

function formatDateTime(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleString("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function EventRow({ event }: EventRowProps) {
  const typeLabel = EVENT_TYPE_LABELS[event.event_type] ?? event.event_type;

  return (
    <tr className="hover:bg-gray-50 transition-colors">
      <td className="px-4 py-3">
        <div className="flex items-center gap-2">
          <span className="text-gray-400">
            <EventTypeIcon eventType={event.event_type} className="w-4 h-4" />
          </span>
          <div>
            <Link
              href={`/ereignisse/${event.id}`}
              className="font-medium text-gray-800 text-sm hover:text-[#1A5276] hover:underline"
            >
              {event.title}
            </Link>
            {event.sample_person_ref && (
              <p className="text-xs text-gray-400 mt-0.5">Ref.: {event.sample_person_ref}</p>
            )}
          </div>
        </div>
      </td>
      <td className="px-4 py-3">
        <span className="inline-flex items-center gap-1.5 text-sm text-gray-600">
          <EventTypeIcon eventType={event.event_type} className="w-3.5 h-3.5 text-gray-400" />
          {typeLabel}
        </span>
      </td>
      <td className="px-4 py-3">
        <SeverityBadge severity={event.severity} size="sm" />
      </td>
      <td className="px-4 py-3 text-sm text-gray-600">
        {formatDateTime(event.occurred_at)}
      </td>
      <td className="px-4 py-3">
        <StatusBadge status={event.status} size="sm" />
      </td>
      <td className="px-4 py-3 text-center">
        <span
          className={`inline-flex items-center justify-center w-6 h-6 rounded-full text-xs font-semibold ${
            event.actions.length === 0
              ? "bg-gray-100 text-gray-400"
              : "bg-[#eaf0f6] text-[#1A5276]"
          }`}
          title={`${event.actions.length} Maßnahme${event.actions.length !== 1 ? "n" : ""}`}
        >
          {event.actions.length}
        </span>
      </td>
      <td className="px-4 py-3">
        <Link
          href={`/ereignisse/${event.id}`}
          className="flex items-center gap-1 text-xs text-[#1A5276] hover:text-[#2E86C1] transition-colors"
        >
          Details
          <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
          </svg>
        </Link>
      </td>
    </tr>
  );
}
