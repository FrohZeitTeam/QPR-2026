"use client";

/**
 * GeneratedDocumentsPanel — bündelt die bestehende Generator-Behavior.
 *
 * Wir verschieben hier KEINE Backend-Logik und brechen keinen Test —
 * stattdessen kapseln wir die existierenden Komponenten GeneratorPanel
 * (Phase 1-4 QPR-Pfad) und die Document-Tabelle, gefiltert auf
 * is_generated === true. Die Mappen-Soll-Coverage, der Slot-Matrix-Editor
 * und der Mappen-ZIP/PDF-Download bleiben weiterhin im Eltern-Page —
 * sie sind Cross-Tab-Concerns und gehören NICHT exklusiv in diesen Panel.
 *
 * Props sind so geschnitten, dass der Parent die volle Document-Liste
 * reicht und wir clientseitig filtern. Damit bleiben alle existierenden
 * /api/documents-Calls und Tests identisch.
 */

import { useMemo } from "react";
import { DocRow } from "@/components/documents/DocRow";
import { GeneratorPanel } from "@/components/documents/GeneratorPanel";
import { Alert, EmptyState, Spinner } from "@/components/ui";
import type {
  Document,
  GeneratorTemplateVariant,
  Org,
} from "@/lib/types";

interface GeneratedDocumentsPanelProps {
  docs: Document[];
  loading: boolean;
  loadError: string | null;
  filter: string;
  org: Org | null;
  isDemo: boolean;
  openCount: number;
  variantsByTemplate: Record<string, GeneratorTemplateVariant[]>;
  onGenerated: () => void;
  onDocUpdated: (updated: Document) => void;
  onDocDeleted: (id: number) => void;
  onWorkflowChanged: () => void;
}

export function GeneratedDocumentsPanel({
  docs,
  loading,
  loadError,
  filter,
  org,
  isDemo,
  openCount,
  variantsByTemplate,
  onGenerated,
  onDocUpdated,
  onDocDeleted,
  onWorkflowChanged,
}: GeneratedDocumentsPanelProps) {
  const generated = useMemo(
    () => docs.filter((d) => d.is_generated === true),
    [docs],
  );

  const needle = filter.trim().toLowerCase();
  const visible = needle
    ? generated.filter(
        (d) =>
          d.title.toLowerCase().includes(needle) ||
          d.original_filename.toLowerCase().includes(needle) ||
          (d.qb_key ?? "").toLowerCase().includes(needle) ||
          (d.bound_template_id ?? "").toLowerCase().includes(needle),
      )
    : generated;

  return (
    <div className="space-y-6">
      {/* Generator-Panel — bestehende Behavior, unverändert. Wrapper-Div
          behält die Anker-ID für vorhandene Smooth-Scroll-Aufrufe. */}
      <div id="generator-panel">
        <GeneratorPanel
          onGenerated={onGenerated}
          isDemo={isDemo}
          org={org}
          openCount={openCount}
        />
      </div>

      {loadError ? (
        <Alert tone="error">{loadError}</Alert>
      ) : loading ? (
        <div className="flex items-center justify-center h-40 text-cta">
          <Spinner size={32} />
        </div>
      ) : generated.length === 0 ? (
        <EmptyState
          title="Noch keine generierten Dokumente"
          description="Erzeugen Sie eine Vorlage über den Generator oben — der Entwurf landet dann hier."
        />
      ) : visible.length === 0 ? (
        <EmptyState
          title="Keine generierten Dokumente passen zum Filter"
          description="Passen Sie den Filter an oder löschen Sie ihn."
        />
      ) : (
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-100 bg-gray-50">
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Dokument
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Typ
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    QB
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Status
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Gültig bis
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Hochgeladen
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Aktionen
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {visible.map((doc) => (
                  <DocRow
                    key={doc.id}
                    doc={doc}
                    org={org}
                    variantsByTemplate={variantsByTemplate}
                    onUpdated={onDocUpdated}
                    onDeleted={onDocDeleted}
                    onWorkflowChanged={onWorkflowChanged}
                  />
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
