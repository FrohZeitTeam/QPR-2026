"use client";

/**
 * Cockpit-Banner mit bald ablaufenden Pflicht-Weiterbildungen (Issue #275).
 *
 * Liest ``GET /api/weiterbildungen/alerts`` (Default-Fenster 30 Tage) und
 * zeigt die Treffer kompakt — abgelaufene oben, dann nach gueltig_bis
 * aufsteigend. Wenn die Liste leer ist, rendert das Banner nichts.
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import { Alert, Badge } from "@/components/ui";
import {
  WEITERBILDUNGS_TYP_LABELS,
  type WeiterbildungAlert,
} from "@/lib/weiterbildung-types";

export function WeiterbildungsAlertsBanner() {
  const [alerts, setAlerts] = useState<WeiterbildungAlert[]>([]);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    apiFetch<WeiterbildungAlert[]>("/api/weiterbildungen/alerts")
      .then((rows) => setAlerts(rows))
      .catch(() => setAlerts([]))
      .finally(() => setLoaded(true));
  }, []);

  if (!loaded || alerts.length === 0) return null;

  const overdue = alerts.filter((a) => a.tage_verbleibend < 0).length;
  const soon = alerts.length - overdue;

  return (
    <Alert tone="warning">
      <div className="space-y-2">
        <div className="font-semibold">
          {overdue > 0 && (
            <span>
              {overdue} Pflicht-Weiterbildung{overdue === 1 ? "" : "en"} abgelaufen
            </span>
          )}
          {overdue > 0 && soon > 0 && <span> · </span>}
          {soon > 0 && (
            <span>
              {soon} in den naechsten 30 Tagen faellig
            </span>
          )}
        </div>
        <ul className="text-sm space-y-1">
          {alerts.slice(0, 5).map((a) => (
            <li key={a.id} className="flex items-center gap-2 flex-wrap">
              <span className="font-medium">{a.mitarbeiter_name}</span>
              <span className="text-gray-600">
                {WEITERBILDUNGS_TYP_LABELS[a.weiterbildungs_typ]}
              </span>
              <Badge tone={a.tage_verbleibend < 0 ? "red" : "orange"}>
                {a.tage_verbleibend < 0
                  ? `${Math.abs(a.tage_verbleibend)} Tage abgelaufen`
                  : `in ${a.tage_verbleibend} Tagen`}
              </Badge>
            </li>
          ))}
          {alerts.length > 5 && (
            <li className="text-xs text-gray-500">
              +{alerts.length - 5} weitere
            </li>
          )}
        </ul>
        <Link
          href="/mitarbeiter"
          className="text-sm font-medium text-petrol-700 hover:underline"
        >
          Mitarbeiter-Stammdaten oeffnen
        </Link>
      </div>
    </Alert>
  );
}
