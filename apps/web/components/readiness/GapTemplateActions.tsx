"use client";

/**
 * GapTemplateActions
 *
 * Zeigt pro Qualitätsbereich passende Generator-Vorlagen an und erlaubt das
 * direkte Erzeugen eines Dokument-Entwurfs aus der Lückenliste heraus.
 *
 * Technische Hinweise:
 * - Templates werden client-seitig nach qb_key gefiltert.
 * - Die GAPS-Antwort enthält keine answer_id; daher wird der Entwurf nur mit
 *   assessment_id generiert (kein automatischer Nachweis-Link).
 * - KI-Vorlagen (classification "KI") können bei fehlendem API-Key 503 liefern.
 */

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { Document, GeneratorTemplate } from "@/lib/types";
import { DOC_TYPE_LABELS } from "@/components/documents/constants";

// ─── Props ────────────────────────────────────────────────────────────────────

interface GapTemplateActionsProps {
  /** QB-Schlüssel dieser Gruppe, z. B. "QB1". */
  qbKey: string;
  /** Assessment-ID aus der Route — wird beim Generieren mitgeschickt. */
  assessmentId: number;
  /**
   * Optional: answer_id, falls die Gaps-API diese künftig pro Lücke liefert.
   * Wenn vorhanden, wird der Entwurf direkt als Nachweis an die Antwort verknüpft.
   */
  answerId?: number | null;
}

// ─── Fehlertext ───────────────────────────────────────────────────────────────

function friendlyError(err: unknown): string {
  if (err instanceof ApiRequestError) {
    if (err.status === 503) {
      return "KI-Funktion nicht aktiviert. Bitte prüfen Sie Ihre Konfiguration oder wählen Sie eine Vorlage ohne KI-Klassifizierung.";
    }
    return err.detail;
  }
  return "Generierung fehlgeschlagen. Bitte versuchen Sie es erneut.";
}

// ─── Extra-Fields-Formular ────────────────────────────────────────────────────

interface ExtraFieldsFormProps {
  template: GeneratorTemplate;
  assessmentId: number;
  answerId?: number | null;
  onSuccess: () => void;
  onCancel: () => void;
}

function ExtraFieldsForm({
  template,
  assessmentId,
  answerId,
  onSuccess,
  onCancel,
}: ExtraFieldsFormProps) {
  const [values, setValues] = useState<Record<string, string>>(
    Object.fromEntries(template.extra_fields.map((f) => [f.key, ""]))
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function handleChange(key: string, val: string) {
    setValues((prev) => ({ ...prev, [key]: val }));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const context: Record<string, string> = Object.fromEntries(
        Object.entries(values).filter(([, v]) => v.trim() !== "")
      );
      await apiFetch<Document>("/api/generator/generate", {
        method: "POST",
        body: JSON.stringify({
          template_id: template.id,
          context: Object.keys(context).length > 0 ? context : undefined,
          assessment_id: assessmentId,
          ...(answerId != null ? { answer_id: answerId } : {}),
        }),
      });
      onSuccess();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mt-2 space-y-3">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {template.extra_fields.map((field) => (
          <div key={field.key}>
            <label className="block text-xs font-medium text-gray-600 mb-1">
              {field.label}
            </label>
            <input
              type="text"
              value={values[field.key] ?? ""}
              onChange={(e) => handleChange(field.key, e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1]"
              placeholder={field.label}
            />
          </div>
        ))}
      </div>

      {error && (
        <p className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
          {error}
        </p>
      )}

      <div className="flex items-center gap-2">
        <button
          type="submit"
          disabled={loading}
          className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium text-white bg-[#2E86C1] rounded-lg hover:bg-[#1A5276] disabled:opacity-60 transition-colors"
        >
          {loading ? (
            <span className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
          ) : (
            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          )}
          {loading ? "Wird erstellt …" : "Entwurf erzeugen"}
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="px-3 py-1.5 text-xs font-medium text-gray-600 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
        >
          Abbrechen
        </button>
      </div>
    </form>
  );
}

// ─── Einzel-Vorlage ───────────────────────────────────────────────────────────

interface TemplateActionItemProps {
  template: GeneratorTemplate;
  assessmentId: number;
  answerId?: number | null;
}

