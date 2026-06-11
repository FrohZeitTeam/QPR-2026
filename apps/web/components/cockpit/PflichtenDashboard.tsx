"use client";

/**
 * PflichtenDashboard (Issues #257 + #253 + #254 + Cockpit-Atlas-Redesign).
 *
 * Funktionsumfang:
 *   - Top-Bar mit Score-Donut + 4 Inferenz-Stat-Tiles (AtlasTopBar)
 *   - Reifegrad-Filter-Tabs ("Alle / Freigegeben / In Review / Tier-A nur")
 *   - Entwurf-Toggle ("Auch Entwurfs-Pflichten zeigen") — default OFF
 *   - View-Switch (Grid/Liste)
 *   - Kompakte AtlasPflichtCard mit Tier-Stripe, Reifegrad-Badge, Templates-Counter
 *   - Sticky Right-Sidebar: Rolle (chips) + MD-QPR-Toggle + Kategorie-Multi-Select
 *   - Bisheriger Pin + Drip-Mechanismus bleibt erhalten (lokalStorage, Org-scoped)
 *
 * Multi-Mandant: alle localStorage-Keys tragen ${orgId} im Suffix.
 *
 * Reifegrad: Bis das Backend einen `reifegrad`-Wert in PflichtMitStatus
 * liefert, mappt das Dashboard heuristisch:
 *   - Pflichten ohne Status (status==null) → "review"
 *   - Pflichten mit Tier===null → "entwurf"
 *   - Alle anderen → "freigegeben"
 * Sobald das Backend liefert, hier zentral umstellen — alle Children
 * konsumieren `reifegrad` nur als Prop.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import {
  Alert,
  Button,
  EmptyState,
  Spinner,
} from "@/components/ui";
import { getActiveOrgId } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  useAtlasPflichten,
  type PflichtMitStatus,
  type PflichtStatus,
} from "@/hooks/useAtlasPflichten";
import { useAtlasReifeStats } from "@/hooks/useAtlasReifeStats";
import {
  matchesRollenFilter,
  parseRollenQuery,
  serializeRollenQuery,
  type RolleKey,
} from "@/lib/rollen";
import { AtlasTopBar } from "./AtlasTopBar";
import { AtlasPflichtCard, type Reifegrad } from "./AtlasPflichtCard";
import { EntwurfToggle } from "./EntwurfToggle";
import { PflichtCard } from "./PflichtCard";
import { PflichtDetail } from "./PflichtDetail";
import {
  ReifegradFilterTabs,
  type ReifegradTab,
} from "./ReifegradFilterTabs";
import { StickyFilterSidebar } from "./StickyFilterSidebar";
import { ViewSwitch, type AtlasView } from "./ViewSwitch";

// ─── localStorage helpers ──────────────────────────────────────────────────

function orgKey(suffix: string): string {
  const id = getActiveOrgId() ?? "global";
  return `atlas_${suffix}_${id}`;
}

/**
 * Inferenz-Vorschläge zählen zu ihrer fachlichen Status-Familie
 * (vermutlich-erforderlich → erforderlich, anlassbezogen-später →
 * anlassbezogen), damit KPI-Kacheln und Filter dieselbe Welt zeigen.
 */
