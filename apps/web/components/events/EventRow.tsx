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

  const totalActions = event.actions.length;
  const doneActions = event.actions.filter((a) => !!a.done_at).length;
  const progressPct = totalActions > 0 ? Math.round((doneActions / totalActions) * 100) : 0;

  return (
    <tr className="hover:bg-gray-50 transition-colors">
      <td className="px-4 py-3">
        <div className="flex items-center gap-3">
          <span className="w-9 h-9 rounded-lg bg-petrol-50 text-petrol-700 flex items-center justify-center flex-shrink-0">
            <EventTypeIcon eventType={event.event_type} className="w-[18px] h-[18px]" />
          </span>
          <div>
            <Link
              href={`/ereignisse/${event.id}`}
              className="font-medium text-gray-800 text-sm hover:text-petrol-700 hover:underline"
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
      <td className="px-4 py-3">
        {totalActions === 0 ? (
          <span className="inline-flex justify-center w-full text-xs text-gray-400">–</span>
        ) : (
          <span
            className="flex items-center justify-center gap-2 text-xs font-semibold text-gray-700"
            title={`${doneActions} von ${totalActions} Maßnahme${totalActions !== 1 ? "n" : ""} erledigt`}
          >
            <span className="w-12 h-1.5 rounded-full bg-gray-100 overflow-hidden flex-shrink-0">
              <span
                className="block h-full rounded-full bg-ampel-gruen"
                style={{ width: `${progressPct}%` }}
              />
            </span>
            {doneActions}/{totalActions}
          </span>
        )}
      </td>
      <td className="px-4 py-3">
        <Link
          href={`/ereignisse/${event.id}`}
          className="flex items-center gap-1 text-xs text-petrol-700 hover:text-cta transition-colors"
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
