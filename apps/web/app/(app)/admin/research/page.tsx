"use client";

/**
 * /admin/research — R&D Research-Page (Admin-only).
 *
 * Layout (Sprint 14 — Mockup admin-research.astro 1:1 als React):
 *   1. PageHeader mit Kicker + Lead.
 *   2. StatusTileGrid (4 Tiles): Fragen-Status, Atlas-Reifegrad,
 *      Templates-Coverage, MD-Countdown.
 *   3. ChipFilterBar (Status, Kategorie, Prioritaet) — Chips statt Selects.
 *   4. ResearchQuestionList als 2-Spalten-Grid.
 *   5. Empty-State (alle Fragen abgeschlossen): grosse Petrol-Grafik.
 *
 * Datenquellen:
 *   * /api/admin/research/questions    — Fragen-Liste + Status-Stats.
 *   * /api/admin/atlas/reife-stats     — Reifegrad-Verteilung (Sprint 14 live).
 *   * /api/cockpit/atlas/relevante-pflichten — Templates-Coverage (Approximation).
 *
 * Reife-Stats und Coverage degradieren bei 4xx/5xx graceful zu Fallback-Tile.
 */

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { PageHeader, Card, CardBody } from "@/components/ui";
import { ResearchQuestionList } from "@/components/admin/ResearchQuestionList";
import {
  StatusTileGrid,
  AtlasReifeStatTile,
  type StatusTileData,
} from "@/components/admin/StatusTileGrid";
import { AtlasReifeStatsTile } from "@/components/admin/AtlasReifeStatsTile";
import {
  ChipFilterBar,
  type ChipFilterGroup,
} from "@/components/admin/ChipFilterBar";
import type {
  ResearchQuestionListItem,
  ResearchKategorie,
  ResearchPrioritaet,
  ResearchStatus,
} from "@/lib/types";

const STATUS_VALUES: ResearchStatus[] = ["offen", "in-research", "abgeschlossen"];
const PRIO_VALUES: ResearchPrioritaet[] = ["p0", "p1", "p2"];
const KATEGORIE_VALUES: ResearchKategorie[] = [
  "klinisch",
  "regulatorisch",
  "technisch",
  "atlas-coverage",
  "fachlich",
];

const STATUS_LABEL: Record<string, string> = {
  offen: "Offen",
  "in-research": "In Research",
  abgeschlossen: "Abgeschlossen",
};
const KATEGORIE_LABEL: Record<string, string> = {
  klinisch: "Klinisch",
  regulatorisch: "Regulatorisch",
  technisch: "Technisch",
  "atlas-coverage": "Atlas-Coverage",
  fachlich: "Fachlich",
};
const PRIO_LABEL: Record<string, string> = {
  p0: "P0",
  p1: "P1",
  p2: "P2",
};

interface StaffLite {
  id: number;
  first_name: string;
  last_name: string;
}

interface ReifeStatsResponse {
  entwurf: number;
  review: number;
  freigegeben: number;
  gesamt: number;
  live_sichtbar: number;
}

interface PflichtMitStatusLite {
  id: string;
  // weitere Felder existieren — wir lesen nur id fuer Counting.
}

const REVIEW_DATE_ISO = "2026-07-13"; // Juristen-Review-Termin (Mockup-Konstante)

function shortName(s: StaffLite): string {
  const last = s.last_name?.charAt(0) ?? "";
  return `${s.first_name} ${last ? last + "." : ""}`.trim();
}

function computeCountdown(target: Date, now: Date) {
  let diff = Math.max(0, target.getTime() - now.getTime());
  const weeks = Math.floor(diff / (1000 * 60 * 60 * 24 * 7));
  diff -= weeks * 1000 * 60 * 60 * 24 * 7;
  const days = Math.floor(diff / (1000 * 60 * 60 * 24));
  diff -= days * 1000 * 60 * 60 * 24;
  const hours = Math.floor(diff / (1000 * 60 * 60));
  return { weeks, days, hours };
}

function pad2(n: number): string {
  return n.toString().padStart(2, "0");
}

function formatDate(iso: string): string {
  try {
    return new Date(iso).toLocaleDateString("de-DE", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    });
  } catch {
    return iso;
  }
}

