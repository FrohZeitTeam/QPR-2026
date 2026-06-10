"use client";

/**
 * AtlasReifeStatsTile — Self-fetchender Tile fuer Reifegrad-Stats.
 *
 * Liest /api/admin/atlas/reife-stats und rendert eine Card mit:
 *   - Gesamtzahl Master-Pflichten
 *   - Splash-Bar (gruen=freigegeben, amber=review, grau=entwurf)
 *   - Counter-Zeile "freigegeben / Review / Entwurf"
 *   - Kompakter Link "→ Atlas-Reife oeffnen" zur /admin/atlas-reife-Page
 *
 * Wird in /admin/research im StatusTileGrid eingehaengt (Sprint 3 — die
 * Page hat bereits eine custom-Tile-Implementierung; diese Komponente ist
 * der nun praeferierte Single-Source-Way, sodass das R&D-Dashboard und
 * spaetere Embeddings (z. B. Onboarding-Health) das Tile teilen koennen).
 *
 * Loading- + Error-States degradieren graceful zu Skeleton/Hinweis-Tile,
 * damit das StatusTileGrid nie blockiert.
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Card, CardBody, Spinner } from "@/components/ui";
import { AtlasReifeStatTile } from "./AtlasReifeStatTile";

interface ReifeStatsResponse {
  entwurf: number;
  review: number;
  freigegeben: number;
  gesamt: number;
  live_sichtbar: number;
}

interface Props {
  /**
   * Wenn true, wird der "Atlas-Reife oeffnen"-Link angezeigt; Default true.
   * Auf der R&D-Page selbst kann das ausgeblendet werden, falls der Link
   * redundant waere.
   */
  showOpenLink?: boolean;
}

export function AtlasReifeStatsTile({ showOpenLink = true }: Props) {
  const [stats, setStats] = useState<ReifeStatsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    apiFetch<ReifeStatsResponse>("/api/admin/atlas/reife-stats")
      .then((s) => {
        if (!cancelled) setStats(s);
      })
      .catch((e: unknown) => {
        if (cancelled) return;
        if (e instanceof ApiRequestError && e.status === 404) {
          // Endpoint nicht verfuegbar — degradiere stillschweigend.
          setStats(null);
        } else if (e instanceof Error) {
          setError(e.message);
        } else {
          setError("Reife-Stats konnten nicht geladen werden.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <Card className="!shadow-sm" data-testid="atlas-reife-stats-tile">
      <CardBody className="flex flex-col gap-2 !py-5">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-gray-500">
          Atlas-Reifegrad
        </div>
        <div className="text-4xl font-extrabold leading-none text-petrol-800 tabular-nums">
          {loading ? "…" : (stats?.gesamt ?? "—")}
        </div>
        <div className="text-xs leading-snug text-gray-600">
          {loading && (
            <span className="flex items-center gap-1.5">
              <Spinner size={12} /> Stats werden geladen …
            </span>
          )}
          {!loading && error && (
            <span className="text-red-700">{error}</span>
          )}
          {!loading && !error && stats && (
            <>
              {stats.freigegeben} freigegeben · {stats.review} Review ·{" "}
              {stats.entwurf} Entwurf
            </>
          )}
          {!loading && !error && !stats && (
            <span className="text-gray-500">Keine Statistik verfügbar.</span>
          )}
        </div>
        {stats && (
          <AtlasReifeStatTile
            freigegeben={stats.freigegeben}
            review={stats.review}
            entwurf={stats.entwurf}
          />
        )}
        {showOpenLink && (
          <Link
            href="/admin/atlas-reife"
            className="mt-1 text-[11px] font-semibold uppercase tracking-wider text-petrol-700 hover:text-petrol-900"
          >
            → Atlas-Reife oeffnen
          </Link>
        )}
      </CardBody>
    </Card>
  );
}
