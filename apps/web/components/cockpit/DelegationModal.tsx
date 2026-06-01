"use client";

/**
 * DelegationModal (Issue #260) — Modal zur Auswahl einer/eines MA fuer die
 * Pflicht-Delegation.
 *
 * Flow:
 *   1. Modal oeffnet sich aus dem PflichtDetail-Drawer
 *   2. Laedt /api/staff (nur aktive) parallel
 *   3. QMB waehlt einen Eintrag aus dem Dropdown
 *   4. POST /api/delegations -> upload_link wird angezeigt + copyable
 *
 * Bewusst KEIN Auto-Schliessen nach Erfolg: der QMB will den Link sehen und
 * ggf. manuell kopieren — die E-Mail ist Best-Effort (SMTP koennte nicht
 * konfiguriert sein).
 */

import { useEffect, useState } from "react";
import { Alert, Button, Select, Spinner } from "@/components/ui";
import { apiFetch, ApiRequestError } from "@/lib/api";

interface StaffMember {
  id: number;
  first_name: string;
  last_name: string;
  email: string | null;
  is_active: boolean;
}

interface DelegationCreateResponse {
  delegation_id: number;
  upload_link: string;
}

interface DelegationModalProps {
  pflichtId: string;
  pflichtTitel: string;
  onClose: () => void;
  /** Wird nach erfolgreicher Erstellung aufgerufen — z.B. um die Liste neu zu laden. */
  onCreated?: () => void;
}

export function DelegationModal({
  pflichtId,
  pflichtTitel,
  onClose,
  onCreated,
}: DelegationModalProps) {
  const [staff, setStaff] = useState<StaffMember[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [selected, setSelected] = useState<number | "">("");
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [result, setResult] = useState<DelegationCreateResponse | null>(null);
  const [copied, setCopied] = useState(false);

  // Staff laden (nur aktive)
  useEffect(() => {
    let cancelled = false;
    apiFetch<StaffMember[]>("/api/staff?active_only=true")
      .then((rows) => {
        if (!cancelled) {
          setStaff(rows);
          if (rows.length > 0) setSelected(rows[0].id);
        }
      })
      .catch((e: unknown) => {
        if (!cancelled) {
          setLoadError(
            e instanceof Error
              ? e.message
              : "Mitarbeiterliste konnte nicht geladen werden.",
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // ESC schliesst
  useEffect(() => {
    function handler(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [onClose]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (selected === "") return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      const res = await apiFetch<DelegationCreateResponse>(
        "/api/delegations",
        {
          method: "POST",
          body: JSON.stringify({
            pflicht_id: pflichtId,
            mitarbeiter_id: selected,
          }),
          headers: { "Content-Type": "application/json" },
        },
      );
      setResult(res);
      onCreated?.();
    } catch (err) {
      if (err instanceof ApiRequestError) {
        setSubmitError(err.detail);
      } else {
        setSubmitError(
          err instanceof Error
            ? err.message
            : "Delegation konnte nicht erstellt werden.",
        );
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function copyLink() {
    if (!result) return;
    try {
      await navigator.clipboard.writeText(result.upload_link);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Clipboard kann in privaten Modes/HTTP geblockt sein — kein Crash
    }
  }

  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center p-4">
      <button
        type="button"
        className="absolute inset-0 bg-black/40"
        onClick={onClose}
        aria-label="Schliessen"
      />
      <div
        className="relative z-10 w-full max-w-md rounded-lg bg-white shadow-xl"
        role="dialog"
        aria-labelledby="delegation-modal-titel"
      >
        <header className="border-b border-gray-200 px-5 py-4">
          <h2
            id="delegation-modal-titel"
            className="text-lg font-bold text-petrol-800"
          >
            Pflicht an Mitarbeiter:in delegieren
          </h2>
          <p className="mt-1 text-sm text-gray-600">{pflichtTitel}</p>
        </header>

        <div className="space-y-4 px-5 py-5">
          {loadError && <Alert tone="error">{loadError}</Alert>}
          {staff === null && !loadError && (
            <div className="flex items-center gap-2 text-sm text-gray-500">
              <Spinner size={14} /> Mitarbeiterliste wird geladen …
            </div>
          )}

          {/* Form: nur sichtbar solange noch kein Ergebnis */}
          {staff !== null && !result && (
            <form onSubmit={submit} className="space-y-4">
              {staff.length === 0 ? (
                <Alert tone="warning">
                  Keine aktiven Mitarbeitenden vorhanden. Bitte zuerst im
                  Mitarbeiterstamm anlegen.
                </Alert>
              ) : (
                <>
                  <Select
                    label="Mitarbeiter:in"
                    value={selected}
                    onChange={(e) =>
                      setSelected(
                        e.target.value === "" ? "" : Number(e.target.value),
                      )
                    }
                    required
                  >
                    {staff.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.last_name}, {s.first_name}
                        {s.email ? ` (${s.email})` : " (keine E-Mail)"}
                      </option>
                    ))}
                  </Select>
                  <p className="text-xs text-gray-600">
                    Es wird ein Self-Service-Upload-Link erstellt (gueltig
                    14 Tage). Wenn eine E-Mail-Adresse hinterlegt ist, geht
                    eine Einladungs-Mail an die MA — sonst kopieren Sie den
                    Link einfach manuell.
                  </p>
                  {submitError && <Alert tone="error">{submitError}</Alert>}
                  <div className="flex items-center justify-end gap-2">
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={onClose}
                      disabled={submitting}
                    >
                      Abbrechen
                    </Button>
                    <Button type="submit" size="sm" loading={submitting}>
                      Delegation anlegen
                    </Button>
                  </div>
                </>
              )}
            </form>
          )}

          {/* Erfolgs-Anzeige mit kopierbarem Link */}
          {result && (
            <div className="space-y-3">
              <Alert tone="success">
                Delegation #{result.delegation_id} angelegt — der Link ist
                14 Tage gueltig.
              </Alert>
              <div>
                <label className="mb-1 block text-xs font-semibold text-gray-700">
                  Self-Service-Upload-Link
                </label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    readOnly
                    value={result.upload_link}
                    onClick={(e) => e.currentTarget.select()}
                    className="flex-1 truncate rounded-md border border-gray-300 bg-gray-50 px-3 py-2 text-xs"
                  />
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    onClick={copyLink}
                  >
                    {copied ? "Kopiert" : "Kopieren"}
                  </Button>
                </div>
              </div>
              <div className="flex items-center justify-end pt-2">
                <Button
                  type="button"
                  size="sm"
                  onClick={onClose}
                >
                  Schliessen
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