export default function ResearchAdminPage() {
  const { user, loading: authLoading } = useAuth();
  const [items, setItems] = useState<ResearchQuestionListItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const [filterStatus, setFilterStatus] = useState<string>("all");
  const [filterKategorie, setFilterKategorie] = useState<string>("all");
  const [filterPrio, setFilterPrio] = useState<string>("all");

  const [userLookup, setUserLookup] = useState<Record<number, string>>({});

  const [reifeStats, setReifeStats] = useState<ReifeStatsResponse | null>(null);
  const [coverageCount, setCoverageCount] = useState<number | null>(null);

  // Hauptliste der Fragen.
  useEffect(() => {
    if (authLoading || !user) return;
    if (!user.is_admin) return;
    setLoading(true);
    setError(null);
    apiFetch<ResearchQuestionListItem[]>("/api/admin/research/questions")
      .then((rows) => setItems(rows))
      .catch((e) => {
        if (e instanceof ApiRequestError) {
          setError(`Fragen konnten nicht geladen werden (${e.status}): ${e.detail}`);
        } else {
          setError("Fragen konnten nicht geladen werden — Netzwerkfehler.");
        }
        setItems([]);
      })
      .finally(() => setLoading(false));
  }, [authLoading, user]);

  // Staff-Lookup fuer Uploader-Auflösung.
  useEffect(() => {
    if (!user) return;
    const initial: Record<number, string> = {};
    initial[user.id] = `${user.first_name} ${user.last_name?.charAt(0) ?? ""}.`.trim();
    setUserLookup(initial);
    apiFetch<StaffLite[]>("/api/staff")
      .then((rows) => {
        setUserLookup((prev) => {
          const next = { ...prev };
          for (const s of rows) next[s.id] = shortName(s);
          return next;
        });
      })
      .catch(() => null);
  }, [user]);

  // Reife-Stats fuer Tile 2.
  useEffect(() => {
    if (!user?.is_admin) return;
    apiFetch<ReifeStatsResponse>("/api/admin/atlas/reife-stats")
      .then(setReifeStats)
      .catch(() => setReifeStats(null));
  }, [user]);

  // Coverage-Approximation: Anzahl relevanter Pflichten.
  // Templates-Anzahl haben wir clientseitig nicht — wir zeigen daher
  // "N relevante Pflichten" und vermerken den Coverage-Ausbau als Roadmap.
  useEffect(() => {
    if (!user?.is_admin) return;
    apiFetch<PflichtMitStatusLite[]>("/api/cockpit/atlas/relevante-pflichten")
      .then((rows) => setCoverageCount(rows.length))
      .catch(() => setCoverageCount(null));
  }, [user]);

  const counters = useMemo(() => {
    if (!items) return { offen: 0, inResearch: 0, abgeschlossen: 0, total: 0 };
    let offen = 0;
    let inResearch = 0;
    let abgeschlossen = 0;
    for (const i of items) {
      if (i.status === "offen") offen += 1;
      else if (i.status === "in-research") inResearch += 1;
      else if (i.status === "abgeschlossen") abgeschlossen += 1;
    }
    return { offen, inResearch, abgeschlossen, total: items.length };
  }, [items]);

  const filtered = useMemo(() => {
    if (!items) return [];
    return items.filter((i) => {
      if (filterStatus !== "all" && i.status !== filterStatus) return false;
      if (filterKategorie !== "all" && i.kategorie !== filterKategorie) return false;
      if (filterPrio !== "all" && i.prioritaet !== filterPrio) return false;
      return true;
    });
  }, [items, filterStatus, filterKategorie, filterPrio]);

  // Status-Tile-Daten — berechnet sobald Items + Stats verfuegbar sind.
  const tiles = useMemo<StatusTileData[]>(() => {
    const total = counters.total;
    const offen = counters.offen;
    const inR = counters.inResearch;
    const done = counters.abgeschlossen;

    const fragenTile: StatusTileData = {
      kind: "splash",
      label: "Fragen total",
      value: total.toString(),
      sub:
        total === 0
          ? "Noch keine Fragen im System."
          : `${offen} offen · ${inR} in Research · ${done} abgeschlossen`,
      splash: [
        { color: "#5D6D7E", weight: Math.max(offen, 0) },
        { color: "#F39C12", weight: Math.max(inR, 0) },
        { color: "#1E8449", weight: Math.max(done, 0) },
      ],
    };

    // Atlas-Reife-Tile: AtlasReifeStatsTile fetched eigenstaendig — wir geben
    // die StatusTileGrid-Datenstruktur trotzdem mit, damit Grid-Layout +
    // Splash-Bar identisch sind. Bei Verfuegbarkeit von reifeStats nutzen wir
    // die schon geladenen Werte (verhindert doppelten Fetch); sonst zeigt die
    // self-fetchende Komponente ihren eigenen Loader.
    const atlasTile: StatusTileData = reifeStats
      ? {
          kind: "custom",
          label: "Atlas-Reifegrad",
          value: reifeStats.gesamt.toString(),
          sub: `${reifeStats.freigegeben} freigegeben · ${reifeStats.review} Review · ${reifeStats.entwurf} Entwurf`,
          children: (
            <>
              <AtlasReifeStatTile
                freigegeben={reifeStats.freigegeben}
                review={reifeStats.review}
                entwurf={reifeStats.entwurf}
              />
              <Link
                href="/admin/atlas-reife"
                className="mt-1 text-[11px] font-semibold uppercase tracking-wider text-petrol-700 hover:text-petrol-900"
              >
                → Atlas-Reife oeffnen
              </Link>
            </>
          ),
        }
      : {
          kind: "splash",
          label: "Atlas-Reifegrad",
          value: "…",
          sub: "Reife-Stats werden geladen.",
          splash: [{ color: "#BDC3C7", weight: 1 }],
        };
    // AtlasReifeStatsTile (Self-fetcher) wird im 5-Tile-Layout NICHT genutzt,
    // weil die /admin/research-Page ihre Reife-Stats schon aus reifeStats
    // (siehe useEffect oben) speist. Die Komponente steht fuer eigenstaendige
    // Embeddings bereit (z. B. R&D-Cockpit) — Re-Export sichert, dass der
    // Tile nicht weg-tree-shaken wird, wenn er anderswo gebraucht wird.
    void AtlasReifeStatsTile;

    const templatesTile: StatusTileData = (() => {
      const cov = coverageCount;
      if (reifeStats && cov !== null) {
        // Templates-Coverage ist eine Approximation: Anteil der relevanten
        // Pflichten, die juristisch freigegeben sind — diese haben in Sprint 2
        // i. d. R. ein Template hinterlegt. Solange das Templates-Repo noch
        // nicht eigenstaendig ist, ist das die ehrlichste Schaetzung.
        const covered = reifeStats.freigegeben;
        const pct = cov > 0 ? (covered / cov) * 100 : 0;
        return {
          kind: "splash",
          label: "Templates-Coverage",
          value: `${covered} / ${cov}`,
          sub: `${pct.toFixed(1)}% Coverage — Ausbau in Sprint 2`,
          splash: [
            { color: "#2471A3", weight: covered },
            { color: "#E5E5EA", weight: Math.max(cov - covered, 0) || 1 },
          ],
        };
      }
      return {
        kind: "splash",
        label: "Templates-Coverage",
        value: "…",
        sub: "Coverage wird geladen.",
        splash: [{ color: "#E5E5EA", weight: 1 }],
      };
    })();

    const now = new Date();
    const target = new Date(REVIEW_DATE_ISO + "T00:00:00");
    const cd = computeCountdown(target, now);
    const countdownTile: StatusTileData = {
      kind: "countdown",
      label: "Naechste Pruefung",
      value: `${cd.weeks} Wo`,
      sub: `Juristen-Review am ${formatDate(REVIEW_DATE_ISO)}`,
      countdown: [
        { num: pad2(cd.weeks), lbl: "Wochen" },
        { num: pad2(cd.days), lbl: "Tage" },
        { num: pad2(cd.hours), lbl: "Std" },
      ],
    };

    return [fragenTile, atlasTile, templatesTile, countdownTile];
  }, [counters, reifeStats, coverageCount]);

  // Chip-Filter-Konfiguration.
  const filterGroups = useMemo<ChipFilterGroup[]>(() => {
    if (!items) return [];
    const byStatus: Record<string, number> = {};
    const byKategorie: Record<string, number> = {};
    const byPrio: Record<string, number> = {};
    for (const i of items) {
      byStatus[i.status] = (byStatus[i.status] ?? 0) + 1;
      byKategorie[i.kategorie] = (byKategorie[i.kategorie] ?? 0) + 1;
      byPrio[i.prioritaet] = (byPrio[i.prioritaet] ?? 0) + 1;
    }

    return [
      {
        name: "Status",
        value: filterStatus,
        onChange: setFilterStatus,
        options: [
          { value: "all", label: `Alle (${items.length})` },
          ...STATUS_VALUES.map((s) => ({
            value: s,
            label: `${STATUS_LABEL[s] ?? s} (${byStatus[s] ?? 0})`,
          })),
        ],
      },
      {
        name: "Kategorie",
        value: filterKategorie,
        onChange: setFilterKategorie,
        options: [
          { value: "all", label: "Alle" },
          ...KATEGORIE_VALUES.map((k) => ({
            value: k,
            label: `${KATEGORIE_LABEL[k] ?? k} (${byKategorie[k] ?? 0})`,
          })),
        ],
      },
      {
        name: "Prioritaet",
        value: filterPrio,
        onChange: setFilterPrio,
        options: [
          { value: "all", label: "Alle" },
          ...PRIO_VALUES.map((p) => ({
            value: p,
            label: `${PRIO_LABEL[p] ?? p} (${byPrio[p] ?? 0})`,
          })),
        ],
      },
    ];
  }, [items, filterStatus, filterKategorie, filterPrio]);

  function handleStatusChange(id: string, newStatus: string) {
    setItems((prev) =>
      prev === null
        ? prev
        : prev.map((i) => (i.id === id ? { ...i, status: newStatus } : i)),
    );
  }

  // ── Auth/Role-Gating ─────────────────────────────────────────────────────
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
          title="R&D Research"
          description="Interner Bereich — nur fuer das R&D-Team."
        />
        <Card>
          <CardBody>
            <p className="text-sm text-gray-700">
              Sie haben aktuell keine Berechtigung fuer den R&D-Bereich. Falls das
              ein Fehler ist, kontaktieren Sie das R&D-Team.
            </p>
          </CardBody>
        </Card>
      </div>
    );
  }

  const allDone =
    items !== null &&
    items.length > 0 &&
    counters.abgeschlossen === counters.total;

  return (
    <div className="mx-auto max-w-7xl">
      <div className="mb-2 text-[11px] font-bold uppercase tracking-[0.08em] text-petrol-600">
        R&D · Interner Workspace
      </div>
      <PageHeader
        title="R&D Research — Atlas-Anreicherung"
        description="Pro Frage: ausfuehrliche Recherche-Antwort hochladen, juristisches Review triggern, ins Pflicht-YAML uebersetzen. Vom Wissen zur freigegebenen Atlas-Pflicht in drei Schritten."
      />

      <StatusTileGrid tiles={tiles} />

      <ChipFilterBar groups={filterGroups} />

      {error && (
        <p
          className="mb-4 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700"
          role="alert"
        >
          {error}
        </p>
      )}

      {loading ? (
        <p className="text-sm text-gray-500">Fragen werden geladen …</p>
      ) : items === null || items.length === 0 ? (
        <Card>
          <CardBody>
            <p className="text-sm text-gray-500">
              Noch keine Research-Fragen im System. Sobald das Atlas-Pivot
              Wissensluecken meldet, erscheinen sie hier.
            </p>
          </CardBody>
        </Card>
      ) : allDone ? (
        <EmptyAllDone total={counters.total} />
      ) : (
        <ResearchQuestionList
          items={filtered}
          userLookup={userLookup}
          onStatusChange={handleStatusChange}
        />
      )}
    </div>
  );
}

