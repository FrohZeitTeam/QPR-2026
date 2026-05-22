"use client";

import { useState } from "react";
import { apiFetch } from "@/lib/api";
import type { Event, EventCreateRequest, EventType, SeverityType, QbKeyType } from "@/lib/types";
import { EVENT_TYPE_OPTIONS, SEVERITY_OPTIONS, QB_OPTIONS } from "./constants";
import { friendlyError } from "@/lib/errors";
import { Button, Input, Select, Textarea, Field, Alert, controlClass } from "@/components/ui";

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
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
      <h2 className="text-base font-semibold text-petrol-800 mb-4">Neues Ereignis erfassen</h2>

      {/* Datenschutz-Hinweis */}
      <Alert tone="info" className="mb-5" title="Datenschutzhinweis">
        Bitte keine personenbezogenen Klardaten (Namen, Geburtsdaten, Adressen) in Freitextfeldern
        eingeben. Verwenden Sie ausschließlich Pseudonyme oder Kürzel (z. B. „Bewohner A", „Bew. 12").
      </Alert>

      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert tone="error">{error}</Alert>}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Select
            label="Ereignistyp"
            required
            value={eventType}
            onChange={(e) => setEventType(e.target.value as EventType)}
          >
            <option value="">– bitte wählen –</option>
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
            <option value="">– bitte wählen –</option>
            {SEVERITY_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </Select>

          <Field label="Datum / Uhrzeit" required>
            <input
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
          placeholder="Kurze Beschreibung des Ereignisses"
        />

        <Textarea
          label="Beschreibung"
          required
          rows={4}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Sachliche Schilderung des Ereignisses. Keine Klarnamen verwenden."
        />

        <Input
          label="Betroffene Person (Pseudonym)"
          hint="Nur Pseudonyme erlaubt. Keine Namen, keine Geburtsdaten."
          value={samplePersonRef}
          onChange={(e) => setSamplePersonRef(e.target.value)}
          placeholder="z. B. Bewohner A, Bew. 12 — KEIN Klarname"
        />

        <div className="flex flex-wrap justify-end gap-3 pt-2">
          <Button type="button" variant="secondary" onClick={onCancel}>
            Abbrechen
          </Button>
          <Button type="submit" loading={saving}>
            {saving ? "Speichern …" : "Ereignis erfassen"}
          </Button>
        </div>
      </form>
    </div>
  );
}
