"use client";

/**
 * PflichtenDashboard (Issues #257 + #253 + #254).
 *
 * Funktionsumfang:
 *   - Default-Sicht: nur Tier-A-Pflichten ("Drip"). Nach 7 Tagen Onboarding
 *     auch Tier-B (pragmatische Schwelle aus localStorage onboarding_started_at).
 *   - "Alles zeigen"-Toggle (persistiert in localStorage, Org-Prefix).
 *   - Filter-Bar: Kategorie / Status.
 *   - Pin pro Pflicht (localStorage, Org-Prefix). Pinned IDs ignorieren das
 *     Drip-Filter — sie bleiben IMMER sichtbar.
 *   - Layout-Switch: Karten ↔ Listenansicht.
 *
 * Multi-Mandant: alle localStorage-Keys tragen ${orgId} im Suffix. Sonst würden
 * Pin-/Toggle-States zwischen gewechselten Mandanten vermischen (siehe ADR
 * Multi-Org und lib/api ACTIVE_ORG_KEY).
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Alert,
  Button,
  EmptyState,
  PageHeader,
  Select,
  Spinner,
} from "@/components/ui";
import { getActiveOrgId } from "@/lib/api";
import {
  useAtlasPflichten,
  type PflichtMitStatus,
  type PflichtStatus,
} from "@/hooks/useAtlasPflichten";
import { PflichtCard } from "./PflichtCard";
import { PflichtDetail } from "./PflichtDetail";

// ─── localStorage helpers ──────────────────────────────────────────────────

function orgKey(suffix: string): string {
  // 'global' wenn keine aktive Org gesetzt — kann z.B. beim ersten Login der Fall
  // sein, bevor X-Org-Id im Browser steht. Multi-Mandant kollidiert dann nicht.
  const id = getActiveOrgId() ?? "global";
  return `atlas_${suffix}_${id}`;
}

function readBool(key: string, fallback: boolean): boolean {
  if (typeof window === "undefined") return fallback;
  const raw = window.localStorage.getItem(key);
  if (raw === null) return fallback;
  return raw === "true";
}

function readStringSet(key: string): Set<string> {
  if (typeof window === "undefined") return new Set();
  const raw = window.localStorage.getItem(key);
  if (!raw) return new Set();
  try {
    const arr = JSON.parse(raw) as unknown;
    if (Array.isArray(arr)) return new Set(arr.filter((x): x is string => typeof x === "string"));
  } catch {
    // ignore corrupt JSON, start fresh
  }
  return new Set();
}

function writeBool(key: string, value: boolean): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(key, value ? "true" : "false");
}

function writeStringSet(key: string, value: Set<string>): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(key, JSON.stringify(Array.from(value).sort()));
}

/** Onboarding-Start-Datum (lazy beim ersten Mount gesetzt). */
function onboardingStartedAtISO(): string {
  if (typeof window === "undefined") return new Date().toISOString();
  const key = orgKey("onboarding_started_at");
  let v = window.localStorage.getItem(key);
  if (!v) {
    v = new Date().toISOString();
    window.localStorage.setItem(key, v);
  }
  return v;
}

const DRIP_TIER_B_AFTER_DAYS = 7;

/** Welche Tiers darf das Drip-Default zeigen? Basiert auf Onboarding-Datum. */
function defaultDripTiers(): Set<"A" | "B" | "C"> {
  if (typeof window === "undefined") return new Set(["A"]);
  const startISO = onboardingStartedAtISO();
  const days = Math.floor(
    (Date.now() - new Date(startISO).getTime()) / (1000 * 60 * 60 * 24),
  );
  return days >= DRIP_TIER_B_AFTER_DAYS ? new Set(["A", "B"]) : new Set(["A"]);
}

// ─── Component ─────────────────────────────────────────────────────────────

type Layout = "cards" | "list";