function statusFamilie(status: string | null): string | null {
  if (status === "vermutlich-erforderlich") return "erforderlich";
  if (status === "anlassbezogen-spaeter") return "anlassbezogen";
  return status;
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
    // ignore corrupt JSON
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

// ─── Reifegrad-Heuristik ───────────────────────────────────────────────────

/**
 * Mappt eine Pflicht heuristisch auf einen Reifegrad. Ersatz, bis Backend
 * einen expliziten Wert liefert. Zentral hier, damit Children dumm bleiben.
 */
function inferReifegrad(p: PflichtMitStatus): Reifegrad {
  if (p.tier === null) return "entwurf";
  if (p.status === null) return "review";
  return "freigegeben";
}

// ─── Component ─────────────────────────────────────────────────────────────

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
  } = useAtlasPflichten();

  const { stats: reifeStats } = useAtlasReifeStats();
  // Redaktions-UI (Reifegrad-Tabs, Entwurfs-Toggle, Karten-Slugs/Badges) ist
  // Admin-Werkzeug — Endnutzer sehen Redaktionszustände nicht (ADR-0005, R16-UX).
  const { user } = useAuth();
  const isAdmin = Boolean(user?.is_admin);

  const [mounted, setMounted] = useState(false);
  const [showEntwurf, setShowEntwurf] = useState(false);
  const [pinned, setPinned] = useState<Set<string>>(new Set());
  const [view, setView] = useState<AtlasView>("grid");
  const [reifegradTab, setReifegradTab] = useState<ReifegradTab>("alle");
  const [nurMd, setNurMd] = useState(false);
  const [kategorieAktiv, setKategorieAktiv] = useState<Set<string>>(new Set());
  const [selectedId, setSelectedId] = useState<string | null>(null);

  // Rollen-Filter (Issue #261) + Status-Filter (?filter=klaerung) — State im URL-Query.
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const aktiveRollen: Set<RolleKey> = useMemo(
    () => parseRollenQuery(searchParams.get("rolle")),
    [searchParams],
  );

  // Status-Filter aus URL (z.B. Dashboard-Card "3 Pflichten brauchen Klärung"
  // linkt mit ?filter=klaerung). Kurzcode → echter Status-Enum-Wert.
  const aktiverStatusFilter: string | null = useMemo(() => {
    const f = searchParams.get("filter");
    if (!f) return null;
    if (f === "klaerung") return "klaerung-noetig";
    if (f === "erforderlich") return "erforderlich";
    if (f === "anlassbezogen") return "anlassbezogen";
    if (f === "in-arbeit") return "in-arbeit";
    return null;
  }, [searchParams]);

  const handleStatusFilterClear = useCallback(() => {
    const params = new URLSearchParams(searchParams.toString());
    params.delete("filter");
    const qs = params.toString();
    router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false });
  }, [router, pathname, searchParams]);

  const handleRollenChange = useCallback(
    (next: Set<RolleKey>) => {
      const params = new URLSearchParams(searchParams.toString());
      const serialized = serializeRollenQuery(next);
      if (serialized) params.set("rolle", serialized);
      else params.delete("rolle");
      const qs = params.toString();
      router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false });
    },
    [router, pathname, searchParams],
  );

  useEffect(() => {
    setMounted(true);
    setShowEntwurf(readBool(orgKey("show_entwurf"), false));
    setPinned(readStringSet(orgKey("pinned")));
    setView(readBool(orgKey("layout_list"), false) ? "list" : "grid");
    setNurMd(readBool(orgKey("nur_md"), false));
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

  const handleShowEntwurf = useCallback((next: boolean) => {
    setShowEntwurf(next);
    writeBool(orgKey("show_entwurf"), next);
  }, []);

  const handleViewChange = useCallback((next: AtlasView) => {
    setView(next);
    writeBool(orgKey("layout_list"), next === "list");
  }, []);

  const handleNurMdChange = useCallback((next: boolean) => {
    setNurMd(next);
    writeBool(orgKey("nur_md"), next);
  }, []);

  // Pflichten mit Reifegrad annotieren — once, zentral.
  const pflichtenMitReife = useMemo(() => {
    if (!pflichten) return [];
    return pflichten.map((p) => ({ pflicht: p, reifegrad: inferReifegrad(p) }));
  }, [pflichten]);

  // Kategorien aus den Pflichten extrahieren (mit Counts).
  const kategorien = useMemo(() => {
    if (!pflichten) return [];
    const map = new Map<string, number>();
    for (const p of pflichten) {
      map.set(p.kategorie, (map.get(p.kategorie) ?? 0) + 1);
    }
    return Array.from(map.entries())
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([name, count]) => ({
        name,
        count,
        active: kategorieAktiv.has(name),
      }));
  }, [pflichten, kategorieAktiv]);

  const toggleKategorie = useCallback((name: string) => {
    setKategorieAktiv((cur) => {
      const next = new Set(cur);
      if (next.has(name)) next.delete(name);
      else next.add(name);
      return next;
    });
  }, []);

  const resetAllFilters = useCallback(() => {
    setKategorieAktiv(new Set());
    setNurMd(false);
    writeBool(orgKey("nur_md"), false);
    handleRollenChange(new Set());
    setReifegradTab("alle");
  }, [handleRollenChange]);

  // Counts fuer die Reifegrad-Tabs — bevorzugt vom Backend (reifeStats),
  // sonst clientside aus pflichtenMitReife zaehlen.
  const tabCounts: Record<ReifegradTab, number> = useMemo(() => {
    if (reifeStats) {
      return {
        alle: reifeStats.alle,
        freigegeben: reifeStats.freigegeben,
        review: reifeStats.in_review,
        "tier-a": reifeStats.tier_a,
      };
    }
    const c: Record<ReifegradTab, number> = {
      alle: pflichtenMitReife.length,
      freigegeben: 0,
      review: 0,
      "tier-a": 0,
    };
    for (const { pflicht, reifegrad } of pflichtenMitReife) {
      if (reifegrad === "freigegeben") c.freigegeben++;
      if (reifegrad === "review") c.review++;
      if (pflicht.tier === "A") c["tier-a"]++;
    }
    return c;
  }, [reifeStats, pflichtenMitReife]);

  const entwurfCount = useMemo(() => {
    if (reifeStats) return reifeStats.entwurf;
    return pflichtenMitReife.filter((x) => x.reifegrad === "entwurf").length;
  }, [reifeStats, pflichtenMitReife]);

  // Status-Verteilung fuer die Top-Bar-Tiles. Inferenz-Vorschläge zählen zu
  // ihrer fachlichen Familie (vermutlich-erforderlich → erforderlich usw.),
  // damit Kacheln und Kartenliste dieselbe Welt zeigen (R15-2).
  const statusCounts = useMemo(() => {
    const acc = { erforderlich: 0, anlassbezogen: 0, klaerung: 0 };
    if (!pflichten) return acc;
    for (const p of pflichten) {
      const fam = statusFamilie(p.status);
      if (fam === "erforderlich") acc.erforderlich++;
      else if (fam === "anlassbezogen") acc.anlassbezogen++;
      else if (fam === "klaerung-noetig") acc.klaerung++;
    }
    return acc;
  }, [pflichten]);

  // Sichtbarkeitsfilter — kombiniert Tab, Entwurf-Toggle, Rolle, Kategorie,
  // MD-QPR, Pin.
  const sichtbar: PflichtMitStatus[] = useMemo(() => {
    return pflichtenMitReife
      .filter(({ pflicht, reifegrad }) => {
        // Pinned ist absolut: ignoriert Tab + Entwurf-Toggle (aber NICHT
        // Kategorie/Rolle/MD — der User hat diese Filter bewusst gesetzt).
        const isPinned = pinned.has(pflicht.id);

        if (!isPinned) {
          // Entwurf nur wenn Toggle aktiv
          if (reifegrad === "entwurf" && !showEntwurf) return false;

          // Reifegrad-Tab
          if (reifegradTab === "freigegeben" && reifegrad !== "freigegeben") return false;
          if (reifegradTab === "review" && reifegrad !== "review") return false;
          if (reifegradTab === "tier-a" && pflicht.tier !== "A") return false;
        }

        // Kategorie-Multi-Select (leer = alle erlaubt)
        if (kategorieAktiv.size > 0 && !kategorieAktiv.has(pflicht.kategorie)) {
          return false;
        }

        // Rollen-Filter
        if (!matchesRollenFilter(pflicht.verantwortlich, aktiveRollen)) return false;

        // Status-Filter aus URL (Dashboard-Cards linken hierher) — über die
        // Status-Familie, damit Inferenz-Vorschläge mitgefunden werden.
        if (aktiverStatusFilter && statusFamilie(pflicht.status) !== aktiverStatusFilter) return false;

        // MD-QPR-Filter — Heuristik bis Backend ein Feld liefert:
        // wir koennen es nicht streng filtern (kein md_qpr in
        // PflichtMitStatus). State wird trotzdem getoggelt + persistiert,
        // damit der Backend-Nachzug nur eine Zeile bedeutet.
        // (kein Filter-Effect bis Daten da sind)
        void nurMd;

        return true;
      })
      .map((x) => x.pflicht);
  }, [
    pflichtenMitReife,
    pinned,
    showEntwurf,
    reifegradTab,
    kategorieAktiv,
    aktiveRollen,
    aktiverStatusFilter,
    nurMd,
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

  // Lesbares Label fuer den aktiven Status-Filter (URL-getrieben).
  const aktiverStatusFilterLabel: string | null = useMemo(() => {
    switch (aktiverStatusFilter) {
      case "klaerung-noetig": return "Klärung nötig";
      case "erforderlich": return "Erforderlich";
      case "anlassbezogen": return "Anlassbezogen";
      case "in-arbeit": return "In Arbeit";
      default: return null;
    }
  }, [aktiverStatusFilter]);

  return (
    <div className="space-y-5">
      {/* Top-Bar: Titel + Score-Donut + Stat-Tiles */}
      <div data-tour="atlas-cockpit-tiles">
        <AtlasTopBar
          score={score}
          pflichtenGelten={pflichten?.length ?? 0}
          erforderlich={statusCounts.erforderlich}
          anlassbezogen={statusCounts.anlassbezogen}
          klaerungNoetig={statusCounts.klaerung}
          isLoading={isLoading}
        />
      </div>

      {/* Aktiver Status-Filter (z.B. Dashboard-Link "Klärung nötig") */}
      {aktiverStatusFilterLabel && (
        <div className="flex items-center justify-between gap-3 rounded-lg border border-amber-300 bg-amber-50 px-4 py-2.5 text-sm">
          <span className="text-amber-900">
            Gefiltert nach Status: <strong className="font-semibold">{aktiverStatusFilterLabel}</strong>
            {" "}— {sichtbar.length} Pflicht{sichtbar.length === 1 ? "" : "en"}.
          </span>
          <button
            type="button"
            onClick={handleStatusFilterClear}
            className="rounded border border-amber-400 bg-white px-3 py-1 text-xs font-medium text-amber-900 hover:bg-amber-100"
          >
            Filter entfernen
          </button>
        </div>
      )}

      {/* Ansicht-Bar (sticky) — Redaktions-Filter nur für Admins */}
      <section className="sticky top-0 z-10 -mx-2 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-petrol-100 bg-white px-4 py-3 shadow-sm">
        {isAdmin ? (
          <ReifegradFilterTabs
            active={reifegradTab}
            onChange={setReifegradTab}
            counts={tabCounts}
          />
        ) : (
          <span className="text-sm font-medium text-gray-600">
            {sichtbar.length} Pflichten in Ihrer Ansicht
          </span>
        )}
        <div className="flex flex-wrap items-center gap-4">
          {isAdmin && (
            <EntwurfToggle
              checked={mounted ? showEntwurf : false}
              count={entwurfCount}
              onChange={handleShowEntwurf}
            />
          )}
          <ViewSwitch view={view} onChange={handleViewChange} />
          <Button
            variant="secondary"
            size="sm"
            onClick={reload}
            disabled={isLoading}
          >
            Neu laden
          </Button>
        </div>
      </section>

      {loadError && <Alert tone="error">{loadError}</Alert>}

      {/* Grid + Sticky-Sidebar */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
        {/* Cards-Area */}
        <section aria-label="Pflichten-Liste">
          {isLoading && (
            <div className="flex items-center justify-center py-16 text-petrol-600">
              <Spinner size={28} />
            </div>
          )}

          {!isLoading && pflichten && sichtbar.length === 0 && (
            <EmptyState
              title="Keine Pflichten passen aktuell zum Filter"
              description="Setzen Sie die Filter zurück oder aktivieren Sie „Auch Entwurfs-Pflichten zeigen“."
            />
          )}

          {!isLoading && sichtbar.length > 0 && view === "grid" && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3">
              {sichtbar.map((p) => {
                const reifegrad = inferReifegrad(p);
                return (
                  <AtlasPflichtCard
                    key={p.id}
                    pflicht={p}
                    reifegrad={reifegrad}
                    templatesCount={0}
                    quelle={null}
                    code={null}
                    pinned={pinned.has(p.id)}
                    adminView={isAdmin}
                    onOpen={() => setSelectedId(p.id)}
                  />
                );
              })}
            </div>
          )}

          {!isLoading && sichtbar.length > 0 && view === "list" && (
            <div className="flex flex-col gap-2">
              {sichtbar.map((p) => (
                <PflichtCard
                  key={p.id}
                  pflicht={p}
                  pinned={pinned.has(p.id)}
                  onTogglePin={() => togglePin(p.id)}
                  onOpen={() => setSelectedId(p.id)}
                  variant="row"
                />
              ))}
            </div>
          )}
        </section>

        {/* Sticky Filter-Sidebar */}
        <StickyFilterSidebar
          aktiveRollen={aktiveRollen}
          onRollenChange={handleRollenChange}
          nurMd={nurMd}
          onNurMdChange={handleNurMdChange}
          kategorien={kategorien}
          onKategorieToggle={toggleKategorie}
          onResetAll={resetAllFilters}
          sichtbarCount={sichtbar.length}
        />
      </div>

      {selected && (
        <PflichtDetail
          pflicht={selected}
          onClose={() => setSelectedId(null)}
          onOverride={handleOverride}
          loadHistory={loadHistory}
          loadDetail={loadDetail}
          relevantIds={new Set((pflichten ?? []).map((p) => p.id))}
          onSwitchPflicht={(id) => {
            const target = pflichten?.find((p) => p.id === id);
            if (target) setSelectedId(id);
          }}
        />
      )}
    </div>
  );
}