function TemplateActionItem({ template, assessmentId, answerId }: TemplateActionItemProps) {
  const [expanded, setExpanded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const hasExtraFields = template.extra_fields.length > 0;
  const docTypeLabel = DOC_TYPE_LABELS[template.doc_type] ?? template.doc_type;
  const isKI = template.classification === "KI";

  async function handleGenerateDirect() {
    setLoading(true);
    setError(null);
    setSuccess(false);
    try {
      await apiFetch<Document>("/api/generator/generate", {
        method: "POST",
        body: JSON.stringify({
          template_id: template.id,
          assessment_id: assessmentId,
          ...(answerId != null ? { answer_id: answerId } : {}),
        }),
      });
      setSuccess(true);
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setLoading(false);
    }
  }

  function handleSuccess() {
    setSuccess(true);
    setExpanded(false);
  }

  return (
    <div className="rounded-lg border border-gray-200 bg-white px-3 py-2.5">
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-1.5 mb-0.5">
            <span className="text-sm font-medium text-gray-800 truncate">
              {template.title}
            </span>
            {isKI && (
              <span className="inline-flex items-center px-1.5 py-0.5 rounded text-xs font-medium bg-amber-50 text-amber-700 border border-amber-200">
                KI
              </span>
            )}
            <span className="inline-flex items-center px-1.5 py-0.5 rounded text-xs font-medium bg-gray-100 text-gray-500">
              {docTypeLabel}
            </span>
          </div>
          {template.description && (
            <p className="text-xs text-gray-500 leading-relaxed line-clamp-2">
              {template.description}
            </p>
          )}
        </div>

        {/* Aktion-Button */}
        {!success && (
          hasExtraFields ? (
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              className="flex-shrink-0 flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium text-[#1A5276] border border-[#1A5276] rounded-lg hover:bg-[#eaf0f6] transition-colors"
              aria-expanded={expanded}
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              {expanded ? "Schließen" : "Entwurf erstellen"}
            </button>
          ) : (
            <button
              type="button"
              onClick={handleGenerateDirect}
              disabled={loading}
              className="flex-shrink-0 flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium text-white bg-[#2E86C1] rounded-lg hover:bg-[#1A5276] disabled:opacity-60 transition-colors"
            >
              {loading ? (
                <span className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
              ) : (
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              )}
              {loading ? "Erstellt …" : "Entwurf erstellen"}
            </button>
          )
        )}
      </div>

      {/* Fehlermeldung (direkt) */}
      {!hasExtraFields && error && (
        <p className="mt-2 text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
          {error}
        </p>
      )}

      {/* Erfolgsmeldung */}
      {success && (
        <div className="mt-2 rounded-lg bg-green-50 border border-green-200 px-3 py-2.5 text-xs text-green-800 space-y-1">
          <p className="font-semibold">
            Entwurf erstellt und in der Prüfungsmappe abgelegt.
          </p>
          <p>
            Bitte prüfen Sie den Entwurf und setzen Sie den Prüfpunkt nach
            fachlicher Prüfung auf „Erfüllt".
          </p>
          <Link
            href="/dokumente"
            className="inline-flex items-center gap-1 text-[#1A5276] font-medium hover:underline mt-0.5"
          >
            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M13 7l5 5m0 0l-5 5m5-5H6" />
            </svg>
            Zur Prüfungsmappe
          </Link>
        </div>
      )}

      {/* Inline-Formular für extra_fields */}
      {hasExtraFields && expanded && !success && (
        <ExtraFieldsForm
          template={template}
          assessmentId={assessmentId}
          answerId={answerId}
          onSuccess={handleSuccess}
          onCancel={() => setExpanded(false)}
        />
      )}
    </div>
  );
}

// ─── GapTemplateActions ───────────────────────────────────────────────────────

export function GapTemplateActions({ qbKey, assessmentId, answerId }: GapTemplateActionsProps) {
  const [templates, setTemplates] = useState<GeneratorTemplate[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState(false);

  const loadTemplates = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const all = await apiFetch<GeneratorTemplate[]>("/api/generator/templates");
      // Nur Vorlagen für diesen QB anzeigen
      const filtered = all.filter((t) => t.qb_key === qbKey);
      setTemplates(filtered);
    } catch (err) {
      setError(
        err instanceof ApiRequestError
          ? err.detail
          : "Vorlagen konnten nicht geladen werden."
      );
    } finally {
      setLoading(false);
    }
  }, [qbKey]);

  useEffect(() => {
    if (open && templates.length === 0 && !error) {
      loadTemplates();
    }
  }, [open, templates.length, error, loadTemplates]);

  // Wenn noch keine Daten: beim ersten Render kurz laden, um zu prüfen ob
  // überhaupt Vorlagen für diesen QB existieren (entscheidet ob Button gezeigt wird).
  const [initialChecked, setInitialChecked] = useState(false);
  const [hasTemplates, setHasTemplates] = useState<boolean | null>(null);

  useEffect(() => {
    if (initialChecked) return;
    setInitialChecked(true);

    apiFetch<GeneratorTemplate[]>("/api/generator/templates")
      .then((all) => {
        const filtered = all.filter((t) => t.qb_key === qbKey);
        setHasTemplates(filtered.length > 0);
        setTemplates(filtered);
      })
      .catch(() => {
        // Bei Fehler: Button trotzdem zeigen, Fehler wird beim Öffnen angezeigt
        setHasTemplates(true);
      });
  }, [initialChecked, qbKey]);

  // Keine Vorlagen für diesen QB → nichts rendern
  if (hasTemplates === false) return null;
  // Noch nicht geprüft → nichts rendern (kein Flicker)
  if (hasTemplates === null) return null;

  return (
    <div className="mt-3">
      {/* Toggle-Button */}
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-2 text-xs font-medium text-[#1A5276] hover:text-[#144060] transition-colors"
        aria-expanded={open}
      >
        <div className="w-5 h-5 rounded bg-[#2E86C1]/10 flex items-center justify-center flex-shrink-0">
          <svg className="w-3 h-3 text-[#2E86C1]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
          </svg>
        </div>
        Passenden Entwurf erstellen
        <svg
          className={`w-3.5 h-3.5 text-gray-400 transition-transform ${open ? "rotate-180" : ""}`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {/* Panel */}
      {open && (
        <div className="mt-2 space-y-2">
          {/* ENTWURF-Disclaimer */}
          <div className="flex items-start gap-2 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 text-xs text-amber-800">
            <svg className="w-3.5 h-3.5 text-amber-500 flex-shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            <span>
              <strong>ENTWURF:</strong> Generierte Dokumente müssen vor Verwendung
              fachlich und rechtlich geprüft und freigegeben werden. Da die Lückenliste
              keine Antwort-ID enthält, wird der Entwurf ohne direkten Nachweis-Link
              in der Prüfungsmappe abgelegt.
            </span>
          </div>

          {/* Lade-Zustand */}
          {loading && (
            <div className="flex items-center justify-center h-10">
              <span className="w-4 h-4 border-2 border-[#2E86C1] border-t-transparent rounded-full animate-spin" />
            </div>
          )}

          {/* Fehler-Zustand */}
          {!loading && error && (
            <div className="flex items-center gap-2 bg-red-50 border border-red-200 rounded-lg px-3 py-2 text-xs text-red-700">
              {error}
              <button
                type="button"
                onClick={loadTemplates}
                className="ml-auto underline hover:no-underline"
              >
                Erneut versuchen
              </button>
            </div>
          )}

          {/* Vorlage-Liste */}
          {!loading && !error && templates.length > 0 && (
            <div className="space-y-2">
              {templates.map((tpl) => (
                <TemplateActionItem
                  key={tpl.id}
                  template={tpl}
                  assessmentId={assessmentId}
                  answerId={answerId}
                />
              ))}
            </div>
          )}

          {/* Keine Vorlagen (sollte durch hasTemplates-Check verhindert werden) */}
          {!loading && !error && templates.length === 0 && (
            <p className="text-xs text-gray-500 py-2">
              Keine passenden Vorlagen für diesen Qualitätsbereich verfügbar.
            </p>
          )}
        </div>
      )}
    </div>
  );
}
