"use client";

/**
 * DraftsPanel — Liste der document_template_drafts der Org.
 *
 * Backend-Stand (aktuell): GET/PUT /api/cockpit/document-drafts/{template_key}
 * existiert pro Draft, aber NOCH KEIN Listen-Endpoint. Wir versuchen einen
 * (geplanten) GET /api/cockpit/document-drafts; wenn der Endpoint 404 wirft,
 * iterieren wir best-effort ueber bekannte Generator-Templates und sammeln
 * vorhandene Drafts auf — so sieht der User wenigstens das, was er schon
 * angelegt hat.
 *
 * "+ Neuer Entwurf" oeffnet ein Modal mit Template-Key-Input + optionalem
 * Atlas-Template-Selektor als Basis. Beim Submit navigieren wir direkt zur
 * neuen Editor-Route — Auto-Save legt den Draft beim ersten Tippen an.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Alert, Button, Card, EmptyState, Spinner } from "@/components/ui";
import type { GeneratorTemplate } from "@/lib/types";

interface DraftSummary {
  template_key: string;
  updated_at: string;
  updated_by: number | null;
  // Optional vom Backend — defensiv: kann fehlen.
  title?: string | null;
  preview?: string | null;
  content_html?: string | null;
}

interface DraftsPanelProps {
  filter: string;
  onCountChange?: (count: number) => void;
}

const NEW_KEY_RE = /^[a-z0-9][a-z0-9_-]{0,119}$/;

function formatUpdated(iso: string): string {
  try {
    const d = new Date(iso);
    return d.toLocaleDateString("de-DE", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    });
  } catch {
    return iso;
  }
}

/**
 * Faellt der Listen-Endpoint aus, iterieren wir best-effort ueber bekannte
 * Generator-Templates und sammeln Drafts auf, deren content_html nicht leer
 * ist. Das ist langsamer als ein echter Listen-Endpoint, aber crasht nicht.
 */
async function loadDraftsFallback(): Promise<DraftSummary[]> {
  let templates: GeneratorTemplate[] = [];
  try {
    templates = await apiFetch<GeneratorTemplate[]>("/api/generator/templates");
  } catch {
    return [];
  }
  const results: DraftSummary[] = [];
  await Promise.all(
    templates.map(async (tpl) => {
      try {
        const d = await apiFetch<{
          template_key: string;
          content_html: string;
          updated_at: string;
          updated_by: number | null;
        }>(`/api/cockpit/document-drafts/${encodeURIComponent(tpl.id)}`);
        if (d.content_html && d.content_html.trim().length > 0) {
          results.push({
            template_key: d.template_key,
            updated_at: d.updated_at,
            updated_by: d.updated_by,
            title: tpl.title,
            preview: d.content_html.replace(/<[^>]+>/g, " ").slice(0, 200),
          });
        }
      } catch {
        // 404 / 4xx ignorieren — kein Draft fuer dieses Template.
      }
    }),
  );
  return results.sort((a, b) => (a.updated_at < b.updated_at ? 1 : -1));
}

export function DraftsPanel({ filter, onCountChange }: DraftsPanelProps) {
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [drafts, setDrafts] = useState<DraftSummary[]>([]);
  const [newOpen, setNewOpen] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // Geplanter Listen-Endpoint — wenn vorhanden: nehmen.
      const data = await apiFetch<DraftSummary[]>("/api/cockpit/document-drafts");
      setDrafts(data);
      onCountChange?.(data.length);
    } catch (err) {
      if (err instanceof ApiRequestError && (err.status === 404 || err.status === 405)) {
        // Kein Listen-Endpoint — Fallback ueber bekannte Template-Keys.
        const fallback = await loadDraftsFallback();
        setDrafts(fallback);
        onCountChange?.(fallback.length);
      } else {
        setError(
          err instanceof ApiRequestError
            ? err.detail
            : "Drafts konnten nicht geladen werden.",
        );
        onCountChange?.(0);
      }
    } finally {
      setLoading(false);
    }
  }, [onCountChange]);

  useEffect(() => {
    load();
  }, [load]);

  const needle = filter.trim().toLowerCase();
  const visible = needle
    ? drafts.filter(
        (d) =>
          d.template_key.toLowerCase().includes(needle) ||
          (d.title ?? "").toLowerCase().includes(needle),
      )
    : drafts;

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-end">
        <Button size="sm" onClick={() => setNewOpen(true)} data-testid="drafts-new">
          + Neuer Entwurf
        </Button>
      </div>

      {loading && (
        <div className="flex items-center justify-center h-40 text-cta">
          <Spinner size={32} />
        </div>
      )}

      {!loading && error && (
        <Alert tone="error">
          <div className="flex flex-wrap items-center gap-3">
            <span className="flex-1">{error}</span>
            <Button variant="secondary" size="sm" onClick={load}>
              Erneut versuchen
            </Button>
          </div>
        </Alert>
      )}

      {!loading && !error && drafts.length === 0 && (
        <EmptyState
          title="Du hast noch keinen Entwurf"
          description="Lege einen neuen Entwurf an — alternativ kannst du ein Atlas-Template als Basis waehlen."
        />
      )}

      {!loading && !error && drafts.length > 0 && visible.length === 0 && (
        <EmptyState
          title="Keine Drafts passen zum Filter"
          description="Passen Sie den Filter an oder loeschen Sie ihn."
        />
      )}

      {!loading && !error && visible.length > 0 && (
        <ul className="space-y-3">
          {visible.map((d) => (
            <li key={d.template_key}>
              <Card className="p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-semibold text-petrol-800 truncate">
                      {d.title ?? d.template_key}
                    </p>
                    <p className="text-xs text-gray-500 mt-0.5 truncate">
                      Key: {d.template_key} · Zuletzt geaendert{" "}
                      {formatUpdated(d.updated_at)}
                    </p>
                    {d.preview && (
                      <p className="text-xs text-gray-600 mt-2 line-clamp-2">
                        {d.preview}
                      </p>
                    )}
                  </div>
                  <Link
                    href={`/dokumente/drafts/${encodeURIComponent(d.template_key)}`}
                    className="inline-flex items-center justify-center rounded-lg bg-petrol-700 px-3 py-1.5 text-sm font-medium text-white transition-colors hover:bg-petrol-800"
                    data-testid="drafts-edit"
                  >
                    Weiterbearbeiten
                  </Link>
                </div>
              </Card>
            </li>
          ))}
        </ul>
      )}

      {newOpen && (
        <NewDraftModal
          onClose={() => setNewOpen(false)}
          onCreate={(key) => {
            setNewOpen(false);
            router.push(`/dokumente/drafts/${encodeURIComponent(key)}`);
          }}
        />
      )}
    </div>
  );
}

