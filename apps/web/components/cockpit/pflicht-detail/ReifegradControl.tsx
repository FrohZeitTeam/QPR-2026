"use client";

/**
 * ReifegradControl — Admin-only Inline-Workflow im PflichtDetail-Drawer.
 *
 * Erlaubt einem R&D-Admin den Wechsel des Reifegrads einer Pflicht
 * (entwurf → review → freigegeben oder zurueck). Begruendung ist
 * verpflichtend (Backend erzwingt min_length=3), das UI haerter:
 * Speichern-Button erst aktiv, wenn Begruendung >=3 Zeichen.
 *
 * Backend-Endpoints:
 *   PUT    /api/admin/atlas/reife/{pflicht_id}            — Reife setzen
 *   DELETE /api/admin/atlas/reife/{pflicht_id}/override   — Override loeschen
 *
 * Bestaetigungs-Modal:
 *   - Wechsel "Setzen": Modal zeigt alt → neu + Begruendung, Confirm-Button
 *   - "Override entfernen": Modal warnt, dass Pflicht auf YAML-Wert zurueckfaellt
 *
 * Nach Erfolg wird onReifegradChanged() gefeuert — der Parent laedt das
 * Detail neu, damit Header-Badge + Audit-History aktuell sind.
 */

import { useState } from "react";
import { Alert, Button, Select, Textarea } from "@/components/ui";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { Reifegrad } from "./DetailHeader";

interface ReifegradControlProps {
  pflichtId: string;
  /** Aktuell effektiver Reifegrad (Override IF EXISTS ELSE YAML). */
  current: Reifegrad;
  /** True wenn ein Override-Eintrag aktiv ist — schaltet "Override entfernen". */
  overrideAktiv: boolean;
  /** Callback nach erfolgreicher Aenderung — Parent laedt Detail neu. */
  onReifegradChanged: () => void;
}

const REIFE_VALUES: Reifegrad[] = ["entwurf", "in-review", "freigegeben"];

const REIFE_LABEL: Record<Reifegrad, string> = {
  entwurf: "Entwurf",
  "in-review": "Review",
  freigegeben: "Freigegeben",
};

/** Mapping zwischen UI- und Backend-Reife-Werten (Backend kennt "review"). */
function toBackend(grad: Reifegrad): string {
  return grad === "in-review" ? "review" : grad;
}

interface ReifeOverrideResponse {
  pflicht_id: string;
  effektive_reife: string;
  override_aktiv: boolean;
  yaml_reife: string;
}

