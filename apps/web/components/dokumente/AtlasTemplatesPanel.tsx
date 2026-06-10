"use client";

/**
 * AtlasTemplatesPanel — Karten-Grid mit Atlas-Vorlagen pro Pflicht.
 *
 * Heute liefert apps/backend/atlas/templates/ nur ein paar Beispiele (3/221).
 * Wir holen die für die Org relevanten Pflichten via /api/cockpit/atlas/relevante-pflichten
 * und laden für jede Pflicht den Detail-Endpoint /api/cockpit/atlas/pflicht/{id},
 * der `templates: TemplateRead[]` enthält. Pflichten ohne Templates werden
 * gefiltert; das Empty-State wird gezeigt, wenn KEINE Pflicht Templates hat.
 *
 * Wichtig:
 *   - Read-only — kein Upload/Editing.
 *   - Download-Button öffnet den vom Backend gelieferten download_url
 *     (relative URL, geht via apiBlob mit Cookie-Session-Auth).
 *   - Bricht NICHT die existierende Generator-Page-Logik — wir lesen nur
 *     bestehende Atlas-Endpoints, die das Cockpit ohnehin nutzt.
 */

import { useCallback, useEffect, useState } from "react";
import { apiFetch, apiBlob, ApiRequestError } from "@/lib/api";
import { Alert, Button, Card, EmptyState, Spinner } from "@/components/ui";
import { InfoTooltip } from "@/components/ui/InfoTooltip";
import { detectFachbegriffe } from "@/lib/glossary";

interface PflichtListItem {
  id: string;
  titel: string;
  kategorie?: string | null;
}

interface AtlasTemplate {
  kind: string;
  format: string;
  titel: string;
  download_url: string;
  last_review: string | null;
}

interface PflichtWithTemplates {
  id: string;
  titel: string;
  kategorie: string | null;
  templates: AtlasTemplate[];
}

interface AtlasTemplatesPanelProps {
  filter: string;
  onCountChange?: (count: number) => void;
}

const FORMAT_LABEL: Record<string, string> = {
  html: "HTML",
  pdf: "PDF",
  docx: "Word",
};

