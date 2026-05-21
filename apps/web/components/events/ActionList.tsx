"use client";

import { useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { EventAction, EventActionCreateRequest, EventActionUpdateRequest } from "@/lib/types";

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
      {error && (
        <div className="bg-red-50 border border-red-200 rounded p-2 text-red-700 text-xs">
          {error}
        </div>
      )}
      <div>
        <label className="block text-xs font-medium text-gray-700 mb-1">
          Maßnahme <span className="text-red-500">*</span>
        </label>
        <textarea
          value={actionText}
          onChange={(e) => setActionText(e.target.value)}
          rows={2}
          placeholder="Beschreiben Sie die Maßnahme …"
          required
          className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] resize-none"
        />
      </div>
      <div>
        <label className="block text-xs font-medium text-gray-700 mb-1">Fälligkeitsdatum</label>
        <input
          type="date"
          value={dueDate}
          onChange={(e) => setDueDate(e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1]"
        />
      </div>
      <div className="flex justify-end gap-2">
        <button
          type="button"
          onClick={onCancel}
          className="px-3 py-1.5 text-xs font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
        >
          Abbrechen
        </button>
        <button
          type="submit"
          disabled={saving}
          className="px-3 py-1.5 text-xs font-medium text-white bg-[#1A5276] rounded-lg hover:bg-[#2E86C1] disabled:opacity-60 transition-colors"
        >
          {saving ? "Speichern …" : "Maßnahme hinzufügen"}
        </button>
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
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-[#2E86C1] resize-none"
              />
              <div className="flex gap-2">
                <button
                  type="submit"
                  disabled={savingResult}
                  className="px-3 py-1 text-xs font-medium text-white bg-green-600 rounded-lg hover:bg-green-700 disabled:opacity-60 transition-colors"
                >
                  {savingResult ? "…" : "Als erledigt markieren"}
                </button>
                <button
                  type="button"
                  onClick={() => setShowResultForm(false)}
                  className="px-3 py-1 text-xs font-medium text-gray-600 bg-gray-100 rounded-lg hover:bg-gray-200 transition-colors"
                >
                  Abbrechen
                </button>
              </div>
            </form>
          )}
        </div>
        {!isDone && !showResultForm && (
          <div className="flex gap-1 flex-shrink-0">
            <button
              onClick={() => setShowResultForm(true)}
              className="px-2 py-1 text-xs font-medium text-green-700 border border-green-300 rounded-lg hover:bg-green-50 transition-colors"
            >
              Erledigen
            </button>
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

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-700">
          Maßnahmen
          {actions.length > 0 && (
            <span className="ml-2 text-xs font-normal text-gray-400">
              {doneCount}/{actions.length} erledigt
            </span>
          )}
        </h3>
        {!showAddForm && (
          <button
            onClick={() => setShowAddForm(true)}
            className="flex items-center gap-1 text-xs font-medium text-[#1A5276] hover:text-[#2E86C1] transition-colors"
          >
            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
            </svg>
            Maßnahme hinzufügen
          </button>
        )}
      </div>

      {actions.length === 0 && !showAddForm ? (
        <div className="text-center py-6 text-sm text-gray-400 border border-dashed border-gray-200 rounded-lg">
          Noch keine Maßnahmen erfasst.
        </div>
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