export function ReifegradControl({
  pflichtId,
  current,
  overrideAktiv,
  onReifegradChanged,
}: ReifegradControlProps) {
  const [targetGrad, setTargetGrad] = useState<Reifegrad>(current);
  const [grund, setGrund] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [removing, setRemoving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [confirmSetOpen, setConfirmSetOpen] = useState(false);
  const [confirmRemoveOpen, setConfirmRemoveOpen] = useState(false);

  const grundOk = grund.trim().length >= 3;
  const isUnchanged = targetGrad === current;

  async function performSetReife() {
    setSubmitting(true);
    setError(null);
    try {
      await apiFetch<ReifeOverrideResponse>(
        `/api/admin/atlas/reife/${encodeURIComponent(pflichtId)}`,
        {
          method: "PUT",
          body: JSON.stringify({
            neue_reife: toBackend(targetGrad),
            grund: grund.trim(),
          }),
        },
      );
      setGrund("");
      setConfirmSetOpen(false);
      onReifegradChanged();
    } catch (e: unknown) {
      const msg =
        e instanceof ApiRequestError
          ? `Reifegrad konnte nicht gesetzt werden (${e.status}): ${e.detail}`
          : e instanceof Error
            ? e.message
            : "Reifegrad konnte nicht gesetzt werden.";
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  async function performRemoveOverride() {
    setRemoving(true);
    setError(null);
    try {
      await apiFetch<ReifeOverrideResponse>(
        `/api/admin/atlas/reife/${encodeURIComponent(pflichtId)}/override`,
        { method: "DELETE" },
      );
      setConfirmRemoveOpen(false);
      onReifegradChanged();
    } catch (e: unknown) {
      const msg =
        e instanceof ApiRequestError
          ? `Override konnte nicht entfernt werden (${e.status}): ${e.detail}`
          : e instanceof Error
            ? e.message
            : "Override konnte nicht entfernt werden.";
      setError(msg);
    } finally {
      setRemoving(false);
    }
  }

  return (
    <section
      data-testid="reifegrad-control"
      className="rounded-lg border-2 border-petrol-200 bg-petrol-50 p-5"
    >
      <div className="mb-3 flex items-center gap-2 text-[11px] font-bold uppercase tracking-wider text-petrol-700">
        Reifegrad-Workflow
        <span className="rounded-full bg-petrol-700 px-2 py-0.5 text-[9px] font-bold uppercase text-white">
          Admin
        </span>
      </div>

      <p className="mb-3 text-xs text-gray-600">
        Setzt den Atlas-Reifegrad fuer diese Pflicht. Eine{" "}
        <strong>Begruendung</strong> ist verpflichtend — sie landet im
        Audit-Trail und ist fuer das R&amp;D-Team einsehbar.
      </p>

      <div className="mb-3 grid grid-cols-1 gap-3 md:grid-cols-[200px_1fr]">
        <Select
          label="Neuer Reifegrad"
          value={targetGrad}
          onChange={(e) => setTargetGrad(e.target.value as Reifegrad)}
        >
          {REIFE_VALUES.map((g) => (
            <option key={g} value={g}>
              {REIFE_LABEL[g]}
              {g === current ? " (aktuell)" : ""}
            </option>
          ))}
        </Select>
        <Textarea
          label={
            <>
              Begruendung{" "}
              <span className="font-normal text-red-600">
                (verpflichtend, min. 3 Zeichen)
              </span>
            </>
          }
          rows={2}
          maxLength={2000}
          value={grund}
          onChange={(e) => setGrund(e.target.value)}
          placeholder="z. B. 'Juristisches Review abgeschlossen, Quelle gegen-gecheckt 05/2026.'"
        />
      </div>

      {error && (
        <div className="mb-3">
          <Alert tone="error">{error}</Alert>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">
        <Button
          type="button"
          size="md"
          loading={submitting}
          disabled={isUnchanged || !grundOk || removing}
          onClick={() => setConfirmSetOpen(true)}
        >
          Reifegrad setzen
        </Button>
        {overrideAktiv && (
          <Button
            type="button"
            variant="secondary"
            size="md"
            loading={removing}
            disabled={submitting}
            onClick={() => setConfirmRemoveOpen(true)}
          >
            Override entfernen
          </Button>
        )}
        {isUnchanged && (
          <span className="text-xs italic text-gray-500">
            Kein Wechsel — waehle einen anderen Reifegrad.
          </span>
        )}
      </div>

      {confirmSetOpen && (
        <ConfirmModal
          title="Reifegrad wirklich setzen?"
          body={
            <>
              <p className="mb-2 text-sm">
                Pflicht <code className="rounded bg-gray-100 px-1">{pflichtId}</code>{" "}
                wird von <strong>{REIFE_LABEL[current]}</strong> auf{" "}
                <strong>{REIFE_LABEL[targetGrad]}</strong> gesetzt.
              </p>
              <p className="mb-1 text-xs font-semibold uppercase tracking-wider text-gray-500">
                Begruendung
              </p>
              <p className="rounded border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-700">
                {grund.trim()}
              </p>
            </>
          }
          confirmLabel="Ja, setzen"
          confirmTone="primary"
          submitting={submitting}
          onConfirm={performSetReife}
          onCancel={() => setConfirmSetOpen(false)}
        />
      )}

      {confirmRemoveOpen && (
        <ConfirmModal
          title="Override wirklich entfernen?"
          body={
            <p className="text-sm">
              Der Override-Eintrag fuer{" "}
              <code className="rounded bg-gray-100 px-1">{pflichtId}</code> wird
              geloescht. Die Pflicht faellt auf den im Atlas-YAML hinterlegten
              Reifegrad zurueck. Diese Aktion wird im Audit-Trail vermerkt.
            </p>
          }
          confirmLabel="Override entfernen"
          confirmTone="danger"
          submitting={removing}
          onConfirm={performRemoveOverride}
          onCancel={() => setConfirmRemoveOpen(false)}
        />
      )}
    </section>
  );
}

interface ConfirmModalProps {
  title: string;
  body: React.ReactNode;
  confirmLabel: string;
  confirmTone: "primary" | "danger";
  submitting: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

function ConfirmModal({
  title,
  body,
  confirmLabel,
  confirmTone,
  submitting,
  onConfirm,
  onCancel,
}: ConfirmModalProps) {
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="reifegrad-confirm-title"
      className="fixed inset-0 z-[60] flex items-center justify-center bg-petrol-900/40 p-4"
    >
      <div className="w-full max-w-md rounded-xl bg-white p-6 shadow-2xl">
        <h3
          id="reifegrad-confirm-title"
          className="mb-3 text-lg font-bold text-petrol-800"
        >
          {title}
        </h3>
        <div className="mb-5 text-gray-700">{body}</div>
        <div className="flex justify-end gap-2">
          <Button
            type="button"
            variant="secondary"
            size="md"
            onClick={onCancel}
            disabled={submitting}
          >
            Abbrechen
          </Button>
          <Button
            type="button"
            size="md"
            loading={submitting}
            onClick={onConfirm}
            className={
              confirmTone === "danger"
                ? "!bg-red-600 hover:!bg-red-700 focus-visible:!ring-red-500"
                : undefined
            }
          >
            {confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}
