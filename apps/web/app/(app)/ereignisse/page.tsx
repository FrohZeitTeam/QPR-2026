"use client";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { Event } from "@/lib/types";
import { EventRow } from "@/components/events/EventRow";
import { EventForm } from "@/components/events/EventForm";
import { EVENT_TYPE_OPTIONS, SEVERITY_OPTIONS, STATUS_OPTIONS } from "@/components/events/constants";
import { PageHeader, Button, Alert, Spinner, EmptyState, Card, controlClass } from "@/components/ui";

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
      <PageHeader
        title="Ereignis- und Risikolog"
        description="Dokumentieren Sie meldepflichtige Ereignisse, Beinahe-Fehler und Risiken. Alle Einträge werden nach Schweregrad, Status und Maßnahmenstand geführt."
        actions={
          <Button
            onClick={() => setShowForm((v) => !v)}
            leftIcon={
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
              </svg>
            }
          >
            Neues Ereignis
          </Button>
        }
      />

      {/* ── Kompakte Hinweis-Pills (Design-Refresh #116) + ausklappbares „Warum?" ── */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="inline-flex items-center gap-1.5 rounded-md border border-petrol-200 bg-petrol-50 px-2.5 py-1 text-xs font-medium text-petrol-700">
          § Pflicht nach §§ 112–113 SGB XI — lückenloser Log ist MD-Nachweis
        </span>
        <span className="inline-flex items-center gap-1.5 rounded-md border border-amber-200 bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-800">
          🔒 Nur Pseudonyme, keine Klarnamen
        </span>
        <details className="group">
          <summary className="cursor-pointer list-none text-xs font-semibold text-petrol-700 hover:underline">
            Warum? Details ansehen →
          </summary>
          <div className="mt-2 rounded-lg border border-gray-200 bg-white p-3 text-xs leading-relaxed text-gray-600">
            Pflege- und Betreuungsdienste müssen ein internes Qualitätsmanagement mit Fehler-,
            Beschwerde- und Risikomanagement führen (§§ 112–113 SGB XI). Hinzu kommen Melde- und
            Schutzpflichten bei Gewalt, Vernachlässigung und besonderen Vorkommnissen sowie die
            Sturz- und Dekubitusprophylaxe nach den Expertenstandards (§ 113a SGB XI). Ein lückenlos
            geführter Ereignislog ist in der MD-Prüfung ein zentraler Nachweis dafür, dass Ihr Dienst
            Risiken proaktiv steuert — fehlende Einträge wirken wie fehlende Prozesse. Bitte in keinem
            Freitextfeld Klarnamen, Geburtsdaten oder andere personenbezogene Daten eintragen.
          </div>
        </details>
      </div>

      {/* ── Stats bar ─────────────────────────────────────────────────────────── */}
      {!loading && events.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { label: "Gesamt", value: events.length, color: "text-gray-700", dot: "bg-gray-400" },
            { label: "Offen", value: openCount, color: openCount > 0 ? "text-cta" : "text-gray-400", dot: "bg-cta" },
            { label: "Kritisch", value: criticalCount, color: criticalCount > 0 ? "text-ampel-rot" : "text-gray-400", dot: "bg-ampel-rot" },
            {
              label: "Mit Maßnahmen",
              value: events.filter((e) => e.actions.length > 0).length,
              color: "text-ampel-gruen",
              dot: "bg-ampel-gruen",
            },
          ].map((stat) => (
            <div key={stat.label} className="bg-white rounded-xl border border-gray-200 shadow-sm p-3.5">
              <p className="flex items-center gap-1.5 text-xs font-medium text-gray-500">
                <span className={`w-2 h-2 rounded-full ${stat.dot}`} />
                {stat.label}
              </p>
              <p className={`text-2xl font-bold mt-1 leading-none ${stat.color}`}>{stat.value}</p>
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
      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-sm font-medium text-gray-600">Filter:</span>

          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className={`${controlClass} w-auto min-w-[140px] py-1.5`}
          >
            <option value="">Alle Status</option>
            {STATUS_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>

          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className={`${controlClass} w-auto min-w-[160px] py-1.5`}
          >
            <option value="">Alle Typen</option>
            {EVENT_TYPE_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>

          <select
            value={filterSeverity}
            onChange={(e) => setFilterSeverity(e.target.value)}
            className={`${controlClass} w-auto min-w-[130px] py-1.5`}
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
      </Card>

      {/* ── Events table ─────────────────────────────────────────────────────── */}
      {loadError ? (
        <Alert tone="error">{loadError}</Alert>
      ) : loading ? (
        <div className="flex items-center justify-center h-40 text-cta">
          <Spinner size={32} />
        </div>
      ) : events.length === 0 ? (
        <EmptyState
          icon={
            <svg className="w-12 h-12" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
          }
          title={
            filterStatus || filterType || filterSeverity
              ? "Keine Ereignisse für diesen Filter gefunden"
              : "Noch keine Ereignisse erfasst"
          }
          description={
            filterStatus || filterType || filterSeverity
              ? "Passen Sie die Filter an oder setzen Sie sie zurück."
              : "Legen Sie das erste Ereignis an, um Ihr Risikolog zu starten."
          }
          action={
            !showForm && !(filterStatus || filterType || filterSeverity) ? (
              <Button variant="secondary" onClick={() => setShowForm(true)}>
                Erstes Ereignis erfassen
              </Button>
            ) : undefined
          }
        />
      ) : (
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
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
