"use client";

/**
 * DashboardClient — persoenliches Cockpit-Dashboard
 * (Live-Implementation von /mockups/dashboard).
 *
 * Layout (1:1 aus Astro-Mockup portiert):
 *   1) Greeting (Hallo + Datum + Org-Badge)
 *   2) Hero: HeroScore (Donut) links · HeroPlant (GrowthPlant) rechts
 *   3) QuickActions: Express · Chat · Snapshot
 *   4) HeuteActions: aggregierte To-Dos aus Delegationen + Klaerung-Pflichten
 *   5) 3-Spalten: MappeStatus | ActivityFeed | AtlasUpdatesCard
 *   6) ScoreCompare: Branchen-Median-Vergleich
 *   7) AutoPilotStrip: 4 Status-Tiles
 *   8) RndWidget (nur user.is_admin)
 *
 * Daten:
 *   - useAtlasPflichten()  → Pflichten + Score (relevante / bewertbar / erfuellt)
 *   - apiFetch /api/delegations?status=offen → Heute-Liste
 *   - useAuth().user → Greeting + R&D-Gate
 */

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { MappeCoverage } from "@/lib/types";
import { useAuth } from "@/lib/auth-context";
import { useAtlasPflichten } from "@/hooks/useAtlasPflichten";
import { Alert, Spinner } from "@/components/ui";
import { HeroScore } from "./HeroScore";
import { HeroPlant } from "./HeroPlant";
import { QuickActions } from "./QuickActions";
import { HeuteActions, type HeuteItem } from "./HeuteActions";
import { MappeStatus } from "./MappeStatus";
import { ActivityFeed } from "./ActivityFeed";
import { dedupeFaelligkeiten } from "@/lib/faelligkeit";
import { AtlasUpdatesCard } from "./AtlasUpdatesCard";
import { AutoPilotStrip } from "./AutoPilotStrip";
import { RndWidget } from "./RndWidget";
import { ReadinessCard } from "./ReadinessCard";
import { FirstRunCard } from "./FirstRunCard";
import { CountdownPill } from "./CountdownPill";

// ─── Lokale Typen ────────────────────────────────────────────────────────────

