"use client";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { Document, GeneratorTemplate, Org } from "@/lib/types";
import { QbBadge } from "./QbBadge";
import { ClassificationBadge } from "./ClassificationBadge";
import { DOC_TYPE_LABELS } from "./constants";
import { friendlyGeneratorError } from "@/lib/generator-labels";
import { hasCapability } from "@/lib/capabilities";
import { UpgradeHint } from "@/components/ui/UpgradeHint";

// ─── Props ────────────────────────────────────────────────────────────────────

interface GeneratorPanelProps {
  onGenerated: () => void;
  /** true = Demo/kostenloser Tarif — zeigt einen Hinweis im Panel */
  isDemo?: boolean;
  /** Org für Capability-Gating (generator). Während Trial sind Pro-Caps aktiv. */
  org?: Org | null;
}

// ─── Inline extra-fields form per template ───────────────────────────────────

interface ExtraFieldsFormProps {
  template: GeneratorTemplate;
  onGenerated: () => void;
}

function ExtraFieldsForm({ template, onGenerated }: ExtraFieldsFormProps) {
  const [values, setValues] = useState<Record<string, string>>(
    Object.fromEntries(template.extra_fields.map((f) => [f.key, ""]))
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  function handleChange(key: string, val: string) {
    setValues((prev) => ({ ...prev, [key]: val }));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setSuccess(false);
    try {
      // Filter out empty values so backend can use defaults where appropriate
      const context: Record<string, string> = Object.fromEntries(
        Object.entries(values).filter(([, v]) => v.trim() !== "")
      );
      await apiFetch<Document>("/api/generator/generate", {
        method: "POST",
        body: JSON.stringify({ template_id: template.id, context }),
      });
      setSuccess(true);
      onGenerated();
    } catch (err) {
      setError(friendlyGeneratorError(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mt-3 space-y-3">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {template.extra_fields.map((field) => (
          <div key={field.key} className={field.multiline ? "sm:col-span-2" : undefined}>
            <label className="block text-xs font-medium text-gray-600 mb-1">
              {field.label}
            </label>
            {field.multiline ? (
              <textarea
                rows={4}
                value={values[field.key] ?? ""}
                onChange={(e) => handleChange(field.key, e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1]"
                placeholder="Tatsächlich gelebte Abläufe, Zuständigkeiten, Intervalle, eingesetzte Mittel … – fließen wörtlich ins Dokument ein."
              />
            ) : (
              <input
                type="text"
                value={values[field.key] ?? ""}
                onChange={(e) => handleChange(field.key, e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1]"
                placeholder={field.label}
              />
            )}
          </div>
        ))}
      </div>
      {error && (
        <p className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
          {error}
        </p>
      )}
      {success && (
        <p className="text-xs text-green-700 bg-green-50 border border-green-200 rounded-lg px-3 py-2">
          Entwurf erfolgreich generiert und in die Prüfungsmappe gelegt.
        </p>
      )}
      <button
        type="submit"
        disabled={loading}
        className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-[#2E86C1] rounded-lg hover:bg-[#1A5276] disabled:opacity-60 transition-colors"
      >
        {loading ? (
          <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
        ) : (
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
        )}
        {loading ? "Wird generiert …" : "Entwurf erzeugen"}
      </button>
    </form>
  );
}

// ─── Template card ────────────────────────────────────────────────────────────

interface TemplateCardProps {
  template: GeneratorTemplate;
  onGenerated: () => void;
}

function TemplateCard({ template, onGenerated }: TemplateCardProps) {
  const [expanded, setExpanded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const hasExtraFields = template.extra_fields.length > 0;
  const docTypeLabel = DOC_TYPE_LABELS[template.doc_type] ?? template.doc_type;

  async function handleGenerateDirect() {
    setLoading(true);
    setError(null);
    setSuccess(false);
    try {
      await apiFetch<Document>("/api/generator/generate", {
        method: "POST",
        body: JSON.stringify({ template_id: template.id }),
      });
      setSuccess(true);
      onGenerated();
    } catch (err) {
      setError(friendlyGeneratorError(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4 hover:border-[#2E86C1]/40 transition-colors">
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2 mb-1">
            <h3 className="text-sm font-semibold text-gray-900 truncate">{template.title}</h3>
            <QbBadge qbKey={template.qb_key} />
            {template.classification && (
              <ClassificationBadge classification={template.classification} />
            )}
            <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-gray-500">
              {docTypeLabel}
            </span>
          </div>
          {template.description && (
            <p className="text-xs text-gray-500 mt-1 line-clamp-2">{template.description}</p>
          )}
        </div>

        {/* Action button */}
        {hasExtraFields ? (
          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            className="flex-shrink-0 flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-[#1A5276] border border-[#1A5276] rounded-lg hover:bg-[#eaf0f6] transition-colors"
            aria-expanded={expanded}
          >
            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            {expanded ? "Schließen" : "Entwurf erzeugen"}
          </button>
        ) : (
          <button
            type="button"
            onClick={handleGenerateDirect}
            disabled={loading}
            className="flex-shrink-0 flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-white bg-[#2E86C1] rounded-lg hover:bg-[#1A5276] disabled:opacity-60 transition-colors"
          >
            {loading ? (
              <span className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
            ) : (
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            )}
            {loading ? "Generiert …" : "Entwurf erzeugen"}
          </button>
        )}
      </div>

      {/* Inline error / success for direct generate */}
      {!hasExtraFields && error && (
        <p className="mt-2 text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
          {error}
        </p>
      )}
      {!hasExtraFields && success && (
        <p className="mt-2 text-xs text-green-700 bg-green-50 border border-green-200 rounded-lg px-3 py-2">
          Entwurf erfolgreich generiert und in die Prüfungsmappe gelegt.
        </p>
      )}

      {/* Expandable extra-fields form */}
      {hasExtraFields && expanded && (
        <ExtraFieldsForm template={template} onGenerated={() => { onGenerated(); setExpanded(false); }} />
      )}
    </div>
  );
}

// ─── GeneratorPanel ───────────────────────────────────────────────────────────

export function GeneratorPanel({ onGenerated, isDemo = false, org }: GeneratorPanelProps) {
  const [templates, setTemplates] = useState<GeneratorTemplate[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState(false);

  // Capability-Gating (soft): Generator nur ab Pro (im Trial freigeschaltet).
  const canGenerate = hasCapability(org, "generator");

  const loadTemplates = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<GeneratorTemplate[]>("/api/generator/templates");
      setTemplates(data);
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.detail : "Vorlagen konnten nicht geladen werden.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (open && canGenerate) {
      loadTemplates();
    }
  }, [open, canGenerate, loadTemplates]);

  return (
    <div className="bg-white rounded-xl border border-[#2E86C1]/30 overflow-hidden">
      {/* ── Header / toggle ──────────────────────────────────────────────────── */}
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center gap-3 px-5 py-4 text-left hover:bg-[#eaf0f6]/50 transition-colors"
        aria-expanded={open}
      >
        <div className="w-9 h-9 rounded-lg bg-[#2E86C1]/10 flex items-center justify-center flex-shrink-0">
          <svg className="w-5 h-5 text-[#2E86C1]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
          </svg>
        </div>
        <div className="flex-1">
          <h2 className="text-base font-semibold text-[#1A5276]">Vorlage erzeugen</h2>
          <p className="text-xs text-gray-500 mt-0.5">
            Fehlende Dokumente automatisch als Entwurf generieren und in die Prüfungsmappe legen.
          </p>
        </div>
        <svg
          className={`w-5 h-5 text-gray-400 flex-shrink-0 transition-transform ${open ? "rotate-180" : ""}`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {/* ── Panel body ───────────────────────────────────────────────────────── */}
      {open && !canGenerate && (
        <div className="px-5 pb-5 pt-4 border-t border-gray-100">
          <UpgradeHint
            cap="generator"
            title="Dokumente automatisch generieren"
            description="Erzeugen Sie fehlende Dokumente als prüfungstaugliche Entwürfe und legen Sie sie direkt in die Prüfungsmappe. Diese Funktion ist ab dem Pro-Tarif verfügbar."
          />
        </div>
      )}

      {open && canGenerate && (
        <div className="px-5 pb-5 border-t border-gray-100">
          {/* Entwurf-Hinweis-Banner */}
          <div className="flex items-start gap-3 bg-amber-50 border border-amber-200 rounded-lg px-4 py-3 mt-4 mb-4 text-sm text-amber-800">
            <svg className="w-5 h-5 text-amber-500 flex-shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            <span>
              <strong>Hinweis:</strong> Generierte Dokumente sind <strong>ENTWÜRFE</strong> und müssen vor
              Verwendung fachlich und rechtlich geprüft und freigegeben werden.
            </span>
          </div>

          {/* Demo-Tarif-Hinweis */}
          {isDemo && (
            <div
              role="note"
              className="flex items-start gap-3 bg-blue-50 border border-blue-200 rounded-lg px-4 py-3 mb-4 text-sm text-blue-800"
            >
              <svg className="w-5 h-5 text-blue-400 flex-shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5} aria-hidden="true">
                <path strokeLinecap="round" strokeLinejoin="round" d="M11.25 11.25l.041-.02a.75.75 0 011.063.852l-.708 2.836a.75.75 0 001.063.853l.041-.021M21 12a9 9 0 11-18 0 9 9 0 0118 0zm-9-3.75h.008v.008H12V8.25z" />
              </svg>
              <span>
                <strong>Demo-Modus:</strong> Im Demo werden Vorlagen als wasserzeichengeschützte PDFs angezeigt und sind nicht kopierbar.{" "}
                Word-Dateien und kopierbare PDFs sind nach Freischaltung Ihres Zugangs verfügbar.
              </span>
            </div>
          )}

          {/* Loading state */}
          {loading && (
            <div className="flex items-center justify-center h-24">
              <span className="w-6 h-6 border-4 border-[#2E86C1] border-t-transparent rounded-full animate-spin" />
            </div>
          )}

          {/* Error state */}
          {!loading && error && (
            <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-red-700 text-sm flex items-center gap-2">
              <svg className="w-4 h-4 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
              {error}
              <button onClick={loadTemplates} className="ml-auto underline text-xs hover:no-underline">
                Erneut versuchen
              </button>
            </div>
          )}

          {/* Empty state */}
          {!loading && !error && templates.length === 0 && (
            <p className="text-sm text-gray-500 text-center py-6">
              Keine Vorlagen verfügbar.
            </p>
          )}

          {/* Template list */}
          {!loading && !error && templates.length > 0 && (
            <div className="space-y-3">
              {templates.map((tpl) => (
                <TemplateCard key={tpl.id} template={tpl} onGenerated={onGenerated} />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
