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
import { usePathname, useRouter, useSearchParams } from "next/navigation";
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
import {
  matchesRollenFilter,
  parseRollenQuery,
  serializeRollenQuery,
  type RolleKey,
} from "@/lib/rollen";
import { BenchmarkWidget } from "./BenchmarkWidget";
import { PflichtCard } from "./PflichtCard";
import { PflichtDetail } from "./PflichtDetail";
import { RollenFilterBar } from "./RollenFilterBar";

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
    loadDetail,
    score,
    scoreError,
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

  // Rollen-Filter (Issue #261). State lebt im URL-Query (?rolle=qmb,pdl) —
  // damit ist die Sicht direkt linkbar. Beim Toggle wird router.replace
  // genutzt, nicht push: jeder Chip-Klick darf NICHT die Browser-History
  // verschmutzen (sonst funktioniert der Zurück-Button nicht mehr sinnvoll).
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const aktiveRollen: Set<RolleKey> = useMemo(
    () => parseRollenQuery(searchParams.get("rolle")),
    [searchParams],
  );

  const handleRollenChange = useCallback(
    (next: Set<RolleKey>) => {
      const params = new URLSearchParams(searchParams.toString());
      const serialized = serializeRollenQuery(next);
      if (serialized) {
        params.set("rolle", serialized);
      } else {
        params.delete("rolle");
      }
      const qs = params.toString();
      router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false });
    },
    [router, pathname, searchParams],
  );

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

  // Filterung — dripTiers im State, aus useEffect berechnet (kein Side-Effect
  // im useMemo, plus erlaubt späteres Live-Refresh, z.B. nach Tag-7-Schwelle).
  const [dripTiers, setDripTiers] = useState<Set<"A" | "B" | "C">>(new Set(["A"]));
  useEffect(() => {
    if (!mounted) return;
    setDripTiers(defaultDripTiers());
  }, [mounted]);

  const kategorien = useMemo(() => {
    if (!pflichten) return [];
    return Array.from(new Set(pflichten.map((p) => p.kategorie))).sort();
  }, [pflichten]);

  // Versteckt-Counter: Pflichten ohne Tier oder mit nicht-aktivem Tier — wir
  // zeigen das als Banner ("N weitere Pflichten — 'Alles zeigen' aktivieren")
  // damit der User nicht denkt, das System hätte was vergessen.
  //
  // Hinweis Issue #261: Rollen-Filter zählt NICHT in den Versteckt-Counter
  // rein. Der Counter sagt "wegen Tier ausgeblendet" — ein aktiver
  // Rollen-Filter ist eine bewusste User-Wahl, kein systemseitiges
  // Verstecken. Sonst wäre die Banner-Aussage missverständlich.
  const versteckte_count: number = useMemo(() => {
    if (!pflichten || showAll) return 0;
    return pflichten.filter((p) => {
      if (pinned.has(p.id)) return false;  // ist sichtbar via Pin
      if (p.tier === null) return true;     // ohne Tier: versteckt
      if (!dripTiers.has(p.tier as "A" | "B" | "C")) return true;
      return false;
    }).length;
  }, [pflichten, showAll, pinned, dripTiers]);

  const sichtbar: PflichtMitStatus[] = useMemo(() => {
    if (!pflichten) return [];
    return pflichten.filter((p) => {
      // Pinned → IMMER sichtbar, alle anderen Filter werden ignoriert.
      // Inkl. Rollen-Filter: der User hat die Pflicht bewusst gepinnt,
      // ein Rollen-Switch soll sie nicht plötzlich verstecken.
      if (pinned.has(p.id)) return true;
      // Drip-Filter (nur wenn nicht "Alles zeigen")
      if (!showAll) {
        if (p.tier === null) return false;
        if (!dripTiers.has(p.tier as "A" | "B" | "C")) return false;
      }
      // Kategorie-Filter
      if (filterKategorie && p.kategorie !== filterKategorie) return false;
      // Status-Filter
      if (filterStatus) {
        if (filterStatus === "__none__" && p.status !== null) return false;
        if (filterStatus !== "__none__" && p.status !== filterStatus) return false;
      }
      // Rollen-Filter (Issue #261) — OR-Match, 'alle-mitarbeitende' immer drin
      if (!matchesRollenFilter(p.verantwortlich, aktiveRollen)) return false;
      return true;
    });
  }, [
    pflichten,
    pinned,
    showAll,
    dripTiers,
    filterKategorie,
    filterStatus,
    aktiveRollen,
  ]);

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

      {/* Benchmark-Widget (Issue #262) — Score + Branchen-Vergleich + Mock-Disclaimer */}
      <BenchmarkWidget score={score} isLoading={isLoading} error={scoreError} />

      {/* Rollen-Filter (Issue #261) — DSB/QMB/PDL/... als Chip-Bar.
          State lebt im URL-Query, damit Sichten direkt linkbar sind. */}
      <RollenFilterBar aktive={aktiveRollen} onChange={handleRollenChange} />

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

        {/* Versteckt-Banner — ADR 0004 Grundprinzip 2: nichts bevormundet */}
        {versteckte_count > 0 && (
          <button
            type="button"
            onClick={handleToggleShowAll}
            className="ml-3 inline-flex items-center gap-1.5 rounded-md border border-amber-300 bg-amber-50 px-2.5 py-1 text-xs text-amber-900 hover:bg-amber-100"
            title="Diese Pflichten sind aktuell ausgeblendet (Tier-C, ohne Tier, oder spätere Phase)"
          >
            <svg className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            {versteckte_count} weitere Pflicht{versteckte_count === 1 ? "" : "en"} ausgeblendet — Alles zeigen
          </button>
        )}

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
          loadDetail={loadDetail}
          relevantIds={new Set((pflichten ?? []).map((p) => p.id))}
          onSwitchPflicht={(id) => {
            // Cross-Ref-Klick: nur umschalten, wenn die Ziel-Pflicht auch
            // in der aktuellen Org-relevanten Liste ist. Out-of-Scope-Refs
            // werden in PflichtDetail bereits disabled gerendert (via
            // relevantIds-prop), kein silent No-Op mehr.
            const target = pflichten?.find((p) => p.id === id);
            if (target) setSelectedId(id);
          }}
        />
      )}
    </div>
  );
}
