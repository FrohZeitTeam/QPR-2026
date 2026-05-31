"use client";

/**
 * PflichtDetail (Issue #259) — Drawer mit allen Details + Override-Form + History.
 *
 * Pragmatisch als rechtsseitiger Side-Drawer umgesetzt (statt Modal):
 *   - Less context-switch — die Liste bleibt im Hintergrund sichtbar.
 *   - Override-Workflow + Historie nebeneinander.
 *
 * History wird LAZY beim Öffnen geladen — keine N×History-Requests beim Listing.
 */

import { useEffect, useState } from "react";
import { Alert, Badge, Button, Select, Spinner, Textarea } from "@/components/ui";
import type {
  PflichtMitStatus,
  PflichtStatus,
  StatusHistoryEntry,
} from "@/hooks/useAtlasPflichten";
import { StatusBadge, STATUS_OPTIONS, statusLabel } from "./StatusBadge";
import { TierBadge } from "./TierBadge";

interface PflichtDetailProps {
  pflicht: PflichtMitStatus;
  onClose: () => void;
  onOverride: (
    pflicht_id: string,
    status: PflichtStatus,
    grund: string,
  ) => Promise<void>;
  loadHistory: (pflicht_id: string) => Promise<StatusHistoryEntry[]>;
}

function fmtDateTime(iso: string): string {
  try {
    return new Intl.DateTimeFormat("de-DE", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export function PflichtDetail({
  pflicht,
  onClose,
  onOverride,
  loadHistory,
}: PflichtDetailProps) {
  const [overrideStatus, setOverrideStatus] = useState<PflichtStatus>(
    pflicht.status ?? "erforderlich",
  );
  const [overrideGrund, setOverrideGrund] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [showOverrideForm, setShowOverrideForm] = useState(false);

  const [history, setHistory] = useState<StatusHistoryEntry[] | null>(null);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState<string | null>(null);

  // History laden, sobald die Pflicht-ID wechselt.
  useEffect(() => {
    let cancelled = false;
    setHistoryLoading(true);
    setHistoryError(null);
    setHistory(null);
    loadHistory(pflicht.id)
      .then((h) => {
        if (!cancelled) setHistory(h);
      })
      .catch((e: unknown) => {
        if (!cancelled) {
          setHistoryError(
            e instanceof Error ? e.message : "History konnte nicht geladen werden.",
          );
        }
      })
      .finally(() => {
        if (!cancelled) setHistoryLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [pflicht.id, loadHistory]);

  // ESC schließt Drawer
  useEffect(() => {
    function handler(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [onClose]);

  async function submitOverride(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setSubmitError(null);
    try {
      await onOverride(pflicht.id, overrideStatus, overrideGrund);
      setShowOverrideForm(false);
      setOverrideGrund("");
      // History nach erfolgreichem Override neu laden
      const fresh = await loadHistory(pflicht.id);
      setHistory(fresh);
    } catch (e: unknown) {
      setSubmitError(
        e instanceof Error ? e.message : "Override fehlgeschlagen.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex">
      {/* Backdrop */}
      <button
        type="button"
        className="flex-1 bg-black/40"
        onClick={onClose}
        aria-label="Schließen"
      />
      {/* Drawer */}
      <aside
        className="w-full max-w-xl overflow-y-auto bg-white shadow-xl"
        role="dialog"
        aria-labelledby="pflicht-detail-titel"
      >
        <header className="sticky top-0 z-10 flex items-start justify-between gap-3 border-b border-gray-200 bg-white px-5 py-4">
          <div className="min-w-0">
            <div className="mb-1.5 flex flex-wrap items-center gap-1.5">
              <TierBadge tier={pflicht.tier} />
              <Badge tone="gray">{pflicht.kategorie}</Badge>
              <StatusBadge status={pflicht.status} />
            </div>
            <h2
              id="pflicht-detail-titel"
              className="text-lg font-bold text-petrol-800"
            >
              {pflicht.titel}
            </h2>
            <p className="mt-0.5 font-mono text-[10px] text-gray-400">
              {pflicht.id}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="grid h-9 w-9 place-items-center rounded-md border border-gray-200 text-gray-500 hover:bg-gray-50"
            aria-label="Schließen"
          >
            <svg
              aria-hidden
              className="h-4 w-4"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={2}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </header>

        <div className="space-y-5 px-5 py-5">
          {/* Inferenz-Status-Sektion */}
          <section className="rounded-lg border border-gray-200 bg-gray-50/60 p-4">
            <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-500">
              Aktueller Status
            </p>
            <div className="mb-2 flex flex-wrap items-center gap-2">
              <StatusBadge status={pflicht.status} />
              <span className="text-xs text-gray-500">
                Quelle:{" "}
                {pflicht.status_quelle === "inferenz"
                  ? "automatisch (Inferenz-Engine)"
                  : pflicht.status_quelle === "manuell"
                    ? "manuell überschrieben"
                    : (pflicht.status_quelle ?? "—")}
              </span>
            </div>
            {pflicht.inferenz_begruendung && (
              <p className="mt-2 rounded border border-petrol-200 bg-white px-3 py-2 text-xs text-gray-700">
                <strong className="text-petrol-700">Begründung:</strong>{" "}
                {pflicht.inferenz_begruendung}
              </p>
            )}
            {pflicht.profil_unvollstaendig && (
              <p className="mt-2 rounded border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
                Für eine genauere Bewertung fehlt eine Profilangabe. Bitte im
                Profil ergänzen.
              </p>
            )}

            {!showOverrideForm && (
              <Button
                type="button"
                variant="secondary"
                size="sm"
                className="mt-3"
                onClick={() => setShowOverrideForm(true)}
              >
                Status überschreiben
              </Button>
            )}

            {showOverrideForm && (
              <form
                onSubmit={submitOverride}
                className="mt-3 space-y-3 rounded border border-petrol-200 bg-white p-3"
              >
                <Select
                  label="Neuer Status"
                  value={overrideStatus}
                  required
                  onChange={(e) =>
                    setOverrideStatus(e.target.value as PflichtStatus)
                  }
                >
                  {STATUS_OPTIONS.map((s) => (
                    <option key={s} value={s}>
                      {statusLabel(s)}
                    </option>
                  ))}
                </Select>
                <Textarea
                  label="Begründung (empfohlen)"
                  hint="Wird im Audit-Trail mitgeloggt — hilft später bei MD-Prüfungen und Übergaben."
                  value={overrideGrund}
                  onChange={(e) => setOverrideGrund(e.target.value)}
                  rows={3}
                  maxLength={2000}
                  placeholder="z.B. Nachweis liegt vor (Doku-Ordner Hygieneplan 2026)"
                />
                {submitError && <Alert tone="error">{submitError}</Alert>}
                <div className="flex items-center justify-end gap-2">
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => setShowOverrideForm(false)}
                    disabled={submitting}
                  >
                    Abbrechen
                  </Button>
                  <Button type="submit" size="sm" loading={submitting}>
                    Status setzen
                  </Button>
                </div>
              </form>
            )}
          </section>

          {/* History */}
          <section>
            <h3 className="mb-2 text-sm font-semibold text-petrol-800">
              Änderungshistorie
            </h3>
            {historyLoading && (
              <div className="flex items-center gap-2 text-sm text-gray-500">
                <Spinner size={14} /> wird geladen …
              </div>
            )}
            {historyError && <Alert tone="error">{historyError}</Alert>}
            {!historyLoading && history !== null && history.length === 0 && (
              <p className="text-xs text-gray-500">
                Noch keine Änderungen erfasst.
              </p>
            )}
            {!historyLoading && history && history.length > 0 && (
              <ol className="space-y-2">
                {history.map((h) => (
                  <li
                    key={h.id}
                    className="rounded-md border border-gray-200 bg-white px-3 py-2 text-xs"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-[10px] text-gray-400">
                        {fmtDateTime(h.geaendert_am)}
                      </span>
                      <span className="text-gray-700">
                        {h.alt_status ? `${h.alt_status} →` : "neu →"}{" "}
                        <strong className="text-petrol-700">
                          {h.neu_status}
                        </strong>
                      </span>
                      <Badge tone="gray">{h.neu_status_quelle}</Badge>
                    </div>
                    <p className="mt-1 text-gray-600">
                      <span className="text-gray-400">durch </span>
                      {h.geaendert_durch ?? "—"}
                      {h.grund ? <span className="text-gray-400"> · </span> : null}
                      {h.grund}
                    </p>
                  </li>
                ))}
              </ol>
            )}
          </section>
        </div>
      </aside>
    </div>
  );
}
