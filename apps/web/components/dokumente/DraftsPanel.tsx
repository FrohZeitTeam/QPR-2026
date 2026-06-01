"use client";

/**
 * DraftsPanel — Liste der document_template_drafts der Org.
 *
 * Backend-Stand (aktuell): GET/PUT /api/cockpit/document-drafts/{template_key}
 * existiert pro Draft, aber NOCH KEIN Listen-Endpoint. Wir versuchen einen
 * (geplanten) GET /api/cockpit/document-drafts; wenn der Endpoint 404 wirft,
 * zeigen wir den Empty-State mit Sprint-Hinweis — kein Crash.
 *
 * Der Document-Editor selbst lebt heute nicht mehr im Frontend (#292). Der
 * "Weiterbearbeiten"-Button verlinkt auf den zukünftigen Editor-Pfad; bis
 * dahin sehen Nutzer eine Disabled-Variante mit Hinweis.
 */

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Alert, Button, Card, EmptyState, Spinner } from "@/components/ui";

interface DraftSummary {
  template_key: string;
  updated_at: string;
  updated_by: number | null;
  // Optional vom Backend — defensiv: kann fehlen.
  title?: string | null;
  preview?: string | null;
}

interface DraftsPanelProps {
  filter: string;
  onCountChange?: (count: number) => void;
}

// Wird auf true gesetzt, sobald der Document-Editor wieder lebt (Sprint Y).
const EDITOR_AVAILABLE = false;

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

export function DraftsPanel({ filter, onCountChange }: DraftsPanelProps) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [drafts, setDrafts] = useState<DraftSummary[]>([]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // Geplanter Listen-Endpoint. Wenn das Backend ihn (noch) nicht hat,
      // werten wir das als "leer" — der Drafts-Tab darf hier nicht crashen.
      const data = await apiFetch<DraftSummary[]>("/api/cockpit/document-drafts");
      setDrafts(data);
      onCountChange?.(data.length);
    } catch (err) {
      if (err instanceof ApiRequestError && (err.status === 404 || err.status === 405)) {
        // Listen-Endpoint existiert noch nicht — leerer State, kein Fehler.
        setDrafts([]);
        onCountChange?.(0);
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

  if (drafts.length === 0) {
    return (
      <EmptyState
        title="Du hast noch keinen Entwurf"
        description="Der Document-Editor kommt in einem der nächsten Sprints zurück — dann lassen sich Entwürfe direkt in Famora bearbeiten."
      />
    );
  }

  if (visible.length === 0) {
    return (
      <EmptyState
        title="Keine Drafts passen zum Filter"
        description="Passen Sie den Filter an oder löschen Sie ihn."
      />
    );
  }

  return (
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
                  Key: {d.template_key} · Zuletzt geändert {formatUpdated(d.updated_at)}
                </p>
                {d.preview && (
                  <p className="text-xs text-gray-600 mt-2 line-clamp-2">{d.preview}</p>
                )}
              </div>

              {EDITOR_AVAILABLE ? (
                <Link
                  href={`/dokumente/editor/${encodeURIComponent(d.template_key)}`}
                  className="inline-flex items-center justify-center rounded-lg bg-petrol-700 px-3 py-1.5 text-sm font-medium text-white transition-colors hover:bg-petrol-800"
                >
                  Weiterbearbeiten
                </Link>
              ) : (
                <span
                  className="inline-flex items-center justify-center rounded-lg border border-gray-200 bg-gray-50 px-3 py-1.5 text-sm font-medium text-gray-400 cursor-not-allowed"
                  title="Document-Editor kommt in einem der nächsten Sprints zurück."
                >
                  Editor folgt
                </span>
              )}
            </div>
          </Card>
        </li>
      ))}
    </ul>
  );
}
