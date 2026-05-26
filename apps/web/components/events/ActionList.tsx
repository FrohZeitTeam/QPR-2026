"use client";

import { useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { EventAction, EventActionCreateRequest, EventActionUpdateRequest } from "@/lib/types";
import { Button, Textarea, Field, Alert, EmptyState, controlClass } from "@/components/ui";

interface ActionListProps {
  eventId: number;
  actions: EventAction[];
  onActionsChanged: (actions: EventAction[]) => void;
}

function formatDate(iso: string | null): string {
  if (!iso) return "–";
  const d = new Date(iso);
  return d.toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" });
}

interface AddActionFormProps {
  eventId: number;
  onAdded: (action: EventAction) => void;
  onCancel: () => void;
}

function AddActionForm({ eventId, onAdded, onCancel }: AddActionFormProps) {
  const [actionText, setActionText] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!actionText.trim()) {
      setError("Bitte Maßnahmentext eingeben.");
      return;
    }
    setSaving(true);
    setError(null);

    const payload: EventActionCreateRequest = {
      action_text: actionText.trim(),
      due_date: dueDate || null,
    };

    try {
      const action = await apiFetch<EventAction>(`/api/events/${eventId}/actions`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      onAdded(action);
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.detail : "Fehler beim Speichern.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="border border-dashed border-gray-300 rounded-lg p-4 mt-2 bg-gray-50 space-y-3">
      {error && <Alert tone="error">{error}</Alert>}
      <Textarea
        label="Maßnahme"
        required
        rows={2}
        value={actionText}
        onChange={(e) => setActionText(e.target.value)}
        placeholder="Beschreiben Sie die Maßnahme …"
      />
      <Field label="Fälligkeitsdatum">
        <input
          type="date"
          value={dueDate}
          onChange={(e) => setDueDate(e.target.value)}
          className={controlClass}
        />
      </Field>
      <div className="flex justify-end gap-2">
        <Button type="button" variant="secondary" size="sm" onClick={onCancel}>
          Abbrechen
        </Button>
        <Button type="submit" size="sm" loading={saving}>
          {saving ? "Speichern …" : "Maßnahme hinzufügen"}
        </Button>
      </div>
    </form>
  );
}

interface ActionItemProps {
  action: EventAction;
  eventId: number;
  onUpdated: (updated: EventAction) => void;
}

function ActionItem({ action, eventId, onUpdated }: ActionItemProps) {
  const [markingDone, setMarkingDone] = useState(false);
  const [showResultForm, setShowResultForm] = useState(false);
  const [resultText, setResultText] = useState(action.result_text ?? "");
  const [savingResult, setSavingResult] = useState(false);
  const [itemError, setItemError] = useState<string | null>(null);

  const isDone = !!action.done_at;

  async function handleMarkDone() {
    setMarkingDone(true);
    setItemError(null);
    try {
      const payload: EventActionUpdateRequest = {
        done_at: new Date().toISOString(),
      };
      const updated = await apiFetch<EventAction>(
        `/api/events/${eventId}/actions/${action.id}`,
        { method: "PATCH", body: JSON.stringify(payload) }
      );
      onUpdated(updated);
    } catch (err) {
      setItemError(err instanceof ApiRequestError ? err.detail : "Fehler.");
    } finally {
      setMarkingDone(false);
    }
  }

  async function handleSaveResult(e: React.FormEvent) {
    e.preventDefault();
    setSavingResult(true);
    setItemError(null);
    try {
      const payload: EventActionUpdateRequest = {
        result_text: resultText.trim() || null,
        done_at: action.done_at ?? new Date().toISOString(),
      };
      const updated = await apiFetch<EventAction>(
        `/api/events/${eventId}/actions/${action.id}`,
        { method: "PATCH", body: JSON.stringify(payload) }
      );
      onUpdated(updated);
      setShowResultForm(false);
    } catch (err) {
      setItemError(err instanceof ApiRequestError ? err.detail : "Fehler.");
    } finally {
      setSavingResult(false);
    }
  }

  return (
    <div className={`rounded-lg border p-4 ${isDone ? "bg-green-50 border-green-200" : "bg-white border-gray-200"}`}>
      <div className="flex items-start gap-3">
        <div className={`w-5 h-5 rounded-full flex-shrink-0 mt-0.5 flex items-center justify-center ${isDone ? "bg-green-500" : "bg-gray-200"}`}>
          {isDone && (
            <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
            </svg>
          )}
        </div>
        <div className="flex-1 min-w-0">
          <p className={`text-sm ${isDone ? "text-gray-500 line-through" : "text-gray-800"}`}>
            {action.action_text}
          </p>
          <div className="flex flex-wrap gap-3 mt-1.5 text-xs text-gray-400">
            {action.due_date && (
              <span>Fällig: <strong className="text-gray-600">{formatDate(action.due_date)}</strong></span>
            )}
            {isDone && action.done_at && (
              <span>Erledigt: <strong className="text-green-700">{formatDate(action.done_at)}</strong></span>
            )}
          </div>
          {action.result_text && (
            <p className="text-xs text-gray-600 mt-1.5 italic">{action.result_text}</p>
          )}
          {itemError && (
            <p className="text-xs text-red-600 mt-1">{itemError}</p>
          )}
          {showResultForm && (
            <form onSubmit={handleSaveResult} className="mt-3 space-y-2">
              <textarea
                value={resultText}
                onChange={(e) => setResultText(e.target.value)}
                rows={2}
                placeholder="Ergebnis / Abschlussnotiz (optional)"
                className={`${controlClass} resize-y`}
              />
              <div className="flex gap-2">
                <Button
                  type="submit"
                  size="sm"
                  loading={savingResult}
                  className="bg-ampel-gruen hover:brightness-110"
                >
                  Als erledigt markieren
                </Button>
                <Button type="button" variant="secondary" size="sm" onClick={() => setShowResultForm(false)}>
                  Abbrechen
                </Button>
              </div>
            </form>
          )}
        </div>
        {!isDone && !showResultForm && (
          <div className="flex gap-1 flex-shrink-0">
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={() => setShowResultForm(true)}
              className="text-green-700 border-green-300 hover:bg-green-50"
            >
              Erledigen
            </Button>
            <button
              onClick={handleMarkDone}
              disabled={markingDone}
              title="Schnell als erledigt markieren (ohne Ergebnistext)"
              className="p-1 text-gray-400 hover:text-green-600 transition-colors disabled:opacity-50"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

export function ActionList({ eventId, actions, onActionsChanged }: ActionListProps) {
  const [showAddForm, setShowAddForm] = useState(false);

  function handleAdded(newAction: EventAction) {
    onActionsChanged([...actions, newAction]);
    setShowAddForm(false);
  }

  function handleUpdated(updated: EventAction) {
    onActionsChanged(actions.map((a) => (a.id === updated.id ? updated : a)));
  }

  const doneCount = actions.filter((a) => !!a.done_at).length;
  const progressPct = actions.length > 0 ? Math.round((doneCount / actions.length) * 100) : 0;

  return (
    <div>
      <div className="flex items-center justify-between mb-1.5">
        <h3 className="text-base font-bold text-petrol-800">Maßnahmen</h3>
        <div className="flex items-center gap-3">
          {actions.length > 0 && (
            <span className="text-xs font-medium text-gray-500">
              {doneCount} von {actions.length} erledigt
            </span>
          )}
          {!showAddForm && (
            <button
              onClick={() => setShowAddForm(true)}
              className="flex items-center gap-1 text-xs font-semibold text-petrol-700 hover:text-cta transition-colors"
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
              </svg>
              Maßnahme hinzufügen
            </button>
          )}
        </div>
      </div>

      {actions.length > 0 && (
        <div className="h-1.5 rounded-full bg-gray-100 overflow-hidden mb-4">
          <div
            className="h-full rounded-full bg-ampel-gruen transition-all"
            style={{ width: `${progressPct}%` }}
          />
        </div>
      )}

      {actions.length === 0 && !showAddForm ? (
        <EmptyState
          title="Noch keine Maßnahmen erfasst"
          description="Halten Sie hier Korrektur- und Vorsorgemaßnahmen zum Ereignis fest."
        />
      ) : (
        <div className="space-y-2">
          {actions.map((action) => (
            <ActionItem
              key={action.id}
              action={action}
              eventId={eventId}
              onUpdated={handleUpdated}
            />
          ))}
        </div>
      )}

      {showAddForm && (
        <AddActionForm
          eventId={eventId}
          onAdded={handleAdded}
          onCancel={() => setShowAddForm(false)}
        />
      )}
    </div>
  );
}
