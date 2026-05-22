"use client";

import { useEffect, useRef, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type {
  Event,
  EventType,
  EventUpdateRequest,
  QbKeyType,
  SeverityType,
} from "@/lib/types";
import {
  EVENT_TYPE_OPTIONS,
  QB_OPTIONS,
  SEVERITY_OPTIONS,
} from "./constants";
import { Button, Input, Select, Textarea, Field, Alert, controlClass } from "@/components/ui";

// ─── Props ─────────────────────────────────────────────────────────────────────

interface EventEditModalProps {
  event: Event;
  onClose: () => void;
  onSaved: (updated: Event) => void;
}

// ─── Helpers ───────────────────────────────────────────────────────────────────

/** Convert ISO datetime string (or empty) to datetime-local input value */
function isoToLocal(iso: string): string {
  if (!iso) return "";
  // Trim milliseconds/timezone for <input type="datetime-local">
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

// ─── Component ─────────────────────────────────────────────────────────────────

export function EventEditModal({ event, onClose, onSaved }: EventEditModalProps) {
  const [eventType, setEventType] = useState<EventType>(event.event_type);
  const [severity, setSeverity] = useState<SeverityType>(event.severity);
  const [occurredAt, setOccurredAt] = useState(isoToLocal(event.occurred_at));
  const [title, setTitle] = useState(event.title);
  const [description, setDescription] = useState(event.description);
  const [samplePersonRef, setSamplePersonRef] = useState(event.sample_person_ref ?? "");
  const [qbKey, setQbKey] = useState(event.qb_key ?? "");

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const dialogRef = useRef<HTMLDivElement>(null);
  const firstFocusRef = useRef<HTMLInputElement>(null);

  // Trap focus + close on Escape
  useEffect(() => {
    firstFocusRef.current?.focus();

    function handleKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
      if (e.key === "Tab") {
        // Basic focus trap
        const focusable = dialogRef.current?.querySelectorAll<HTMLElement>(
          'input, select, textarea, button, [tabindex]:not([tabindex="-1"])'
        );
        if (!focusable || focusable.length === 0) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (e.shiftKey) {
          if (document.activeElement === first) {
            e.preventDefault();
            last.focus();
          }
        } else {
          if (document.activeElement === last) {
            e.preventDefault();
            first.focus();
          }
        }
      }
    }

    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [onClose]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim() || !description.trim() || !occurredAt) {
      setError("Bitte alle Pflichtfelder ausfüllen.");
      return;
    }

    setSaving(true);
    setError(null);

    const payload: EventUpdateRequest = {
      event_type: eventType,
      severity,
      occurred_at: occurredAt,
      title: title.trim(),
      description: description.trim(),
      sample_person_ref: samplePersonRef.trim() || null,
      qb_key: (qbKey as QbKeyType) || null,
    };

    try {
      const updated = await apiFetch<Event>(`/api/events/${event.id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      onSaved(updated);
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.detail : "Fehler beim Speichern.");
    } finally {
      setSaving(false);
    }
  }

  return (
    /* Overlay */
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="event-edit-title"
      className="fixed inset-0 z-50 flex items-start justify-center pt-10 px-4 pb-10 bg-black/50 overflow-y-auto"
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      {/* Dialog panel */}
      <div
        ref={dialogRef}
        className="w-full max-w-xl bg-white rounded-2xl shadow-xl"
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-100">
          <h2 id="event-edit-title" className="text-base font-semibold text-petrol-800">
            Ereignis bearbeiten
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Schließen"
            className="p-1.5 rounded-md text-gray-400 hover:text-gray-600 hover:bg-gray-100 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta flex items-center justify-center"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Datenschutz-Hinweis */}
        <div className="px-6 pt-4">
          <Alert tone="warning">
            <strong>Datenschutz:</strong> Keine Klarnamen oder personenbezogenen Daten in Freitextfeldern.
          </Alert>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="px-6 py-4 space-y-4">
          {error && <Alert tone="error">{error}</Alert>}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Select
              label="Ereignistyp"
              required
              value={eventType}
              onChange={(e) => setEventType(e.target.value as EventType)}
            >
              {EVENT_TYPE_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </Select>

            <Select
              label="Schweregrad"
              required
              value={severity}
              onChange={(e) => setSeverity(e.target.value as SeverityType)}
            >
              {SEVERITY_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </Select>

            <Field label="Datum / Uhrzeit" required>
              <input
                ref={firstFocusRef}
                type="datetime-local"
                value={occurredAt}
                onChange={(e) => setOccurredAt(e.target.value)}
                required
                className={controlClass}
              />
            </Field>

            <Select
              label="Qualitätsbereich (optional)"
              value={qbKey}
              onChange={(e) => setQbKey(e.target.value)}
            >
              <option value="">– kein QB –</option>
              {QB_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </Select>
          </div>

          <Input
            label="Titel"
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />

          <Textarea
            label="Beschreibung"
            required
            rows={4}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Sachliche Schilderung. Keine Klarnamen verwenden."
          />

          <Input
            label="Betroffene Person (Pseudonym)"
            hint="Nur Pseudonyme erlaubt. Keine Namen, keine Geburtsdaten."
            value={samplePersonRef}
            onChange={(e) => setSamplePersonRef(e.target.value)}
            placeholder="z. B. Bewohner A, Bew. 12 — KEIN Klarname"
          />

          {/* Footer buttons */}
          <div className="flex justify-end gap-3 pt-3 border-t border-gray-100">
            <Button type="button" variant="secondary" onClick={onClose}>
              Abbrechen
            </Button>
            <Button type="submit" loading={saving}>
              {saving ? "Speichern …" : "Änderungen speichern"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
