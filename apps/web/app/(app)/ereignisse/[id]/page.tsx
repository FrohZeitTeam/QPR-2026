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
import { Button, Alert, Spinner, Card, CardBody } from "@/components/ui";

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

// ─── Status-Selector-Metadaten (Design-Refresh #117) ─────────────────────────

interface StatusButtonMeta {
  label: string;
  subtitle: string;
  icon: React.ReactNode;
  activeBorder: string;
  activeIcon: string;
  activeText: string;
  idleIcon: string;
  hover: string;
}

const STATUS_BUTTON_META: Record<EventStatusType, StatusButtonMeta> = {
  offen: {
    label: "Offen",
    subtitle: "Noch nicht bearbeitet",
    icon: (
      <svg width={18} height={18} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
        <circle cx={12} cy={12} r={9} />
      </svg>
    ),
    activeBorder: "border-gray-400 bg-gray-50",
    activeIcon: "bg-gray-200 text-gray-600",
    activeText: "text-gray-700",
    idleIcon: "bg-gray-100 text-gray-500",
    hover: "hover:border-gray-300 hover:bg-gray-50",
  },
  in_bearbeitung: {
    label: "In Bearbeitung",
    subtitle: "Wird bearbeitet",
    icon: (
      <svg width={18} height={18} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
        <circle cx={12} cy={12} r={9} />
        <path d="M12 8v4l3 2" />
      </svg>
    ),
    activeBorder: "border-cta bg-petrol-50 ring-2 ring-cta/15",
    activeIcon: "bg-cta text-white",
    activeText: "text-cta",
    idleIcon: "bg-petrol-50 text-cta",
    hover: "hover:border-petrol-300 hover:bg-petrol-50",
  },
  erledigt: {
    label: "Erledigt",
    subtitle: "Maßnahmen abgeschlossen",
    icon: (
      <svg width={18} height={18} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round">
        <path d="M20 6 9 17l-5-5" />
      </svg>
    ),
    activeBorder: "border-ampel-gruen bg-green-50 ring-2 ring-ampel-gruen/15",
    activeIcon: "bg-ampel-gruen text-white",
    activeText: "text-ampel-gruen",
    idleIcon: "bg-green-50 text-ampel-gruen",
    hover: "hover:border-green-300 hover:bg-green-50",
  },
};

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
      <div className="flex items-center justify-center h-64 text-cta">
        <Spinner size={32} />
      </div>
    );
  }

  if (loadError || !event) {
    return (
      <div className="max-w-3xl mx-auto space-y-4">
        <Link
          href="/ereignisse"
          className="inline-flex items-center gap-1 text-sm text-petrol-700 hover:underline"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
          </svg>
          Zurück zur Übersicht
        </Link>
        <Alert tone="error">{loadError ?? "Ereignis konnte nicht geladen werden."}</Alert>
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
            <h3 id="confirm-erledigt-title" className="text-base font-semibold text-petrol-800">
              Ereignis als erledigt markieren?
            </h3>
            <p className="text-sm text-gray-600">
              Das Ereignis wird als <strong>Erledigt</strong> gekennzeichnet. Dieser Status kann jederzeit geändert werden.
            </p>
            <div className="flex justify-end gap-3">
              <Button
                type="button"
                variant="secondary"
                onClick={() => { setConfirmErledigt(false); setPendingStatus(null); }}
              >
                Abbrechen
              </Button>
              <Button
                type="button"
                onClick={() => applyStatusChange(pendingStatus)}
                loading={changingStatus}
                className="bg-ampel-gruen hover:brightness-110"
              >
                Ja, als erledigt markieren
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* ── Breadcrumb ───────────────────────────────────────────────────────── */}
      <div className="flex items-center gap-2 text-sm text-gray-500">
        <Link href="/ereignisse" className="hover:text-petrol-700 transition-colors">
          Ereignislog
        </Link>
        <svg className="w-4 h-4 text-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
        </svg>
        <span className="text-gray-700 font-medium truncate max-w-xs">{event.title}</span>
      </div>

      {/* ── Datenschutz-Hinweis ───────────────────────────────────────────────── */}
      <Alert tone="warning">
        <strong>Datenschutz:</strong> Keine Klarnamen oder personenbezogenen Daten in Freitextfeldern.
      </Alert>

      {/* ── Header card ───────────────────────────────────────────────────────── */}
      <Card>
        <CardBody className="p-6">
        <div className="flex flex-col sm:flex-row sm:items-start gap-4">
          <div className="w-10 h-10 rounded-lg bg-petrol-50 flex items-center justify-center text-petrol-700 flex-shrink-0">
            <EventTypeIcon eventType={event.event_type} className="w-5 h-5" />
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex flex-wrap items-center gap-2 mb-2">
              <h1 className="text-xl font-bold text-petrol-800 leading-tight">{event.title}</h1>
              <SeverityBadge severity={event.severity} />
              <StatusBadge status={event.status} />
            </div>
            <p className="text-sm text-gray-500">{typeLabel}</p>
          </div>
          {/* Edit button */}
          <Button
            type="button"
            variant="secondary"
            onClick={() => setShowEdit(true)}
            className="shrink-0"
            leftIcon={
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
              </svg>
            }
          >
            Bearbeiten
          </Button>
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

        {/* ── Status selector — 3 farbcodierte Buttons (Design-Refresh #117) ──── */}
        <div className="mt-5 pt-5 border-t border-gray-100">
          <p className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-3">Status ändern</p>
          <div className="flex flex-col sm:flex-row gap-3">
            {allStatuses.map((s) => {
              const isCurrentStatus = event.status === s;
              const meta = STATUS_BUTTON_META[s];

              return (
                <button
                  key={s}
                  type="button"
                  aria-pressed={isCurrentStatus}
                  disabled={isCurrentStatus || changingStatus}
                  onClick={() => requestStatusChange(s)}
                  className={`flex-1 min-w-[160px] flex items-center gap-3 rounded-xl border-2 p-3.5 text-left transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta disabled:cursor-default ${
                    isCurrentStatus ? meta.activeBorder : `border-gray-200 bg-white ${meta.hover}`
                  }`}
                >
                  <span
                    className={`w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 ${
                      isCurrentStatus ? meta.activeIcon : meta.idleIcon
                    }`}
                  >
                    {changingStatus && pendingStatus === s ? (
                      <span className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
                    ) : (
                      meta.icon
                    )}
                  </span>
                  <span className="min-w-0">
                    <span className={`block text-sm font-bold ${isCurrentStatus ? meta.activeText : "text-gray-700"}`}>
                      {meta.label}
                    </span>
                    <span className="block text-xs text-gray-500">
                      {isCurrentStatus ? "Aktueller Status" : meta.subtitle}
                    </span>
                  </span>
                  {isCurrentStatus && (
                    <svg className={`w-4 h-4 ml-auto flex-shrink-0 ${meta.activeText}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                    </svg>
                  )}
                </button>
              );
            })}
          </div>

          {statusError && (
            <div className="mt-2"><Alert tone="error">{statusError}</Alert></div>
          )}
        </div>
        </CardBody>
      </Card>

      {/* ── Actions / Maßnahmen ───────────────────────────────────────────────── */}
      <Card>
        <CardBody className="p-6">
          <ActionList
            eventId={event.id}
            actions={event.actions}
            onActionsChanged={(updatedActions) =>
              setEvent((prev) => prev ? { ...prev, actions: updatedActions } : prev)
            }
          />
        </CardBody>
      </Card>

      {/* ── Back link ─────────────────────────────────────────────────────────── */}
      <div className="pb-4">
        <button
          onClick={() => router.back()}
          className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-petrol-700 transition-colors"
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
