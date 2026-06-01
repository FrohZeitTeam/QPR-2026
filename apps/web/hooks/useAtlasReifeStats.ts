/**
 * useAtlasReifeStats — Atlas-Reifegrad-Statistik fuer das Cockpit-Atlas-Layout.
 *
 * Backend liefert die Verteilung der Pflichten ueber die Reifegrad-Stufen
 * (freigegeben / in-review / entwurf) plus Tier-A-Counter. Der Endpoint
 * (GET /api/admin/atlas/reife-stats) wird vom Sprint-3-Backend bereitgestellt.
 *
 * Wenn der Endpoint (noch) nicht existiert oder fehlschlaegt, faellt der Hook
 * stillschweigend auf null zurueck — der Aufrufer (Cockpit-Dashboard) MUSS
 * dann clientside aus der relevante-pflichten-Response zaehlen. Das ist mit
 * Absicht: der visuelle Filter-Bar darf nie blockieren.
 */
"use client";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";

export interface AtlasReifeStats {
  /** alle bekannten Pflichten im Atlas (relevant + nicht-relevant fuer die Org) */
  alle: number;
  freigegeben: number;
  in_review: number;
  entwurf: number;
  /** nur Tier-A-Pflichten — separater Tab im Filter-Bar */
  tier_a: number;
  /** anlassbezogen-spaeter (zaehlt sich auf den 26-Tile durch) */
  anlassbezogen: number | null;
  /** klaerung-noetig-Counter (rot-Tile mit Pulse) */
  klaerung_noetig: number | null;
}

interface UseAtlasReifeStatsResult {
  stats: AtlasReifeStats | null;
  isLoading: boolean;
  error: string | null;
  reload: () => void;
}

export function useAtlasReifeStats(): UseAtlasReifeStatsResult {
  const [stats, setStats] = useState<AtlasReifeStats | null>(null);
  const [isLoading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(() => {
    setLoading(true);
    setError(null);
    apiFetch<AtlasReifeStats>("/api/admin/atlas/reife-stats")
      .then((s) => {
        setStats(s);
      })
      .catch((e) => {
        // 404 / Endpoint noch nicht vorhanden → kein Fehler-State,
        // der Aufrufer macht den clientside-Fallback. Nur echte Server-
        // fehler oder Auth-Probleme nach oben durchreichen.
        if (e instanceof ApiRequestError && e.status === 404) {
          setStats(null);
        } else if (e instanceof Error) {
          setError(e.message);
        } else {
          setError("Reife-Stats konnten nicht geladen werden.");
        }
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return { stats, isLoading, error, reload };
}
