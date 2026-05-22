"use client";

import { useState } from "react";
import { apiFetch } from "@/lib/api";
import type { Event, EventCreateRequest, EventType, SeverityType, QbKeyType } from "@/lib/types";
import { EVENT_TYPE_OPTIONS, SEVERITY_OPTIONS, QB_OPTIONS } from "./constants";
import { friendlyError } from "@/lib/errors";

interface EventFormProps {
  onCreated: (event: Event) => void;
  onCancel: () => void;
}

export function EventForm({ onCreated, onCancel }: EventFormProps) {
  const [eventType, setEventType] = useState<EventType | "">("");
  const [severity, setSeverity] = useState<SeverityType | "">("");
  const [occurredAt, setOccurredAt] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [samplePersonRef, setSamplePersonRef] = useState("");
  const [qbKey, setQbKey] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!eventType || !severity || !occurredAt || !title.trim() || !description.trim()) {
      setError("Bitte alle Pflichtfelder ausfüllen.");
      return;
    }

    setSaving(true);
    setError(null);

    const payload: EventCreateRequest = {
      event_type: eventType as EventType,
      severity: severity as SeverityType,
      occurred_at: occurredAt,
      title: title.trim(),
      description: description.trim(),
      sample_person_ref: samplePersonRef.trim() || null,
      qb_key: (qbKey as QbKeyType) || null,
    };

    try {
      const created = await apiFetch<Event>("/api/events", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      onCreated(created);
    } catch (err) {
      setError(friendlyError(err, "Fehler beim Speichern."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-6">
      <h2 className="text-base font-semibold text-gray-800 mb-4">Neues Ereignis erfassen</h2>

      {/* Datenschutz-Hinweis */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg px-4 py-3 mb-5 flex items-start gap-3">
        <svg className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <div className="text-sm text-blue-800">
          <strong>Datenschutzhinweis:</strong> Bitte keine personenbezogenen Klardaten (Namen, Geburtsdaten, Adressen) in Freitextfeldern eingeben.
          Verwenden Sie ausschließlich Pseudonyme oder Kürzel (z. B. „Bewohner A", „Bew. 12").
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-red-700 text-sm">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Ereignistyp <span className="text-red-500">*</span>
            </label>
            <select
              value={eventType}
              onChange={(e) => setEventType(e.target.value as EventType)}
              required
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] bg-white"
            >
              <option value="">– bitte wählen –</option>
              {EVENT_TYPE_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Schweregrad <span className="text-red-500">*</span>
            </label>
            <select
              value={severity}
              onChange={(e) => setSeverity(e.target.value as SeverityType)}
              required
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] bg-white"
            >
              <option value="">– bitte wählen –</option>
              {SEVERITY_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Datum / Uhrzeit <span className="text-red-500">*</span>
            </label>
            <input
              type="datetime-local"
              value={occurredAt}
              onChange={(e) => setOccurredAt(e.target.value)}
              required
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1]"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Qualitätsbereich (optional)
            </label>
            <select
              value={qbKey}
              onChange={(e) => setQbKey(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] bg-white"
            >
              <option value="">– kein QB –</option>
              {QB_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Titel <span className="text-red-500">*</span>
          </label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Kurze Beschreibung des Ereignisses"
            required
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1]"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Beschreibung <span className="text-red-500">*</span>
          </label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            rows={4}
            placeholder="Sachliche Schilderung des Ereignisses. Keine Klarnamen verwenden."
            required
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] resize-y"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Betroffene Person (Pseudonym)
          </label>
          <input
            type="text"
            value={samplePersonRef}
            onChange={(e) => setSamplePersonRef(e.target.value)}
            placeholder="z. B. Bewohner A, Bew. 12 — KEIN Klarname"
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1]"
          />
          <p className="text-xs text-gray-400 mt-1">
            Nur Pseudonyme erlaubt. Keine Namen, keine Geburtsdaten.
          </p>
        </div>

        <div className="flex justify-end gap-3 pt-2">
          <button
            type="button"
            onClick={onCancel}
            className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
          >
            Abbrechen
          </button>
          <button
            type="submit"
            disabled={saving}
            className="px-5 py-2 text-sm font-medium text-white bg-[#1A5276] rounded-lg hover:bg-[#2E86C1] disabled:opacity-60 transition-colors flex items-center gap-2"
          >
            {saving && (
              <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
            )}
            {saving ? "Speichern …" : "Ereignis erfassen"}
          </button>
        </div>
      </form>
    </div>
  );
}