// ─── NewDraftModal ───────────────────────────────────────────────────────────

interface NewDraftModalProps {
  onClose: () => void;
  onCreate: (templateKey: string) => void;
}

function NewDraftModal({ onClose, onCreate }: NewDraftModalProps) {
  const [key, setKey] = useState("");
  const [base, setBase] = useState<string>("");
  const [templates, setTemplates] = useState<GeneratorTemplate[] | null>(null);
  const [loadErr, setLoadErr] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<GeneratorTemplate[]>("/api/generator/templates")
      .then((t) => setTemplates(t))
      .catch(() => setLoadErr("Atlas-Templates konnten nicht geladen werden."));
  }, []);

  const effectiveKey = useMemo(() => {
    // Wenn Basis gewaehlt UND Key leer → uebernimm den Basis-Key.
    if (key.trim()) return key.trim();
    if (base) return base;
    return "";
  }, [key, base]);

  const keyValid = NEW_KEY_RE.test(effectiveKey);

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!keyValid) return;
    onCreate(effectiveKey);
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Neuer Entwurf"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40"
      onClick={onClose}
    >
      <form
        onSubmit={submit}
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-md rounded-lg bg-white p-5 shadow-xl"
      >
        <h2 className="text-lg font-semibold text-petrol-800">Neuer Entwurf</h2>
        <p className="mt-1 text-xs text-gray-500">
          Vergib einen kurzen Schluessel (Kleinbuchstaben, Ziffern, „-" oder „_").
          Optional kannst du ein Atlas-Template als Basis waehlen.
        </p>

        <label className="mt-4 block text-xs font-medium text-gray-700">
          Template-Key
        </label>
        <input
          type="text"
          value={key}
          onChange={(e) => setKey(e.target.value.toLowerCase())}
          placeholder="z. B. hygieneplan-eigen"
          className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-cta focus:outline-none focus:ring-1 focus:ring-cta"
          data-testid="drafts-new-key"
          autoFocus
        />
        {key && !keyValid && (
          <p className="mt-1 text-xs text-red-600">
            Nur Kleinbuchstaben, Ziffern, „-" und „_", max. 120 Zeichen.
          </p>
        )}

        <label className="mt-4 block text-xs font-medium text-gray-700">
          Basis (optional)
        </label>
        {loadErr ? (
          <p className="mt-1 text-xs text-red-600">{loadErr}</p>
        ) : templates === null ? (
          <p className="mt-1 text-xs text-gray-400">Lade Atlas-Templates …</p>
        ) : (
          <select
            value={base}
            onChange={(e) => setBase(e.target.value)}
            className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-cta focus:outline-none focus:ring-1 focus:ring-cta"
            data-testid="drafts-new-base"
          >
            <option value="">— Leerer Entwurf —</option>
            {templates.map((t) => (
              <option key={t.id} value={t.id}>
                {t.title} ({t.id})
              </option>
            ))}
          </select>
        )}

        <div className="mt-5 flex justify-end gap-2">
          <Button type="button" variant="secondary" size="sm" onClick={onClose}>
            Abbrechen
          </Button>
          <Button
            type="submit"
            size="sm"
            disabled={!keyValid}
            data-testid="drafts-new-submit"
          >
            Entwurf oeffnen
          </Button>
        </div>
      </form>
    </div>
  );
}
