"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { Event, EventStatusType, EventUpdateRequest } from "@/lib/types";
import { SeverityBadge } from "@/components/events/SeverityBadge";
import { StatusBadge } from "@/components/events/StatusBadge";
import { EventTypeIcon } from "@/components/events/EventTypeIcon";
import { ActionList } from "@/components/events/ActionList";
import { EventEditModal } from "@/components/events/EventEditModal";
import {
  EVENT_TYPE_LABELS,
  QB_OPTIONS,
} from "@/components/events/constants";

// ─── Helpers ─────────────────────────────────────────────────────────────────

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

function formatDate(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function EreignisDetailPage() {
  const params = useParams();
  const router = useRouter();
  const id = Number(params?.id);

  const [event, setEvent] = useState<Event | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  // Edit modal
  const [showEdit, setShowEdit] = useState(false);

  // Status change
  const [changingStatus, setChangingStatus] = useState(false);
  const [statusError, setStatusError] = useState<string | null>(null);
  // Confirm dialog for "erledigt"
  const [confirmErledigt, setConfirmErledigt] = useState(false);
  const [pendingStatus, setPendingStatus] = useState<EventStatusType | null>(null);

  const loadEvent = useCallback(async () => {
    if (!id || isNaN(id)) {
      setLoadError("Ungültige Ereignis-ID.");
      setLoading(false);
      return;
    }
    setLoading(true);
    setLoadError(null);
    try {
      const data = await apiFetch<Event>(`/api/events/${id}`);
      setEvent(data);
    } catch (err) {
      if (err instanceof ApiRequestError && err.status === 404) {
        setLoadError("Ereignis nicht gefunden.");
      } else {
        setLoadError(err instanceof ApiRequestError ? err.detail : "Fehler beim Laden.");
      }
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadEvent();
  }, [loadEvent]);

  // Trigger a status change — shows confirmation if target is "erledigt"
  function requestStatusChange(newStatus: EventStatusType) {
    if (newStatus === "erledigt") {
      setPendingStatus(newStatus);
      setConfirmErledigt(true);
    } else {
      applyStatusChange(newStatus);
    }
  }

  async function applyStatusChange(newStatus: EventStatusType) {
    if (!event) return;
    setChangingStatus(true);
    setStatusError(null);
    setConfirmErledigt(false);
    setPendingStatus(null);
    try {
      const payload: EventUpdateRequest = { status: newStatus };
      const updated = await apiFetch<Event>(`/api/events/${event.id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      setEvent(updated);
    } catch (err) {
      setStatusError(err instanceof ApiRequestError ? err.detail : "Fehler beim Statuswechsel.");
    } finally {
      setChangingStatus(false);
    }
  }

  // ── Render states ────────────────────────────────────────────────────────────

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-[#2E86C1] border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (loadError || !event) {
    return (
      <div className="max-w-3xl mx-auto space-y-4">
        <Link
          href="/ereignisse"
          className="inline-flex items-center gap-1 text-sm text-[#1A5276] hover:underline"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
          </svg>
          Zurück zur Übersicht
        </Link>
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-red-700 text-sm">
          {loadError ?? "Ereignis konnte nicht geladen werden."}
        </div>
      </div>
    );
  }

  const typeLabel = EVENT_TYPE_LABELS[event.event_type] ?? event.event_type;
  const qbLabel = QB_OPTIONS.find((o) => o.value === event.qb_key)?.label ?? event.qb_key;

  // All statuses for the free selector
  const allStatuses: EventStatusType[] = ["offen", "in_bearbeitung", "erledigt"];

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Edit modal */}
      {showEdit && (
        <EventEditModal
          event={event}
          onClose={() => setShowEdit(false)}
          onSaved={(updated) => {
            setEvent(updated);
            setShowEdit(false);
          }}
        />
      )}

      {/* Confirmation dialog for "erledigt" */}
      {confirmErledigt && pendingStatus && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="confirm-erledigt-title"
          className="fixed inset-0 z-50 flex items-center justify-center px-4 bg-black/50"
          onClick={(e) => { if (e.target === e.currentTarget) setConfirmErledigt(false); }}
        >
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-sm p-6 space-y-4">
            <h3 id="confirm-erledigt-title" className="text-base font-semibold text-gray-800">
              Ereignis als erledigt markieren?
            </h3>
            <p className="text-sm text-gray-600">
              Das Ereignis wird als <strong>Erledigt</strong> gekennzeichnet. Dieser Status kann jederzeit geändert werden.
            </p>
            <div className="flex justify-end gap-3">
              <button
                type="button"
                onClick={() => { setConfirmErledigt(false); setPendingStatus(null); }}
                className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors min-h-[44px]"
              >
                Abbrechen
              </button>
              <button
                type="button"
                onClick={() => applyStatusChange(pendingStatus)}
                disabled={changingStatus}
                className="px-4 py-2 text-sm font-medium text-white bg-green-600 rounded-lg hover:bg-green-700 disabled:opacity-60 transition-colors flex items-center gap-2 min-h-[44px]"
              >
                {changingStatus && (
                  <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                )}
                Ja, als erledigt markieren
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ── Breadcrumb ───────────────────────────────────────────────────────── */}
      <div className="flex items-center gap-2 text-sm text-gray-500">
        <Link href="/ereignisse" className="hover:text-[#1A5276] transition-colors">
          Ereignislog
        </Link>
        <svg className="w-4 h-4 text-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
        </svg>
        <span className="text-gray-700 font-medium truncate max-w-xs">{event.title}</span>
      </div>

      {/* ── Datenschutz-Hinweis ───────────────────────────────────────────────── */}
      <div className="bg-amber-50 border border-amber-200 rounded-lg px-4 py-2.5 flex items-center gap-2">
        <svg className="w-4 h-4 text-amber-600 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
        </svg>
        <p className="text-xs text-amber-800">
          <strong>Datenschutz:</strong> Keine Klarnamen oder personenbezogenen Daten in Freitextfeldern.
        </p>
      </div>

      {/* ── Header card ───────────────────────────────────────────────────────── */}
      <div className="bg-white rounded-xl border border-gray-200 p-6">
        <div className="flex flex-col sm:flex-row sm:items-start gap-4">
          <div className="w-10 h-10 rounded-lg bg-[#eaf0f6] flex items-center justify-center text-[#1A5276] flex-shrink-0">
            <EventTypeIcon eventType={event.event_type} className="w-5 h-5" />
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex flex-wrap items-center gap-2 mb-2">
              <h1 className="text-xl font-bold text-gray-900 leading-tight">{event.title}</h1>
              <SeverityBadge severity={event.severity} />
              <StatusBadge status={event.status} />
            </div>
            <p className="text-sm text-gray-500">{typeLabel}</p>
          </div>
          {/* Edit button */}
          <button
            type="button"
            onClick={() => setShowEdit(true)}
            className="shrink-0 inline-flex items-center gap-1.5 px-3 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 hover:border-gray-400 transition-colors min-h-[44px] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E86C1]"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
            </svg>
            Bearbeiten
          </button>
        </div>

        {/* Metadata grid */}
        <dl className="mt-5 grid grid-cols-2 sm:grid-cols-3 gap-x-6 gap-y-4 text-sm">
          <div>
            <dt className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-1">Datum</dt>
            <dd className="text-gray-700 font-medium">{formatDateTime(event.occurred_at)}</dd>
          </div>
          {event.qb_key && (
            <div>
              <dt className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-1">Qualitätsbereich</dt>
              <dd className="text-gray-700 font-medium">{qbLabel}</dd>
            </div>
          )}
          {event.sample_person_ref && (
            <div>
              <dt className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-1">Betroffene Person (Pseudonym)</dt>
              <dd className="text-gray-700 font-medium">{event.sample_person_ref}</dd>
            </div>
          )}
          <div>
            <dt className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-1">Erfasst am</dt>
            <dd className="text-gray-700">{formatDate(event.created_at)}</dd>
          </div>
          {event.closed_at && (
            <div>
              <dt className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-1">Abgeschlossen am</dt>
              <dd className="text-gray-700">{formatDate(event.closed_at)}</dd>
            </div>
          )}
        </dl>

        {/* Description */}
        <div className="mt-5 pt-5 border-t border-gray-100">
          <p className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-2">Beschreibung</p>
          <p className="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed">{event.description}</p>
        </div>

        {/* ── Status selector (bidirectional) ────────────────────────────────── */}
        <div className="mt-5 pt-5 border-t border-gray-100">
          <p className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-3">Status ändern</p>
          <div className="flex flex-wrap items-center gap-2">
            {allStatuses.map((s) => {
              const isCurrentStatus = event.status === s;
              const label =
                s === "offen" ? "Offen" :
                s === "in_bearbeitung" ? "In Bearbeitung" :
                "Erledigt";
              const colorCurrent =
                s === "offen" ? "bg-gray-100 text-gray-700 border-gray-300" :
                s === "in_bearbeitung" ? "bg-blue-100 text-blue-700 border-blue-400" :
                "bg-green-100 text-green-700 border-green-400";
              const colorHover =
                s === "offen" ? "hover:bg-gray-100 hover:border-gray-400 text-gray-600 border-gray-200" :
                s === "in_bearbeitung" ? "hover:bg-blue-50 hover:border-blue-300 text-blue-600 border-gray-200" :
                "hover:bg-green-50 hover:border-green-300 text-green-600 border-gray-200";

              return (
                <button
                  key={s}
                  type="button"
                  disabled={isCurrentStatus || changingStatus}
                  onClick={() => requestStatusChange(s)}
                  className={`inline-flex items-center gap-1.5 px-3 py-2 text-sm font-medium rounded-lg border transition-colors min-h-[44px] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E86C1] disabled:cursor-default ${
                    isCurrentStatus
                      ? `${colorCurrent} ring-2 ring-offset-1 ring-current`
                      : `bg-white ${colorHover} disabled:opacity-60`
                  }`}
                >
                  {isCurrentStatus && (
                    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                    </svg>
                  )}
                  {changingStatus && pendingStatus === s && (
                    <span className="w-3.5 h-3.5 border-2 border-current border-t-transparent rounded-full animate-spin" />
                  )}
                  {label}
                </button>
              );
            })}
          </div>

          {statusError && (
            <p className="mt-2 text-xs text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2">
              {statusError}
            </p>
          )}
        </div>
      </div>

      {/* ── Actions / Maßnahmen ───────────────────────────────────────────────── */}
      <div className="bg-white rounded-xl border border-gray-200 p-6">
        <ActionList
          eventId={event.id}
          actions={event.actions}
          onActionsChanged={(updatedActions) =>
            setEvent((prev) => prev ? { ...prev, actions: updatedActions } : prev)
          }
        />
      </div>

      {/* ── Back link ─────────────────────────────────────────────────────────── */}
      <div className="pb-4">
        <button
          onClick={() => router.back()}
          className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-[#1A5276] transition-colors"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
          </svg>
          Zurück zur Übersicht
        </button>
      </div>
    </div>
  );
}