export function PflichtenDashboard() {
  const {
    pflichten,
    isLoading,
    loadError,
    reload,
    override,
    loadHistory,
  } = useAtlasPflichten();

  // localStorage-States werden erst nach Mount gelesen, damit SSR-Hydration
  // nicht mit `null vs. true`-Mismatches kaputtgeht.
  const [mounted, setMounted] = useState(false);
  const [showAll, setShowAll] = useState(false);
  const [pinned, setPinned] = useState<Set<string>>(new Set());
  const [layout, setLayout] = useState<Layout>("cards");
  const [filterKategorie, setFilterKategorie] = useState<string>("");
  const [filterStatus, setFilterStatus] = useState<string>("");
  const [selectedId, setSelectedId] = useState<string | null>(null);

  useEffect(() => {
    setMounted(true);
    setShowAll(readBool(orgKey("show_all"), false));
    setPinned(readStringSet(orgKey("pinned")));
    setLayout(
      readBool(orgKey("layout_list"), false) ? "list" : "cards",
    );
  }, []);

  const togglePin = useCallback((id: string) => {
    setPinned((cur) => {
      const next = new Set(cur);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      writeStringSet(orgKey("pinned"), next);
      return next;
    });
  }, []);

  const handleToggleShowAll = useCallback(() => {
    setShowAll((cur) => {
      const next = !cur;
      writeBool(orgKey("show_all"), next);
      return next;
    });
  }, []);

  const handleLayoutChange = useCallback((next: Layout) => {
    setLayout(next);
    writeBool(orgKey("layout_list"), next === "list");
  }, []);

  // Filterung
  const dripTiers = useMemo(() => defaultDripTiers(), []);

  const kategorien = useMemo(() => {
    if (!pflichten) return [];
    return Array.from(new Set(pflichten.map((p) => p.kategorie))).sort();
  }, [pflichten]);

  const sichtbar: PflichtMitStatus[] = useMemo(() => {
    if (!pflichten) return [];
    return pflichten.filter((p) => {
      // Pinned → IMMER sichtbar, alle anderen Filter werden ignoriert
      if (pinned.has(p.id)) return true;
      // Drip-Filter (nur wenn nicht "Alles zeigen")
      if (!showAll) {
        if (p.tier === null) return false;
        if (!dripTiers.has(p.tier)) return false;
      }
      // Kategorie-Filter
      if (filterKategorie && p.kategorie !== filterKategorie) return false;
      // Status-Filter
      if (filterStatus) {
        if (filterStatus === "__none__" && p.status !== null) return false;
        if (filterStatus !== "__none__" && p.status !== filterStatus) return false;
      }
      return true;
    });
  }, [pflichten, pinned, showAll, dripTiers, filterKategorie, filterStatus]);

  const selected = useMemo(() => {
    if (!selectedId || !pflichten) return null;
    return pflichten.find((p) => p.id === selectedId) ?? null;
  }, [selectedId, pflichten]);

  const handleOverride = useCallback(
    async (pflicht_id: string, status: PflichtStatus, grund: string) => {
      await override(pflicht_id, status, grund);
    },
    [override],
  );

  return (
    <div className="space-y-4">
      <PageHeader
        title="Pflichten-Cockpit"
        description="Alle für Ihren Pflegedienst relevanten Pflichten — gefiltert nach Roadmap-Tier. Pinnen Sie das, was Sie regelmäßig sehen müssen."
        actions={
          <Button
            variant="secondary"
            size="sm"
            onClick={reload}
            disabled={isLoading}
          >
            Neu laden
          </Button>
        }
      />

      {/* Toggle-Bar */}
      <div className="flex flex-wrap items-center gap-3 rounded-lg border border-gray-200 bg-white px-4 py-3">
        <label className="inline-flex items-center gap-2 text-sm text-gray-700">
          <input
            type="checkbox"
            checked={mounted ? showAll : false}
            onChange={handleToggleShowAll}
            className="h-4 w-4 rounded border-gray-300 text-cta focus:ring-cta"
          />
          <span>
            Alles zeigen{" "}
            <span className="text-xs text-gray-400">
              (Default: nur {Array.from(dripTiers).map((t) => `Tier ${t}`).join(" + ")})
            </span>
          </span>
        </label>

        <div className="ml-auto flex items-center gap-2">
          <span className="text-xs text-gray-500">Ansicht:</span>
          <div className="inline-flex overflow-hidden rounded-md border border-gray-300 text-xs">
            <button
              type="button"
              onClick={() => handleLayoutChange("cards")}
              className={`px-3 py-1.5 ${
                layout === "cards"
                  ? "bg-petrol-600 text-white"
                  : "bg-white text-gray-700 hover:bg-gray-50"
              }`}
            >
              Karten
            </button>
            <button
              type="button"
              onClick={() => handleLayoutChange("list")}
              className={`px-3 py-1.5 ${
                layout === "list"
                  ? "bg-petrol-600 text-white"
                  : "bg-white text-gray-700 hover:bg-gray-50"
              }`}
            >
              Liste
            </button>
          </div>
        </div>
      </div>

      {/* Filter-Bar */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <Select
          label="Kategorie"
          value={filterKategorie}
          onChange={(e) => setFilterKategorie(e.target.value)}
        >
          <option value="">Alle Kategorien</option>
          {kategorien.map((k) => (
            <option key={k} value={k}>
              {k}
            </option>
          ))}
        </Select>
        <Select
          label="Status"
          value={filterStatus}
          onChange={(e) => setFilterStatus(e.target.value)}
        >
          <option value="">Alle Status</option>
          <option value="__none__">Noch nicht bewertet</option>
          <option value="erforderlich">Erforderlich</option>
          <option value="in-arbeit">In Arbeit</option>
          <option value="erfuellt">Erfüllt</option>
          <option value="klaerung-noetig">Klärung nötig</option>
          <option value="anlassbezogen">Anlassbezogen</option>
          <option value="nicht-erforderlich">Nicht erforderlich</option>
        </Select>
        <div className="flex flex-col justify-end">
          <p className="text-xs text-gray-500">
            {sichtbar.length} von {pflichten?.length ?? 0} Pflichten sichtbar
            {pinned.size > 0 && ` · ${pinned.size} gepinnt`}
          </p>
        </div>
      </div>

      {loadError && <Alert tone="error">{loadError}</Alert>}

      {isLoading && (
        <div className="flex items-center justify-center py-16 text-petrol-600">
          <Spinner size={28} />
        </div>
      )}

      {!isLoading && pflichten && sichtbar.length === 0 && (
        <EmptyState
          title="Keine Pflichten passen aktuell zum Filter"
          description={
            showAll
              ? "Setzen Sie die Kategorie- oder Status-Filter zurück."
              : 'Aktivieren Sie „Alles zeigen“, um Tier-B/C-Pflichten anzuzeigen, oder pinnen Sie einzelne Pflichten.'
          }
        />
      )}

      {!isLoading && sichtbar.length > 0 && (
        <div
          className={
            layout === "cards"
              ? "grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3"
              : "flex flex-col gap-2"
          }
        >
          {sichtbar.map((p) => (
            <PflichtCard
              key={p.id}
              pflicht={p}
              pinned={pinned.has(p.id)}
              onTogglePin={() => togglePin(p.id)}
              onOpen={() => setSelectedId(p.id)}
              variant={layout === "cards" ? "card" : "row"}
            />
          ))}
        </div>
      )}

      {selected && (
        <PflichtDetail
          pflicht={selected}
          onClose={() => setSelectedId(null)}
          onOverride={handleOverride}
          loadHistory={loadHistory}
        />
      )}
    </div>
  );
}
