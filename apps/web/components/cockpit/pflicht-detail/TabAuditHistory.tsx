"use client";

/**
 * TabAuditHistory — Status-History-Liste aus /api/cockpit/atlas/status/{id}/history.
 *
 * Layout pro Eintrag: 2-Spalten-Grid [Datum (mono) | Status-Aenderung + Grund].
 * Loading + Error werden inline gerendert; leere History zeigt einen
 * dezenten "Noch keine Aenderungen erfasst."-Hinweis.
 */

import { Alert, Badge, Spinner } from "@/components/ui";
import type { StatusHistoryEntry } from "@/hooks/useAtlasPflichten";
import { statusLabel } from "../StatusBadge";

interface TabAuditHistoryProps {
  history: StatusHistoryEntry[] | null;
  loading: boolean;
  error: string | null;
}

/** Status-Quelle als lesbares Label statt Code-Slug. */
function quelleLabel(quelle: string | null): string {
  switch (quelle) {
    case "inferenz":
      return "Empfehlung";
    case "manuell":
      return "Manuell angepasst";
    case "dokument-import":
      return "Aus Dokument";
    case "ki-dialog":
      return "KI-Chat";
    case "default":
      return "Standard";
    default:
      return quelle ?? "—";
  }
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

export function TabAuditHistory({
  history,
  loading,
  error,
}: TabAuditHistoryProps) {
  return (
    <section>
      <h3 className="mb-3 flex items-center gap-2 text-base font-bold text-petrol-800">
        <span aria-hidden className="text-gray-600">
          ●
        </span>
        Verlauf
      </h3>

      {loading && (
        <div className="flex items-center gap-2 text-sm text-gray-500">
          <Spinner size={14} /> wird geladen …
        </div>
      )}
      {error && <Alert tone="error">{error}</Alert>}
      {!loading && history !== null && history.length === 0 && (
        <p className="text-xs text-gray-500">Noch keine Änderungen erfasst.</p>
      )}
      {!loading && history && history.length > 0 && (
        <ol className="list-none divide-y divide-gray-200 p-0">
          {history.map((h) => (
            <li key={h.id} className="grid grid-cols-[110px_1fr] gap-3 py-3">
              <div className="font-mono text-xs text-gray-600">
                {fmtDateTime(h.geaendert_am)}
              </div>
              <div>
                <div className="flex flex-wrap items-center gap-2 text-sm text-gray-900">
                  <span>
                    {h.alt_status ? `${statusLabel(h.alt_status)} → ` : "Neu → "}
                    <strong className="text-petrol-700">
                      {statusLabel(h.neu_status)}
                    </strong>
                  </span>
                  <Badge tone="gray">{quelleLabel(h.neu_status_quelle)}</Badge>
                  <span className="text-xs text-gray-500">
                    durch {h.geaendert_durch ?? "—"}
                  </span>
                </div>
                {h.grund && (
                  <p className="mt-1 text-[0.8125rem] italic text-gray-600">
                    {h.grund}
                  </p>
                )}
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
