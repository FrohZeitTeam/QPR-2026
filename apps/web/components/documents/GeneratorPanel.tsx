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
import { Button, Alert, Spinner, controlClass } from "@/components/ui";

// ─── Props ────────────────────────────────────────────────────────────────────

interface GeneratorPanelProps {
  onGenerated: () => void;
  /** true = Demo/kostenloser Tarif — zeigt einen Hinweis im Panel */
  isDemo?: boolean;
  /** Org für Capability-Gating (generator). Während Trial sind Pro-Caps aktiv. */
  org?: Org | null;
  /** Anzahl offener Soll-Einträge (fehlende Pflicht-Slots) für den CTA-Text. */
  openCount?: number;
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
                className={`${controlClass} resize-y`}
                placeholder="Tatsächlich gelebte Abläufe, Zuständigkeiten, Intervalle, eingesetzte Mittel … – fließen wörtlich ins Dokument ein."
              />
            ) : (
              <input
                type="text"
                value={values[field.key] ?? ""}
                onChange={(e) => handleChange(field.key, e.target.value)}
                className={controlClass}
                placeholder={field.label}
              />
            )}
          </div>
        ))}
      </div>
      {error && <Alert tone="error">{error}</Alert>}
      {success && (
        <Alert tone="success">Entwurf erfolgreich generiert und in die Prüfungsmappe gelegt.</Alert>
      )}
      <Button type="submit" loading={loading}>
        {loading ? "Wird generiert …" : "Entwurf erzeugen"}
      </Button>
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
    <div className="bg-white rounded-xl border border-gray-200 p-4 hover:border-cta/40 transition-colors">
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2 mb-1">
            <h3 className="text-sm font-semibold text-petrol-800 truncate">{template.title}</h3>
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
          <Button
            type="button"
            variant="secondary"
            size="sm"
            className="shrink-0"
            onClick={() => setExpanded((v) => !v)}
            aria-expanded={expanded}
          >
            {expanded ? "Schließen" : "Entwurf erzeugen"}
          </Button>
        ) : (
          <Button
            type="button"
            size="sm"
            className="shrink-0 bg-cta hover:bg-cta-hover"
            onClick={handleGenerateDirect}
            loading={loading}
          >
            {loading ? "Generiert …" : "Entwurf erzeugen"}
          </Button>
        )}
      </div>

      {/* Inline error / success for direct generate */}
      {!hasExtraFields && error && (
        <div className="mt-2"><Alert tone="error">{error}</Alert></div>
      )}
      {!hasExtraFields && success && (
        <div className="mt-2">
          <Alert tone="success">Entwurf erfolgreich generiert und in die Prüfungsmappe gelegt.</Alert>
        </div>
      )}

      {/* Expandable extra-fields form */}
      {hasExtraFields && expanded && (
        <ExtraFieldsForm template={template} onGenerated={() => { onGenerated(); setExpanded(false); }} />
      )}
    </div>
  );
}

// ─── GeneratorPanel ───────────────────────────────────────────────────────────

export function GeneratorPanel({ onGenerated, isDemo = false, org, openCount }: GeneratorPanelProps) {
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

  const hasOpen = typeof openCount === "number" && openCount > 0;

  return (
    <div className="rounded-2xl shadow-sm overflow-hidden border border-petrol-700/20">
      {/* ── Prominenter Generator-CTA-Block ──────────────────────────────────── */}
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center gap-5 px-6 py-5 text-left bg-gradient-to-br from-petrol-600 to-petrol-800 text-white transition-shadow hover:shadow-lg"
        aria-expanded={open}
      >
        <div className="w-14 h-14 rounded-2xl bg-white/15 flex items-center justify-center flex-shrink-0">
          <svg className="w-7 h-7 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round">
            <path d="M12 3l1.9 4.6L18.5 9l-4.6 1.4L12 15l-1.9-4.6L5.5 9l4.6-1.4L12 3z" />
            <path d="M19 14l.8 2 2 .8-2 .8-.8 2-.8-2-2-.8 2-.8.8-2z" />
          </svg>
        </div>
        <div className="flex-1 min-w-0">
          <h2 className="text-lg font-bold">Fehlende Unterlagen automatisch erzeugen</h2>
          <p className="text-sm text-white/85 mt-1 leading-snug max-w-[54ch]">
            {hasOpen
              ? `Sie haben ${openCount} offene Soll-Einträge. Erzeugen Sie passende, QPR-konforme Vorlagen-Entwürfe mit einem Klick – inklusive Ihrer Stammdaten.`
              : "Erzeugen Sie passende, QPR-konforme Vorlagen-Entwürfe mit einem Klick – inklusive Ihrer Stammdaten – und legen Sie sie direkt in die Prüfungsmappe."}
          </p>
        </div>
        <span className="flex-shrink-0 inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-bold text-petrol-800 shadow-md">
          {open ? "Schließen" : "Vorlage erzeugen"}
          <svg
            className={`w-4 h-4 transition-transform ${open ? "rotate-180" : ""}`}
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2.5}
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
          </svg>
        </span>
      </button>

      {/* ── Panel body ───────────────────────────────────────────────────────── */}
      <div className="bg-white">
      {/* (Wrapper für Body-Hintergrund) */}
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
          <Alert tone="warning" className="mt-4 mb-4">
            <strong>Hinweis:</strong> Generierte Dokumente sind <strong>Entwürfe</strong> und müssen vor
            Verwendung fachlich und rechtlich geprüft und freigegeben werden.
          </Alert>

          {/* Demo-Tarif-Hinweis */}
          {isDemo && (
            <Alert tone="info" className="mb-4">
              <strong>Demo-Modus:</strong> Im Demo werden Vorlagen als wasserzeichengeschützte PDFs
              angezeigt und sind nicht kopierbar. Word-Dateien und kopierbare PDFs sind nach
              Freischaltung Ihres Zugangs verfügbar.
            </Alert>
          )}

          {/* Loading state */}
          {loading && (
            <div className="flex items-center justify-center h-24 text-cta">
              <Spinner size={24} />
            </div>
          )}

          {/* Error state */}
          {!loading && error && (
            <Alert tone="error">
              <div className="flex flex-wrap items-center gap-3">
                <span className="flex-1">{error}</span>
                <Button variant="secondary" size="sm" onClick={loadTemplates}>
                  Erneut versuchen
                </Button>
              </div>
            </Alert>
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
    </div>
  );
}
