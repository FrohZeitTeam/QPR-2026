"use client";

import { useState } from "react";
import { apiFetch, apiUrl } from "@/lib/api";
import type { Document, MappeSlot } from "@/lib/types";
import { slotStatusConfig, slotKindLabel } from "@/lib/slot-labels";
import { friendlyGeneratorError } from "@/lib/generator-labels";
import { UploadForm } from "./UploadForm";
import { DocStatusBadge } from "./DocStatusBadge";
import { WorkflowActions } from "./WorkflowActions";
import { RequirementsChecklist } from "./RequirementsChecklist";
import { Button, Alert } from "@/components/ui";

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
                className="text-[11px] font-medium text-cta hover:underline"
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
                  {/* Ansehen (PDF) — Entwurf vor Freigabe prüfen */}
                  <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1.5">
                    <button
                      type="button"
                      onClick={() =>
                        window.open(
                          apiUrl(
                            d.is_generated
                              ? `/api/documents/${d.id}/render`
                              : `/api/documents/${d.id}/download`
                          ),
                          "_blank",
                          "noopener,noreferrer"
                        )
                      }
                      className="inline-flex items-center gap-1 text-xs font-medium text-petrol-700 hover:text-petrol-800 hover:underline"
                      title="Dokument als PDF ansehen"
                    >
                      <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                        <path strokeLinecap="round" strokeLinejoin="round" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                      </svg>
                      Ansehen
                    </button>
                    {/* Workflow-Aktionen je Slot-Dokument */}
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
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={() => setShowUpload((v) => !v)}
              aria-expanded={showUpload}
              leftIcon={
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                </svg>
              }
            >
              {showUpload ? "Schließen" : "Hochladen"}
            </Button>

            {slot.can_generate && slot.generator_template_id && (
              <Button
                type="button"
                size="sm"
                className="bg-cta hover:bg-cta-hover"
                onClick={handleGenerate}
                loading={generating}
                leftIcon={
                  !generating ? (
                    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                  ) : undefined
                }
              >
                {generating ? "Wird erzeugt …" : "Entwurf erzeugen"}
              </Button>
            )}
          </div>

          {!slot.can_generate && slot.upload_hint && (
            <p className="mt-2 text-xs text-gray-500">
              <span className="font-medium text-gray-600">Hinweis:</span> {slot.upload_hint}
            </p>
          )}

          {genError && (
            <div className="mt-2"><Alert tone="error">{genError}</Alert></div>
          )}
          {genSuccess && (
            <div className="mt-2"><Alert tone="success">Entwurf erzeugt und dem Slot zugeordnet. Vorstrukturiertes Gerüst — bitte mit Ihren konkreten Angaben befüllen, fachlich prüfen und freigeben.</Alert></div>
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
