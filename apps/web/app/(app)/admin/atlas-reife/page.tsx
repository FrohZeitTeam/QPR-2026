"use client";

/**
 * /admin/atlas-reife — R&D Reifegrad-Workspace (Admin-only).
 *
 * Liste aller Atlas-Pflichten mit Reifegrad-Filter (Default: review),
 * Klick auf "Setzen" oeffnet den PflichtDetail-Drawer mit dem
 * ReifegradControl im Vordergrund. Rechts ist eine schmale Audit-History-
 * Sidebar mit den letzten 20 Reife-Aenderungen ueber alle Pflichten —
 * Reviewer sehen sofort, was zuletzt umgestellt wurde.
 *
 * Datenquellen:
 *   GET /api/admin/atlas/pflichten           — ALLE Pflichten inkl. entwurf
 *   GET /api/admin/atlas/reife-stats         — Verteilung fuer Counter-Chips
 *   GET /api/admin/atlas/reife/{id}/history  — pro Pflicht (im Drawer)
 *   GET /api/cockpit/atlas/pflicht/{id}      — Detail fuer Drawer
 *
 * Audit-History-Sidebar liest die History EINER Pflicht pro Klick — eine
 * globale "letzte 20 ueber alle Pflichten"-Aggregation existiert backend-
 * seitig (Stand jetzt) noch nicht; wir zeigen statt dessen die History der
 * zuletzt im Drawer geoeffneten Pflicht. Sobald das Backend einen
 * /reife/recent-Endpoint liefert, hier umstellen.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  Alert,
  Badge,
  Button,
  Card,
  CardBody,
  PageHeader,
  Spinner,
} from "@/components/ui";
import { AtlasReifeStatTile } from "@/components/admin/AtlasReifeStatTile";
import { PflichtDetail } from "@/components/cockpit/PflichtDetail";
import type {
  PflichtMitStatus,
  PflichtDetail as PflichtDetailType,
  PflichtStatus,
  StatusHistoryEntry,
} from "@/hooks/useAtlasPflichten";

interface AdminPflichtRow {
  id: string;
  titel: string;
  kategorie: string;
  atlas_reife: string;
  tier: string | null;
}

interface ReifeStatsResponse {
  entwurf: number;
  review: number;
  freigegeben: number;
  ueberarbeitung: number;
  gesamt: number;
  live_sichtbar: number;
}

interface AtlasReifeAuditEntry {
  id: number;
  pflicht_id: string;
  alt_reife: string | null;
  neu_reife: string;
  geaendert_durch_user_id: number | null;
  grund: string | null;
  atlas_version_sha: string | null;
  created_at: string;
}

type ReifeFilter = "all" | "entwurf" | "review" | "freigegeben" | "ueberarbeitung";

const FILTER_LABEL: Record<ReifeFilter, string> = {
  all: "Alle",
  entwurf: "Entwurf",
  review: "Review",
  freigegeben: "Freigegeben",
  ueberarbeitung: "Überarbeitung",
};

function reifeBadgeTone(
  reife: string,
): "gray" | "yellow" | "green" | "red" {
  if (reife === "freigegeben") return "green";
  if (reife === "review") return "yellow";
  if (reife === "ueberarbeitung") return "red";
  return "gray";
}

function reifeLabel(reife: string): string {
  if (reife === "freigegeben") return "Freigegeben";
  if (reife === "review") return "Review";
  if (reife === "entwurf") return "Entwurf";
  if (reife === "ueberarbeitung") return "Überarbeitung";
  return reife;
}

function formatDateTime(iso: string): string {
  try {
    return new Date(iso).toLocaleString("de-DE", {
      day: "2-digit",
      month: "2-digit",
      year: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

export default function AtlasReifeAdminPage() {
  const { user, loading: authLoading } = useAuth();

  const [rows, setRows] = useState<AdminPflichtRow[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState<ReifeStatsResponse | null>(null);

  const [filter, setFilter] = useState<ReifeFilter>("review");
  const [search, setSearch] = useState("");

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [selectedHistory, setSelectedHistory] = useState<
    AtlasReifeAuditEntry[]
  >([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  const reload = useCallback(() => {
    if (!user?.is_admin) return;
    setLoading(true);
    setError(null);
    apiFetch<AdminPflichtRow[]>("/api/admin/atlas/pflichten")
      .then((r) => setRows(r))
      .catch((e) => {
        if (e instanceof ApiRequestError) {
          setError(
            `Pflichten konnten nicht geladen werden (${e.status}): ${e.detail}`,
          );
        } else {
          setError("Pflichten konnten nicht geladen werden — Netzwerkfehler.");
        }
        setRows([]);
      })
      .finally(() => setLoading(false));

    apiFetch<ReifeStatsResponse>("/api/admin/atlas/reife-stats")
      .then(setStats)
      .catch(() => setStats(null));
  }, [user]);

  useEffect(() => {
    if (authLoading) return;
    reload();
  }, [authLoading, reload]);

  // History fuer die im Drawer geoeffnete Pflicht — bildet die "Audit-
  // History-Sidebar". Bei Pflicht-Wechsel neu laden.
  useEffect(() => {
    if (!selectedId) {
      setSelectedHistory([]);
      return;
    }
    setHistoryLoading(true);
    apiFetch<AtlasReifeAuditEntry[]>(
      `/api/admin/atlas/reife/${encodeURIComponent(selectedId)}/history`,
    )
      .then((h) => setSelectedHistory(h.slice(0, 20)))
      .catch(() => setSelectedHistory([]))
      .finally(() => setHistoryLoading(false));
  }, [selectedId]);

  const filtered = useMemo(() => {
    if (!rows) return [];
    const q = search.trim().toLowerCase();
    return rows.filter((r) => {
      if (filter !== "all" && r.atlas_reife !== filter) return false;
      if (q && !`${r.id} ${r.titel}`.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [rows, filter, search]);

  // PflichtDetail-Drawer braucht ein "PflichtMitStatus"-Objekt — wir leiten
  // es aus der AdminPflichtRow ab; Felder die im Drawer fuer den Reifegrad-
  // Workflow nicht relevant sind, fuellen wir mit sicheren Defaults.
  const selectedAsPflicht: PflichtMitStatus | null = useMemo(() => {
    if (!selectedId || !rows) return null;
    const row = rows.find((r) => r.id === selectedId);
    if (!row) return null;
    return {
      id: row.id,
      titel: row.titel,
      kategorie: row.kategorie,
      status: null,
      status_quelle: null,
      naechste_pruefung: null,
      profil_unvollstaendig: false,
      tier: (row.tier as "A" | "B" | "C" | null) ?? null,
      inferenz_begruendung: null,
      verantwortlich: [],
    };
  }, [selectedId, rows]);

  const loadHistory = useCallback(
    async (pflicht_id: string): Promise<StatusHistoryEntry[]> => {
      try {
        return await apiFetch<StatusHistoryEntry[]>(
          `/api/cockpit/atlas/status/${encodeURIComponent(pflicht_id)}/history`,
        );
      } catch {
        return [];
      }
    },
    [],
  );

  const loadDetail = useCallback(
    async (pflicht_id: string): Promise<PflichtDetailType> => {
      return apiFetch<PflichtDetailType>(
        `/api/cockpit/atlas/pflicht/${encodeURIComponent(pflicht_id)}`,
      );
    },
    [],
  );

  const handleOverride = useCallback(
    async (pflicht_id: string, status: PflichtStatus, grund: string) => {
      await apiFetch<PflichtMitStatus>("/api/cockpit/atlas/status", {
        method: "POST",
        body: JSON.stringify({
          pflicht_id,
          neuer_status: status,
          grund,
        }),
      });
    },
    [],
  );

  // ── Auth-Gating ──────────────────────────────────────────────────────────
  if (authLoading) {
    return <p className="text-sm text-gray-500">Wird geladen …</p>;
  }
  if (!user) {
    return null;
  }
  if (!user.is_admin) {
    return (
      <div className="max-w-2xl">
        <PageHeader
          title="Atlas-Reife"
          description="Interner Bereich — nur fuer das R&D-Team."
        />
        <Card>
          <CardBody>
            <p className="text-sm text-gray-700">
              Sie haben aktuell keine Berechtigung fuer den Atlas-Reife-Bereich.
            </p>
          </CardBody>
        </Card>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl">
      <div className="mb-2 text-[11px] font-bold uppercase tracking-[0.08em] text-petrol-600">
        R&D · Atlas-Reife
      </div>
      <PageHeader
        title="Atlas-Reifegrad-Workspace"
        description="Setze pro Pflicht den Reifegrad (entwurf → review → freigegeben). Default-Filter zeigt offene Review-Kandidaten. Aenderungen werden mit Begruendung im Audit-Trail protokolliert."
      />

      {stats && (
        <Card className="!shadow-sm mb-6">
          <CardBody className="!py-4">
            <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
              Verteilung ueber {stats.gesamt} Master-Pflichten
            </div>
            <AtlasReifeStatTile
              freigegeben={stats.freigegeben}
              review={stats.review}
              ueberarbeitung={stats.ueberarbeitung}
              entwurf={stats.entwurf}
            />
          </CardBody>
        </Card>
      )}

      {/* Filter-Chips + Suche */}
      <div className="mb-4 flex flex-wrap items-center gap-2">
        {(["all", "entwurf", "review", "ueberarbeitung", "freigegeben"] as ReifeFilter[]).map(
          (f) => {
            const count =
              f === "all"
                ? stats?.gesamt ?? rows?.length ?? 0
                : stats?.[f as "entwurf" | "review" | "freigegeben" | "ueberarbeitung"] ?? 0;
            const active = filter === f;
            return (
              <button
                key={f}
                type="button"
                onClick={() => setFilter(f)}
                className={
                  "rounded-full px-3 py-1.5 text-xs font-semibold transition-colors " +
                  (active
                    ? "bg-petrol-700 text-white"
                    : "bg-gray-100 text-gray-700 hover:bg-petrol-100 hover:text-petrol-800")
                }
              >
                {FILTER_LABEL[f]} ({count})
              </button>
            );
          },
        )}
        <div className="ml-auto w-full sm:w-72">
          <input
            type="search"
            placeholder="Suche nach ID oder Titel …"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full rounded-md border border-gray-300 px-3 py-1.5 text-sm focus:border-petrol-500 focus:outline-none focus:ring-1 focus:ring-petrol-500"
          />
        </div>
      </div>

      {error && (
        <p
          className="mb-4 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700"
          role="alert"
        >
          {error}
        </p>
      )}

      {/* Layout: 2-Spalten — Liste links, Audit-History rechts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_320px]">
        {/* Liste */}
        <div>
          {loading ? (
            <p className="flex items-center gap-2 text-sm text-gray-500">
              <Spinner size={14} /> Pflichten werden geladen …
            </p>
          ) : filtered.length === 0 ? (
            <Card>
              <CardBody>
                <p className="text-sm text-gray-500">
                  Keine Pflichten passen zum aktuellen Filter
                  {filter !== "all" ? ` (${FILTER_LABEL[filter]})` : ""}.
                </p>
              </CardBody>
            </Card>
          ) : (
            <ul className="space-y-2" data-testid="atlas-reife-list">
              {filtered.map((row) => (
                <li
                  key={row.id}
                  className="flex flex-wrap items-center gap-3 rounded-lg border border-gray-200 bg-white px-4 py-3 shadow-sm transition-shadow hover:shadow-md"
                >
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <code className="rounded bg-petrol-50 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-petrol-700">
                        {row.id}
                      </code>
                      <Badge tone={reifeBadgeTone(row.atlas_reife)}>
                        {reifeLabel(row.atlas_reife)}
                      </Badge>
                      {row.tier && (
                        <Badge tone="gray">Tier {row.tier}</Badge>
                      )}
                    </div>
                    <p className="mt-1 text-sm font-medium text-petrol-800 truncate">
                      {row.titel}
                    </p>
                    <p className="text-xs text-gray-500">{row.kategorie}</p>
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    onClick={() => setSelectedId(row.id)}
                  >
                    Setzen
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Audit-History-Sidebar */}
        <aside
          className="lg:sticky lg:top-4 self-start"
          aria-label="Audit-History"
        >
          <Card className="!shadow-sm">
            <CardBody>
              <h3 className="mb-1 text-sm font-bold text-petrol-800">
                Audit-History
              </h3>
              <p className="mb-3 text-[11px] text-gray-500">
                {selectedId
                  ? `Letzte 20 Reife-Aenderungen fuer ${selectedId}.`
                  : "Eine Pflicht oeffnen — die letzten 20 Aenderungen erscheinen hier."}
              </p>
              {historyLoading && (
                <p className="flex items-center gap-2 text-xs text-gray-500">
                  <Spinner size={12} /> wird geladen …
                </p>
              )}
              {!historyLoading && selectedHistory.length === 0 && selectedId && (
                <p className="text-xs italic text-gray-500">
                  Noch kein Audit-Eintrag fuer diese Pflicht.
                </p>
              )}
              <ul className="space-y-2 text-xs">
                {selectedHistory.map((h) => (
                  <li
                    key={h.id}
                    className="rounded border border-gray-200 bg-gray-50 px-2.5 py-2"
                  >
                    <div className="font-mono text-[10px] text-gray-500">
                      {formatDateTime(h.created_at)}
                    </div>
                    <div className="mt-0.5 flex items-center gap-1">
                      <span className="text-gray-600">
                        {h.alt_reife ?? "—"}
                      </span>
                      <span aria-hidden className="text-petrol-500">
                        →
                      </span>
                      <span className="font-semibold text-petrol-800">
                        {h.neu_reife}
                      </span>
                    </div>
                    {h.grund && (
                      <p className="mt-1 text-gray-700">{h.grund}</p>
                    )}
                    {h.geaendert_durch_user_id !== null && (
                      <p className="mt-0.5 text-[10px] italic text-gray-500">
                        User #{h.geaendert_durch_user_id}
                      </p>
                    )}
                  </li>
                ))}
              </ul>
            </CardBody>
          </Card>
        </aside>
      </div>

      {selectedAsPflicht && (
        <PflichtDetail
          pflicht={selectedAsPflicht}
          onClose={() => {
            setSelectedId(null);
            // Liste neu laden, damit ein moeglicher Reifegrad-Wechsel sichtbar ist.
            reload();
          }}
          onOverride={handleOverride}
          loadHistory={loadHistory}
          loadDetail={loadDetail}
          reifegradFocus
        />
      )}
    </div>
  );
}
