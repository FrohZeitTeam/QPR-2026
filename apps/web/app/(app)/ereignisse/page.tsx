"use client";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { Event } from "@/lib/types";
import { EventRow } from "@/components/events/EventRow";
import { EventForm } from "@/components/events/EventForm";
import { EVENT_TYPE_OPTIONS, SEVERITY_OPTIONS, STATUS_OPTIONS } from "@/components/events/constants";

export default function EreignissePage() {
  const [events, setEvents] = useState<Event[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);

  // Filters
  const [filterStatus, setFilterStatus] = useState("");
  const [filterType, setFilterType] = useState("");
  const [filterSeverity, setFilterSeverity] = useState("");

  const loadEvents = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const params = new URLSearchParams();
      if (filterStatus) params.set("status", filterStatus);
      if (filterType) params.set("event_type", filterType);
      if (filterSeverity) params.set("severity", filterSeverity);
      const query = params.toString() ? `?${params.toString()}` : "";
      const data = await apiFetch<Event[]>(`/api/events${query}`);
      setEvents(data);
    } catch (err) {
      setLoadError(err instanceof ApiRequestError ? err.detail : "Fehler beim Laden der Ereignisse.");
    } finally {
      setLoading(false);
    }
  }, [filterStatus, filterType, filterSeverity]);

  useEffect(() => {
    loadEvents();
  }, [loadEvents]);

  function handleCreated(event: Event) {
    setEvents((prev) => [event, ...prev]);
    setShowForm(false);
  }

  const openCount = events.filter((e) => e.status === "offen").length;
  const criticalCount = events.filter((e) => e.severity === "kritisch").length;

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* ── Page header ──────────────────────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-start gap-4">
        <div className="flex-1">
          <h1 className="text-2xl font-bold text-gray-900">Ereignis- und Risikolog</h1>
          <p className="text-sm text-gray-500 mt-1">
            Dokumentieren Sie meldepflichtige Ereignisse, Beinahe-Fehler und Risiken.
            Alle Einträge werden nach Schweregrad, Status und Maßnahmenstand geführt.
          </p>
        </div>
        <div className="flex-shrink-0">
          <button
            onClick={() => setShowForm((v) => !v)}
            className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-[#1A5276] rounded-lg hover:bg-[#2E86C1] transition-colors"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
            </svg>
            Neues Ereignis
          </button>
        </div>
      </div>

      {/* ── Datenschutz-Hinweis (permanent visible) ──────────────────────────── */}
      <div className="bg-amber-50 border border-amber-200 rounded-lg px-4 py-3 flex items-start gap-3">
        <svg className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
        </svg>
        <p className="text-sm text-amber-800">
          <strong>Datenschutz:</strong> Bitte in keinem Freitextfeld Klarnamen, Geburtsdaten oder andere
          personenbezogene Daten eintragen. Verwenden Sie ausschließlich Pseudonyme oder interne Kürzel.
        </p>
      </div>

      {/* ── Stats bar ─────────────────────────────────────────────────────────── */}
      {!loading && events.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { label: "Gesamt", value: events.length, color: "text-gray-700" },
            { label: "Offen", value: openCount, color: openCount > 0 ? "text-blue-700" : "text-gray-400" },
            { label: "Kritisch", value: criticalCount, color: criticalCount > 0 ? "text-red-700" : "text-gray-400" },
            {
              label: "Mit Maßnahmen",
              value: events.filter((e) => e.actions.length > 0).length,
              color: "text-green-700",
            },
          ].map((stat) => (
            <div key={stat.label} className="bg-white rounded-lg border border-gray-200 p-3 text-center">
              <p className={`text-xl font-bold ${stat.color}`}>{stat.value}</p>
              <p className="text-xs text-gray-500 mt-0.5">{stat.label}</p>
            </div>
          ))}
        </div>
      )}

      {/* ── Event form ────────────────────────────────────────────────────────── */}
      {showForm && (
        <EventForm
          onCreated={handleCreated}
          onCancel={() => setShowForm(false)}
        />
      )}

      {/* ── Filters ───────────────────────────────────────────────────────────── */}
      <div className="bg-white rounded-xl border border-gray-200 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-sm font-medium text-gray-600">Filter:</span>

          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] bg-white min-w-[140px]"
          >
            <option value="">Alle Status</option>
            {STATUS_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>

          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] bg-white min-w-[160px]"
          >
            <option value="">Alle Typen</option>
            {EVENT_TYPE_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>

          <select
            value={filterSeverity}
            onChange={(e) => setFilterSeverity(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] bg-white min-w-[130px]"
          >
            <option value="">Alle Schweregrade</option>
            {SEVERITY_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>

          {(filterStatus || filterType || filterSeverity) && (
            <button
              onClick={() => { setFilterStatus(""); setFilterType(""); setFilterSeverity(""); }}
              className="text-xs text-gray-500 underline hover:no-underline"
            >
              Filter zurücksetzen
            </button>
          )}

          <span className="ml-auto text-xs text-gray-400">
            {loading ? "Lädt …" : `${events.length} Ereignis${events.length !== 1 ? "se" : ""}`}
          </span>
        </div>
      </div>

      {/* ── Events table ─────────────────────────────────────────────────────── */}
      {loadError ? (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-red-700 text-sm">
          {loadError}
        </div>
      ) : loading ? (
        <div className="flex items-center justify-center h-40">
          <div className="w-8 h-8 border-4 border-[#2E86C1] border-t-transparent rounded-full animate-spin" />
        </div>
      ) : events.length === 0 ? (
        <div className="bg-white rounded-xl border border-gray-200 p-12 text-center">
          <svg className="w-12 h-12 text-gray-200 mx-auto mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
          </svg>
          <p className="text-gray-500 text-sm">
            {filterStatus || filterType || filterSeverity
              ? "Keine Ereignisse für diesen Filter gefunden."
              : "Noch keine Ereignisse erfasst."}
          </p>
          {!showForm && (
            <button
              onClick={() => setShowForm(true)}
              className="mt-4 px-4 py-2 text-sm font-medium text-[#1A5276] border border-[#1A5276] rounded-lg hover:bg-[#eaf0f6] transition-colors"
            >
              Erstes Ereignis erfassen
            </button>
          )}
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-100 bg-gray-50">
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Ereignis
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Typ
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Schweregrad
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Datum
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Status
                  </th>
                  <th className="px-4 py-3 text-center text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Maßnahmen
                  </th>
                  <th className="px-4 py-3" />
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {events.map((event) => (
                  <EventRow key={event.id} event={event} />
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