export function AtlasTemplatesPanel({ filter, onCountChange }: AtlasTemplatesPanelProps) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [pflichten, setPflichten] = useState<PflichtWithTemplates[]>([]);
  const [downloadingKey, setDownloadingKey] = useState<string | null>(null);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // 1) Relevante Pflichten für diese Org laden (org-scoped via Session).
      const relevante = await apiFetch<PflichtListItem[]>(
        "/api/cockpit/atlas/relevante-pflichten",
      );

      // 2) Für jede Pflicht das Detail holen, um Templates zu erhalten.
      //    Wir limitieren auf max 50 parallel; bei größeren Atlanten könnte
      //    das Backend einen Listen-Endpoint anbieten — heute reicht das,
      //    weil nur 3/221 Pflichten überhaupt Templates haben.
      const details = await Promise.all(
        relevante.slice(0, 100).map(async (p) => {
          try {
            const detail = await apiFetch<{
              id: string;
              titel: string;
              kategorie?: string | null;
              templates?: AtlasTemplate[];
            }>(`/api/cockpit/atlas/pflicht/${encodeURIComponent(p.id)}`);
            return {
              id: detail.id,
              titel: detail.titel,
              kategorie: detail.kategorie ?? null,
              templates: detail.templates ?? [],
            } as PflichtWithTemplates;
          } catch {
            return null;
          }
        }),
      );

      const withTemplates = details
        .filter((d): d is PflichtWithTemplates => d !== null && d.templates.length > 0);
      setPflichten(withTemplates);
      onCountChange?.(withTemplates.length);
    } catch (err) {
      setError(
        err instanceof ApiRequestError
          ? err.detail
          : "Atlas-Vorlagen konnten nicht geladen werden.",
      );
      onCountChange?.(0);
    } finally {
      setLoading(false);
    }
  }, [onCountChange]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleDownload(tpl: AtlasTemplate, pflichtId: string) {
    const key = `${pflichtId}:${tpl.kind}`;
    setDownloadingKey(key);
    setDownloadError(null);
    try {
      const { blob, filename } = await apiBlob(tpl.download_url);
      const url = URL.createObjectURL(blob);
      const a = window.document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setDownloadError(
        err instanceof ApiRequestError
          ? err.detail
          : "Vorlage konnte nicht heruntergeladen werden.",
      );
    } finally {
      setDownloadingKey(null);
    }
  }

  const needle = filter.trim().toLowerCase();
  const visible = needle
    ? pflichten.filter(
        (p) =>
          p.id.toLowerCase().includes(needle) ||
          p.titel.toLowerCase().includes(needle) ||
          p.templates.some((t) => t.titel.toLowerCase().includes(needle)),
      )
    : pflichten;

  if (loading) {
    return (
      <div className="flex items-center justify-center h-40 text-cta">
        <Spinner size={32} />
      </div>
    );
  }

  if (error) {
    return (
      <Alert tone="error">
        <div className="flex flex-wrap items-center gap-3">
          <span className="flex-1">{error}</span>
          <Button variant="secondary" size="sm" onClick={load}>
            Erneut versuchen
          </Button>
        </div>
      </Alert>
    );
  }

  if (pflichten.length === 0) {
    return (
      <EmptyState
        title="Noch keine Atlas-Vorlagen verfügbar"
        description="Atlas-Vorlagen werden laufend ergänzt — Pflichten ohne eigene Vorlage bieten den Generator oder einen Upload an."
      />
    );
  }

  if (visible.length === 0) {
    return (
      <EmptyState
        title="Keine Atlas-Vorlagen passen zum Filter"
        description="Passen Sie den Filter an oder löschen Sie ihn."
      />
    );
  }

  return (
    <div className="space-y-4">
      {downloadError && <Alert tone="error">{downloadError}</Alert>}

      <div className="grid gap-4 md:grid-cols-2">
        {visible.map((p) => (
          <Card key={p.id} className="p-5">
            <div className="flex items-start justify-between gap-3 mb-3">
              <div className="min-w-0">
                <h3 className="text-sm font-semibold text-petrol-800 truncate" title={p.titel}>
                  {p.titel}
                </h3>
                <p className="text-xs text-gray-500 mt-0.5 truncate">
                  {p.id}
                  {p.kategorie ? ` · ${p.kategorie}` : ""}
                </p>
              </div>
              <span className="text-xs font-medium text-petrol-700 bg-petrol-700/10 rounded-full px-2 py-0.5 flex-shrink-0">
                {p.templates.length} Vorlage{p.templates.length !== 1 ? "n" : ""}
              </span>
            </div>

            {(() => {
              const terms = detectFachbegriffe(p.titel, ...p.templates.map((t) => t.titel));
              if (terms.length === 0) return null;
              return (
                <div className="mb-3 flex flex-wrap items-center gap-1.5">
                  {terms.map((t) => (
                    <span
                      key={t.label}
                      className="inline-flex items-center gap-0.5 rounded bg-gray-100 px-1.5 py-0.5 text-[11px] text-gray-600"
                    >
                      {t.label}
                      <InfoTooltip text={t.text} />
                    </span>
                  ))}
                </div>
              );
            })()}

            <ul className="space-y-2">
              {p.templates.map((t) => {
                const downKey = `${p.id}:${t.kind}`;
                const isDownloading = downloadingKey === downKey;
                return (
                  <li
                    key={t.kind}
                    className="flex items-center justify-between gap-3 rounded-lg border border-gray-200 px-3 py-2"
                  >
                    <div className="min-w-0">
                      <p className="text-sm text-gray-800 truncate" title={t.titel}>
                        {t.titel}
                      </p>
                      <p className="text-xs text-gray-500 mt-0.5">
                        {FORMAT_LABEL[t.format] ?? t.format.toUpperCase()}
                        {t.last_review ? ` · Stand ${t.last_review}` : ""}
                      </p>
                    </div>
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => handleDownload(t, p.id)}
                      loading={isDownloading}
                      disabled={isDownloading}
                    >
                      {isDownloading ? "Lädt …" : "Download"}
                    </Button>
                  </li>
                );
              })}
            </ul>
          </Card>
        ))}
      </div>
    </div>
  );
}