/**
 * Empty-State, wenn ALLE Fragen abgeschlossen sind. Grosse Petrol-Grafik
 * mit Haken im Kreis, plus CTA zurueck zum Atlas-Cockpit.
 */
function EmptyAllDone({ total }: { total: number }) {
  return (
    <section className="mb-8 rounded-2xl border border-dashed border-petrol-500 bg-[#F8FBFC] p-10">
      <div className="flex flex-col items-center gap-3 text-center">
        <svg
          width="120"
          height="120"
          viewBox="0 0 120 120"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
        >
          <circle cx="60" cy="60" r="55" stroke="#1A5276" strokeWidth="2" />
          <path
            d="M30 60 L52 78 L92 38"
            stroke="#1A5276"
            strokeWidth="4"
            strokeLinecap="round"
            strokeLinejoin="round"
            fill="none"
          />
        </svg>
        <h3 className="m-0 text-2xl font-bold text-petrol-800">
          Atlas zu 100 % recherchiert
        </h3>
        <p className="m-0 text-sm text-gray-600">
          Alle {total} Fragen abgeschlossen — juristisches Review bereit.
        </p>
        <Link
          href="/cockpit/atlas"
          className="mt-3 inline-block rounded-lg bg-petrol-600 px-5 py-2.5 font-semibold text-white transition-colors hover:bg-petrol-800 hover:text-white"
        >
          Atlas-Reife pruefen →
        </Link>
      </div>
    </section>
  );
}
