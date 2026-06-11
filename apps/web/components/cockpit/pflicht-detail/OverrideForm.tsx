"use client";

/**
 * OverrideForm — sticky Drawer-Footer mit Status-Override laut Mockup.
 *
 * Layout (Petrol-Light Card):
 *   - "User-Override"-Caption + Info-Tooltip
 *   - Grid [Status-Select | Begruendungs-Textarea]
 *   - Action-Row: [Speichern primary] [Reset secondary] [Letzter-Override-Hinweis right]
 *
 * Validierung: Begruendung wird empfohlen; Submit fired auch ohne (Backend
 * akzeptiert). Reset-Button setzt Status auf "Inferenz" zurueck — d.h. wir
 * loeschen den manuellen Override durch erneuten POST mit `quelle=inferenz`
 * (Backend-Hook); UI ruft dafuer onReset() — Parent entscheidet Mapping.
 */

import { useState, type FormEvent } from "react";
import { Alert, Button, Select, Textarea } from "@/components/ui";
import {
  toOverrideStatus,
  type PflichtStatus,
  type PflichtStatusRead,
} from "@/hooks/useAtlasPflichten";
import { STATUS_OPTIONS, statusLabel } from "../StatusBadge";

interface OverrideFormProps {
  currentStatus: PflichtStatusRead | null;
  /** Email/Name des letzten Overriders — fuer den Hinweis rechts. */
  letzterOverrider?: string | null;
  letzterOverrideAm?: string | null;
  /** Speichern: setzt Status + Grund, gibt Promise zurueck. */
  onSave: (status: PflichtStatus, grund: string) => Promise<void>;
  /** Reset: optional — Parent muss Status auf Inferenz-Wert zuruecksetzen. */
  onReset?: () => Promise<void>;
}

function fmtDateShort(iso: string | null | undefined): string | null {
  if (!iso) return null;
  try {
    return new Intl.DateTimeFormat("de-DE", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export function OverrideForm({
  currentStatus,
  letzterOverrider,
  letzterOverrideAm,
  onSave,
  onReset,
}: OverrideFormProps) {
  // Dropdown kennt nur die 6 Override-Werte — gelesene Inferenz-Vorschläge
  // werden auf ihre Familie gemappt (vermutlich-erforderlich → erforderlich).
  const [status, setStatus] = useState<PflichtStatus>(
    toOverrideStatus(currentStatus),
  );
  const [grund, setGrund] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await onSave(status, grund);
      setGrund("");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Speichern fehlgeschlagen.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleReset() {
    if (!onReset) return;
    setResetting(true);
    setError(null);
    try {
      await onReset();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Reset fehlgeschlagen.");
    } finally {
      setResetting(false);
    }
  }

  const datum = fmtDateShort(letzterOverrideAm ?? null);

  return (
    <form
      onSubmit={handleSubmit}
      className="border-t border-gray-200 bg-petrol-50 px-6 py-5"
    >
      <div className="mb-1 flex items-center gap-2 text-[11px] font-bold uppercase tracking-wider text-petrol-700">
        Status anpassen
        <span
          aria-hidden
          title="Gilt nur für Ihre Einrichtung — die fachliche Empfehlung des Cockpits bleibt erhalten und kann jederzeit wiederhergestellt werden."
          className="cursor-help text-gray-400"
        >
          ⓘ
        </span>
      </div>
      <p className="mb-3 text-xs text-gray-500">
        Sie kennen Ihren Dienst am besten: Ihre Einschätzung überschreibt die
        Empfehlung des Cockpits und wird mit Begründung im Verlauf dokumentiert.
      </p>

      <div className="mb-3 grid grid-cols-1 gap-3 md:grid-cols-[200px_1fr]">
        <Select
          label="Status"
          value={status}
          required
          onChange={(e) => setStatus(e.target.value as PflichtStatus)}
        >
          {STATUS_OPTIONS.map((s) => (
            <option key={s} value={s}>
              {statusLabel(s)}
            </option>
          ))}
        </Select>
        <Textarea
          label={
            <>
              Begründung{" "}
              <span className="font-normal text-gray-400">(empfohlen)</span>
            </>
          }
          rows={2}
          maxLength={2000}
          value={grund}
          onChange={(e) => setGrund(e.target.value)}
          placeholder="z. B. '3 Brandschutzhelfer ausgebildet 09/2025, nächste Auffrischung 09/2028' …"
        />
      </div>

      {error && (
        <div className="mb-3">
          <Alert tone="error">{error}</Alert>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">
        <Button type="submit" size="md" loading={submitting} disabled={resetting}>
          Status speichern
        </Button>
        {onReset && (
          <Button
            type="button"
            variant="secondary"
            size="md"
            onClick={handleReset}
            loading={resetting}
            disabled={submitting}
          >
            Auf Empfehlung zurücksetzen
          </Button>
        )}
        {letzterOverrider && (
          <span className="ml-auto text-xs italic text-gray-600">
            Zuletzt angepasst{datum ? ` am ${datum}` : ""} von {letzterOverrider}
          </span>
        )}
      </div>
    </form>
  );
}