interface Delegation {
  id: number;
  pflicht_id: string;
  mitarbeiter_id: number;
  mitarbeiter_name: string;
  status: "offen" | "hochgeladen" | "bestaetigt";
  erstellt_am: string;
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

function formatGreetingDate(d: Date): string {
  return new Intl.DateTimeFormat("de-DE", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(d);
}

function greetingByHour(hour: number): string {
  if (hour < 11) return "Guten Morgen";
  if (hour < 18) return "Hallo";
  return "Guten Abend";
}

function daysSince(iso: string): number {
  try {
    const diff = Date.now() - new Date(iso).getTime();
    return Math.floor(diff / (1000 * 60 * 60 * 24));
  } catch {
    return 0;
  }
}

// ─── Component ───────────────────────────────────────────────────────────────

export function DashboardClient() {
  const { user, loading: authLoading } = useAuth();
  const { pflichten, score, scoreError, isLoading: pflichtenLoading, loadError } = useAtlasPflichten();
  const [delegationenOffen, setDelegationenOffen] = useState<Delegation[]>([]);
  const [delegationenLoaded, setDelegationenLoaded] = useState(false);
  const [coverage, setCoverage] = useState<MappeCoverage | null>(null);
  const [faelligkeiten, setFaelligkeiten] = useState<
    { pflicht_id: string; titel: string; faellig_am: string; mahn_typ: string }[]
  >([]);
  const [wbAlerts, setWbAlerts] = useState<
    { mitarbeiter_name: string; weiterbildungs_typ: string; gueltig_bis: string; tage_verbleibend: number }[]
  >([]);

  // Delegationen separat laden (kein eigener Hook im Repo).
  useEffect(() => {
    if (authLoading || !user) return;
    apiFetch<Delegation[]>("/api/delegations?status=offen")
      .then((rows) => {
        setDelegationenOffen(rows);
        setDelegationenLoaded(true);
      })
      .catch((e) => {
        // Nicht-blockierend: 401/404 = einfach leerer Heute-Block.
        if (e instanceof ApiRequestError) {
          setDelegationenLoaded(true);
        }
      });
  }, [authLoading, user]);

  // Mappen-Coverage + Fälligkeiten + Weiterbildungs-Abläufe — alle
  // nicht-blockierend: ein 404/Fehler lässt nur den jeweiligen Block leer.
  useEffect(() => {
    if (authLoading || !user) return;
    apiFetch<MappeCoverage>("/api/mappe/coverage")
      .then(setCoverage)
      .catch(() => setCoverage(null));
    apiFetch<{ pflicht_id: string; titel: string; faellig_am: string; mahn_typ: string }[]>(
      "/api/cockpit/atlas/calendar?horizon_days=30",
    )
      .then((rows) => setFaelligkeiten(Array.isArray(rows) ? rows : []))
      .catch(() => setFaelligkeiten([]));
    apiFetch<
      { mitarbeiter_name: string; weiterbildungs_typ: string; gueltig_bis: string; tage_verbleibend: number }[]
    >("/api/weiterbildungen/alerts")
      .then((rows) => setWbAlerts(Array.isArray(rows) ? rows : []))
      .catch(() => setWbAlerts([]));
  }, [authLoading, user]);

  // ─── Inferenz-Stats aus pflichten ableiten ─────────────────────────────
  const stats = useMemo(() => {
    if (!pflichten) return { matched: 0, anlass: 0, klaerung: 0, erforderlich: 0, klaerungIds: [] as string[] };
    let matched = 0,
      anlass = 0,
      klaerung = 0,
      erforderlich = 0;
    const klaerungIds: string[] = [];
    for (const p of pflichten) {
      if (p.status_quelle === "inferenz" || p.status_quelle === "manuell") matched++;
      if (p.status === "anlassbezogen") anlass++;
      if (p.status === "klaerung-noetig") {
        klaerung++;
        klaerungIds.push(p.id);
      }
      if (p.status === "erforderlich" || p.status === "erfuellt") erforderlich++;
    }
    return { matched, anlass, klaerung, erforderlich, klaerungIds };
  }, [pflichten]);

  // ─── Heute-Items aggregieren ───────────────────────────────────────────
  const heuteItems = useMemo<HeuteItem[]>(() => {
    const items: HeuteItem[] = [];

    if (stats.klaerung > 0) {
      items.push({
        id: "klaerung",
        icon: "🟡",
        title: `${stats.klaerung} Pflicht${stats.klaerung === 1 ? "" : "en"} brauch${stats.klaerung === 1 ? "t" : "en"} Klärung`,
        subtitle: "Inferenz konnte den Status nicht eindeutig bestimmen",
        cta: "Jetzt entscheiden",
        href: "/cockpit/atlas?filter=klaerung",
        tone: "amber",
      });
    }

    if (delegationenOffen.length > 0) {
      const list = delegationenOffen
        .slice(0, 2)
        .map((d) => `${d.mitarbeiter_name} seit ${daysSince(d.erstellt_am)}d`)
        .join(" · ");
      items.push({
        id: "delegationen",
        icon: "📨",
        title: `${delegationenOffen.length} Delegation${delegationenOffen.length === 1 ? "" : "en"} warten auf MA-Upload`,
        subtitle: list || "Mitarbeitende erinnern",
        cta: "Erinnern",
        href: "/cockpit/atlas?tab=delegationen",
        tone: "blue",
      });
    }

    // Snapshot-Reminder — wenn Score > 50 % und Pflichten geladen
    if (score && score.score_prozent != null && score.score_prozent >= 50) {
      items.push({
        id: "snapshot",
        icon: "📸",
        title: "Snapshot empfohlen",
        subtitle: "Aktueller Stand der Prüfungsmappe sichern",
        cta: "Snapshot erstellen",
        href: "/cockpit/mappe",
        tone: "petrol",
      });
    }

    // Nächste Pflicht-Fälligkeiten (Kalender, 30-Tage-Horizont) — max. 2.
    // Dedupliziert + echte Fälligkeit: der Kalender liefert je Pflicht
    // mehrere Mahnstufen mit dem Mahn-Datum in faellig_am (R16-UX).
    for (const f of dedupeFaelligkeiten(faelligkeiten).slice(0, 2)) {
      items.push({
        id: `faellig-${f.pflicht_id}`,
        icon: "📅",
        title: f.titel,
        subtitle: `Fällig am ${new Date(f.faellig_echt).toLocaleDateString("de-DE")}`,
        cta: "Ansehen",
        href: `/cockpit/atlas?pflicht=${encodeURIComponent(f.pflicht_id)}`,
        tone: f.tage_rest <= 7 ? "amber" : "petrol",
      });
    }

    // Ablaufende Weiterbildungs-Nachweise — max. 2.
    for (const w of wbAlerts.slice(0, 2)) {
      items.push({
        id: `wb-${w.mitarbeiter_name}-${w.gueltig_bis}`,
        icon: "🎓",
        title: `${w.mitarbeiter_name}: ${w.weiterbildungs_typ}-Nachweis ${
          w.tage_verbleibend < 0 ? "abgelaufen" : `läuft in ${w.tage_verbleibend} Tagen ab`
        }`,
        subtitle: `Gültig bis ${new Date(w.gueltig_bis).toLocaleDateString("de-DE")}`,
        cta: "Auffrischen",
        href: "/mitarbeiter",
        tone: w.tage_verbleibend < 7 ? "amber" : "petrol",
      });
    }

    return items.slice(0, 5);
  }, [stats, delegationenOffen, score, faelligkeiten, wbAlerts]);

  // ─── Loading-Gate ──────────────────────────────────────────────────────
  if (authLoading || pflichtenLoading) {
    return (
      <div className="flex items-center justify-center h-64 text-petrol-600">
        <Spinner size={32} />
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="max-w-7xl mx-auto p-6">
        <Alert tone="error">{loadError}</Alert>
      </div>
    );
  }

  const firstName = user?.first_name ?? "";
  const orgInitial = firstName.charAt(0).toUpperCase() || "?";
  const now = new Date();
  const greeting = greetingByHour(now.getHours());
  const scorePct = score?.score_prozent ?? null;

  // Mappen-Fortschritt: Anteil erfuellter Pflichten (analog zum Atlas-Score)
  const mappePct = scorePct ?? 0;

  return (
    <div className="max-w-7xl mx-auto px-6 py-6 flex flex-col gap-7">
      {/* ── Greeting ────────────────────────────────────────────────── */}
      <header className="flex items-center justify-between gap-4 pb-2">
        <div>
          <h1 className="text-3xl md:text-4xl font-bold text-petrol-900 leading-tight tracking-tight m-0">
            {greeting}, {firstName || "willkommen"}.
          </h1>
          <p className="text-sm text-gray-600 mt-1 m-0">
            Heute ist {formatGreetingDate(now)}.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <CountdownPill />
          <span className="hidden sm:inline-flex bg-petrol-50 border border-petrol-200 text-petrol-700 px-3 py-1.5 rounded-full text-xs font-semibold">
            Org #{user?.org_id ?? "—"}
          </span>
          <span className="w-10 h-10 rounded-full bg-petrol-700 text-white grid place-items-center font-bold">
            {orgInitial}
          </span>
        </div>
      </header>

      {/* ── Hero-Grid: Score + Plant ────────────────────────────────── */}
      <section className="grid grid-cols-1 lg:grid-cols-[1fr_1.4fr] gap-5">
        <HeroScore
          score={score}
          scoreError={scoreError}
          matched={stats.matched}
          anlass={stats.anlass}
          klaerung={stats.klaerung}
        />
        <HeroPlant
          pct={scorePct}
          subtitle={
            scorePct != null && scorePct < 100
              ? "waechst mit Ihrem Bearbeitungsstand"
              : undefined
          }
        />
      </section>

      {/* ── Erste Schritte (nur solange Profil leer) ────────────────── */}
      <FirstRunCard matched={stats.matched} />

      {/* ── Quick-Actions ───────────────────────────────────────────── */}
      <QuickActions />

      {/* ── Heute ───────────────────────────────────────────────────── */}
      <HeuteActions items={heuteItems} />

      {/* ── 3-Spalten: Mappe / Readiness / Updates ──────────────────── */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <MappeStatus
          pct={Math.round(coverage?.overall.coverage_percent ?? mappePct)}
          erfuellt={coverage?.overall.slots_fulfilled ?? score?.erfuellte_pflichten ?? 0}
          total={coverage?.overall.slots_required ?? score?.bewertbare_pflichten ?? 0}
          snapshots={0}
        />
        <ReadinessCard />
        <AtlasUpdatesCard />
      </section>

      {/* ── Aktivität in voller Breite ───────────────────────────────── */}
      <ActivityFeed />

      {/* ── Score-Compare ───────────────────────────────────────────────
          Nur mit ECHTEM Branchen-Median (anonymisierte Aggregation) — der
          Mock-Orientierungswert flog raus (R15: Fake-Daten kosten Vertrauen;
          Nicht-bauen-Liste: kein Benchmark vor ausreichender Datenbasis). */}
      {score &&
        score.score_prozent != null &&
        score.branchen_median_quelle !== "mock" && <ScoreCompare score={score} />}

      {/* ── Auto-Pilot ──────────────────────────────────────────────── */}
      <AutoPilotStrip />

      {/* ── R&D (Admin-only) ────────────────────────────────────────── */}
      {user?.is_admin && <RndWidget />}

      {/* Fallback-Hinweis wenn Delegationen-API leer ohne Daten */}
      {delegationenLoaded && stats.klaerung === 0 && delegationenOffen.length === 0 && (
        <p className="text-xs text-gray-400 text-center">
          Tipp: Mehr Aktionen erscheinen hier, sobald Ihr Profil vollständig ist.{" "}
          <Link href="/cockpit/atlas" className="underline hover:text-petrol-700">
            Zum Cockpit
          </Link>
        </p>
      )}
    </div>
  );
}

// ─── Score-Compare (inline, weil eng an HeroScore-Daten gebunden) ────────────

function ScoreCompare({ score }: { score: { score_prozent: number | null; branchen_median: number; vergleich: string; branchen_median_quelle: string } }) {
  const pct = score.score_prozent ?? 0;
  const median = score.branchen_median;
  const diff = pct - median;

  return (
    <section className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
      <div className="flex items-baseline justify-between mb-4 gap-4">
        <h2 className="text-xl font-bold text-petrol-900 m-0">Branchen-Vergleich</h2>
        <span className="text-xs text-gray-400">anonymisierte Aggregation</span>
      </div>
      <div className="space-y-3">
        <CompareRow label="Ihr Score" pct={pct} variant="you" />
        <CompareRow label="Branchen-Median" pct={median} variant="median" />
      </div>
      <p className="mt-3 p-3 px-3.5 bg-green-50 border-l-[3px] border-green-500 rounded text-sm text-gray-700 m-0">
        {diff > 0 ? (
          <>
            <strong className="text-green-600">Sie liegen {diff} Prozentpunkte besser</strong> als
            der Median vergleichbarer Pflegedienste.
          </>
        ) : diff < 0 ? (
          <>
            <strong className="text-amber-600">Noch {-diff} Prozentpunkte bis zum Median</strong> —
            jede erfüllte Pflicht zählt.
          </>
        ) : (
          <strong>Sie liegen genau auf dem Branchen-Median.</strong>
        )}
      </p>
    </section>
  );
}

function CompareRow({ label, pct, variant }: { label: string; pct: number; variant: "you" | "median" }) {
  return (
    <div className="grid grid-cols-[140px_1fr] gap-3 items-center">
      <div className="text-sm font-semibold text-gray-700">{label}</div>
      <div className="relative h-7 bg-gray-100 rounded overflow-hidden">
        <div
          className={`h-full flex items-center justify-end pr-2.5 rounded transition-[width] duration-1000 ease-out ${
            variant === "you"
              ? "bg-gradient-to-r from-cta to-green-500"
              : "bg-gray-300"
          }`}
          style={{ width: `${Math.max(pct, 4)}%` }}
        >
          <span className={`text-xs font-bold ${variant === "you" ? "text-white" : "text-gray-700"}`}>
            {pct}%
          </span>
        </div>
      </div>
    </div>
  );
}
