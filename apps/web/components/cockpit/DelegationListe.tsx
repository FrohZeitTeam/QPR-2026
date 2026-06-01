"use client";

/**
 * DelegationListe (Issue #260) — Cockpit-Liste aller Pflicht-Delegationen.
 *
 * Zeigt offene/hochgeladene/bestaetigte Delegationen mit Status-Filter.
 * Hochgeladene Delegationen koennen direkt aus der Liste bestaetigt werden
 * (PUT /api/delegations/{id}/bestaetigen) — der QMB sieht damit auf einen
 * Blick, was zur Freigabe ansteht.
 */

import { useCallback, useEffect, useState } from "react";
import { Alert, Badge, Button, Select, Spinner } from "@/components/ui";
import { apiFetch, ApiRequestError } from "@/lib/api";

type DelegationStatus = "offen" | "hochgeladen" | "bestaetigt";

interface Delegation {
  id: number;
  pflicht_id: string;
  mitarbeiter_id: number;
  mitarbeiter_name: string;
  status: DelegationStatus;
  erstellt_am: string;
  hochgeladen_am: string | null;
  bestaetigt_am: string | null;
  dokument_id: number | null;
}

function statusTone(s: DelegationStatus): "gray" | "yellow" | "green" {
  if (s === "bestaetigt") return "green";
  if (s === "hochgeladen") return "yellow";
  return "gray";
}

function fmtDateTime(iso: string | null): string {
  if (!iso) return "—";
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

export function DelegationListe() {
  const [filter, setFilter] = useState<DelegationStatus | "alle">("alle");
  const [rows, setRows] = useState<Delegation[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [opMsg, setOpMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    setRows(null);
    try {
      const qs = filter === "alle" ? "" : `?status=${filter}`;
      const data = await apiFetch<Delegation[]>(`/api/delegations${qs}`);
      setRows(data);
    } catch (err) {
      setError(
        err instanceof ApiRequestError
          ? err.detail
          : err instanceof Error
            ? err.message
            : "Liste konnte nicht geladen werden.",
      );
    }
  }, [filter]);

  useEffect(() => {
    void load();
  }, [load]);

  async function confirm(d: Delegation) {
    if (d.dokument_id == null) {
      setOpMsg("Kein Dokument zugeordnet — Upload noch offen.");
      return;
    }
    setBusyId(d.id);
    setOpMsg(null);
    try {
      await apiFetch(`/api/delegations/${d.id}/bestaetigen`, {
        method: "PUT",
        body: JSON.stringify({ dokument_id: d.dokument_id }),
        headers: { "Content-Type": "application/json" },
      });
      setOpMsg(`Delegation #${d.id} bestaetigt.`);
      await load();
    } catch (err) {
      setOpMsg(
        err instanceof ApiRequestError
          ? err.detail
          : err instanceof Error
            ? err.message
            : "Bestaetigung fehlgeschlagen.",
      );
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className="space-y-3">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-petrol-800">
            Delegationen an Mitarbeitende
          </h2>
          <p className="text-xs text-gray-500">
            Nachweise, die Sie ueber den Self-Service-Link von Mitarbeitenden
            anfordern.
          </p>
        </div>
        <div className="w-44">
          <Select
            label="Filter"
            value={filter}
            onChange={(e) =>
              setFilter(e.target.value as DelegationStatus | "alle")
            }
          >
            <option value="alle">Alle</option>
            <option value="offen">Offen</option>
            <option value="hochgeladen">Hochgeladen</option>
            <option value="bestaetigt">Bestaetigt</option>
          </Select>
        </div>
      </header>

      {opMsg && <Alert tone="info">{opMsg}</Alert>}
      {error && <Alert tone="error">{error}</Alert>}
      {rows === null && !error && (
        <div className="flex items-center gap-2 text-sm text-gray-500">
          <Spinner size={14} /> wird geladen …
        </div>
      )}

      {rows !== null && rows.length === 0 && (
        <p className="rounded-md border border-dashed border-gray-200 bg-gray-50 px-4 py-6 text-center text-sm text-gray-500">
          Keine Delegationen{filter !== "alle" ? ` mit Status "${filter}"` : ""}.
        </p>
      )}

      {rows !== null && rows.length > 0 && (
        <ul className="space-y-2">
          {rows.map((d) => (
            <li
              key={d.id}
              className="rounded-md border border-gray-200 bg-white px-3 py-2"
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={statusTone(d.status)}>{d.status}</Badge>
                    <span className="font-semibold text-gray-800">
                      {d.mitarbeiter_name}
                    </span>
                    <span className="font-mono text-[10px] text-gray-400">
                      {d.pflicht_id}
                    </span>
                  </div>
                  <p className="mt-0.5 text-xs text-gray-500">
                    erstellt {fmtDateTime(d.erstellt_am)}
                    {d.hochgeladen_am
                      ? ` · hochgeladen ${fmtDateTime(d.hochgeladen_am)}`
                      : ""}
                    {d.bestaetigt_am
                      ? ` · bestaetigt ${fmtDateTime(d.bestaetigt_am)}`
                      : ""}
                  </p>
                </div>
                {d.status === "hochgeladen" && (
                  <Button
                    type="button"
                    size="sm"
                    onClick={() => confirm(d)}
                    loading={busyId === d.id}
                  >
                    Bestaetigen
                  </Button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
