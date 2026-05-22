"use client";

import { useState } from "react";
import { apiFetch } from "@/lib/api";
import type { Document, MappeSlot } from "@/lib/types";
import { slotStatusConfig, slotKindLabel } from "@/lib/slot-labels";
import { friendlyGeneratorError } from "@/lib/generator-labels";
import { UploadForm } from "./UploadForm";
import { DocStatusBadge } from "./DocStatusBadge";
import { WorkflowActions } from "./WorkflowActions";
import { RequirementsChecklist } from "./RequirementsChecklist";

interface SlotCardProps {
  slot: MappeSlot;
  /** Nach Upload/Generierung: Coverage + Slots neu laden. */
  onChanged: () => void;
}

export function SlotCard({ slot, onChanged }: SlotCardProps) {
  const [showUpload, setShowUpload] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [genError, setGenError] = useState<string | null>(null);
  const [genSuccess, setGenSuccess] = useState(false);
  const [showReqs, setShowReqs] = useState(false);
  const reqs = slot.requirements ?? [];

  const cfg = slotStatusConfig(slot.status);
  const isRequired = slot.required;
  const prefillDocType = slot.accepts_doc_types[0];

  async function handleGenerate() {
    if (!slot.generator_template_id) return;
    setGenerating(true);
    setGenError(null);
    setGenSuccess(false);
    try {
      await apiFetch("/api/generator/generate", {
        method: "POST",
        body: JSON.stringify({ template_id: slot.generator_template_id }),
      });
      setGenSuccess(true);
      onChanged();
    } catch (err) {
      setGenError(friendlyGeneratorError(err));
    } finally {
      setGenerating(false);
    }
  }

  function handleUploaded(_doc: Document) {
    setShowUpload(false);
    onChanged();
  }

  return (
    <div id={`slot-${slot.slot_key}`} className="bg-white rounded-lg border border-gray-200 p-4 scroll-mt-24">
      <div className="flex items-start gap-3">
        {/* Status-Ampel */}
        <span
          className={`mt-1 w-3 h-3 rounded-full flex-shrink-0 ${cfg.dotClass}`}
          title={cfg.label}
          aria-label={`Status: ${cfg.label}`}
        />

        <div className="flex-1 min-w-0">
          {/* Titel + Badges */}
          <div className="flex flex-wrap items-center gap-2">
            <h4 className="text-sm font-semibold text-gray-900">{slot.title}</h4>
            <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-gray-100 text-gray-600">
              {slotKindLabel(slot.kind)}
            </span>
            <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium ${cfg.badgeClass}`}>
              {cfg.label}
            </span>
            {!isRequired && (
              <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-gray-50 text-gray-400 border border-gray-200">
                optional
              </span>
            )}
          </div>

          {/* Itembezug */}
          {slot.item_codes.length > 0 && (
            <p className="text-[11px] text-gray-400 mt-1">
              Bezug: {slot.item_codes.join(", ")}
            </p>
          )}

          {/* Anforderungs-Checkliste (Self-Check) */}
          {reqs.length > 0 && (
            <div className="mt-1">
              <button
                type="button"
                onClick={() => setShowReqs((v) => !v)}
                className="text-[11px] font-medium text-[#2E86C1] hover:underline"
                aria-expanded={showReqs}
              >
                {showReqs ? "Anforderungen ausblenden" : `Anforderungen prüfen (${reqs.length})`}
              </button>
              {showReqs && (
                <RequirementsChecklist requirements={reqs} storageKey={slot.slot_key} />
              )}
            </div>
          )}

          {/* Zugeordnete Dokumente */}
          {slot.documents.length > 0 && (
            <ul className="mt-2 space-y-2">
              {slot.documents.map((d) => (
                <li
                  key={d.id}
                  className="text-xs text-gray-600 bg-gray-50 rounded px-2 py-2"
                >
                  <div className="flex items-center gap-2">
                    <svg className="w-3.5 h-3.5 text-gray-400 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                    <span className="truncate flex-1">{d.title}</span>
                    {d.is_generated && (
                      <span className="text-[10px] text-gray-400 flex-shrink-0">Entwurf-Vorlage</span>
                    )}
                    <DocStatusBadge status={d.doc_status} />
                    {d.valid_until && (
                      <span className="text-[10px] text-gray-400 flex-shrink-0 tabular-nums">
                        bis {new Date(d.valid_until).toLocaleDateString("de-DE")}
                      </span>
                    )}
                  </div>
                  {/* Workflow-Aktionen je Slot-Dokument */}
                  <div className="mt-1.5">
                    <WorkflowActions
                      docId={d.id}
                      status={d.doc_status}
                      title={d.title}
                      onChanged={onChanged}
                      compact
                    />
                  </div>
                </li>
              ))}
            </ul>
          )}

          {/* Aktionen: Lücke schließen */}
          <div className="flex flex-wrap items-center gap-2 mt-3">
            <button
              type="button"
              onClick={() => setShowUpload((v) => !v)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-[#1A5276] border border-[#1A5276] rounded-lg hover:bg-[#eaf0f6] transition-colors"
              aria-expanded={showUpload}
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
              </svg>
              {showUpload ? "Schließen" : "Hochladen"}
            </button>

            {slot.can_generate && slot.generator_template_id && (
              <button
                type="button"
                onClick={handleGenerate}
                disabled={generating}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-white bg-[#2E86C1] rounded-lg hover:bg-[#1A5276] disabled:opacity-60 transition-colors"
              >
                {generating ? (
                  <span className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                ) : (
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                )}
                {generating ? "Wird erzeugt …" : "Entwurf erzeugen"}
              </button>
            )}
          </div>

          {genError && (
            <p className="mt-2 text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
              {genError}
            </p>
          )}
          {genSuccess && (
            <p className="mt-2 text-xs text-green-700 bg-green-50 border border-green-200 rounded-lg px-3 py-2">
              Entwurf erzeugt und dem Slot zugeordnet.
            </p>
          )}

          {/* Inline-Upload an diesen Slot gebunden */}
          {showUpload && (
            <div className="mt-3">
              <UploadForm
                compact
                slotKey={slot.slot_key}
                prefill={{
                  title: slot.title,
                  docType: prefillDocType,
                  qbKey: slot.qb_key,
                }}
                onUploaded={handleUploaded}
                onCancel={() => setShowUpload(false)}
              />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
