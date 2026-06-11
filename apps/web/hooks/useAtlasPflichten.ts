/**
 * Hook für das Pflichten-Cockpit (Issues #257 + #253 + #254 + #259 + #262).
 *
 * - usePflichten()  lädt GET /api/cockpit/atlas/relevante-pflichten
 * - override()      POST /api/cockpit/atlas/status (User-Override)
 * - loadHistory()   GET /api/cockpit/atlas/status/{id}/history
 * - score           parallel zu Pflichten geladener Compliance-Score (#262)
 *
 * Der Hook hält die Liste lokal, override() updated die betroffene Zeile
 * in-place (kein Vollreload) — schnelle UI-Reaktion. Nach einem Override
 * wird der Score automatisch neu geladen (Status-Verteilung hat sich
 * verändert) — sonst zeigt das Benchmark-Widget veraltete Werte.
 */
"use client";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";

export type PflichtTier = "A" | "B" | "C" | null;

export type PflichtStatus =
  | "erforderlich"
  | "erfuellt"
  | "nicht-erforderlich"
  | "anlassbezogen"
  | "klaerung-noetig"
  | "in-arbeit";

/**
 * Was die API als Status LIEFERN kann: zusätzlich zu den 6 Override-Werten
 * schreibt die Inferenz Vorschlags-Werte (StatusVorschlag im Backend).
 * `(string & {})` hält den Type offen für künftige Backend-Werte — die UI
 * rendert Unbekanntes neutral statt zu crashen (R15-2 P0).
 */
export type PflichtStatusRead =
  | PflichtStatus
  | "vermutlich-erforderlich"
  | "anlassbezogen-spaeter"
  | (string & {});

const OVERRIDE_STATUS_VALUES: readonly PflichtStatus[] = [
  "erforderlich",
  "erfuellt",
  "nicht-erforderlich",
  "anlassbezogen",
  "klaerung-noetig",
  "in-arbeit",
];

/**
 * Mappt einen gelesenen Status auf den nächstliegenden Override-Wert
 * (Inferenz-Vorschläge → ihre Familie; Unbekanntes → "erforderlich").
 * Nötig, weil POST /status nur die 6 Override-Werte akzeptiert.
 */
export function toOverrideStatus(status: PflichtStatusRead | null): PflichtStatus {
  if (status === "vermutlich-erforderlich") return "erforderlich";
  if (status === "anlassbezogen-spaeter") return "anlassbezogen";
  if (status && (OVERRIDE_STATUS_VALUES as readonly string[]).includes(status)) {
    return status as PflichtStatus;
  }
  return "erforderlich";
}

/** Spiegelt PflichtMitStatus aus apps/backend/app/schemas/cockpit_atlas.py. */
export interface PflichtMitStatus {
  id: string;
  titel: string;
  kategorie: string;
  status: PflichtStatusRead | null;
  status_quelle:
    | "inferenz"
    | "manuell"
    | "dokument-import"
    | "ki-dialog"
    | "default"
    | null;
  naechste_pruefung: string | null;
  profil_unvollstaendig: boolean;
  tier: PflichtTier;
  inferenz_begruendung: string | null;
  /**
   * Verantwortliche Rollen (Issue #261) — z.B. ['inhaber','pdl','qmb'].
   * Spiegelt pflicht.verantwortlich aus dem Atlas-YAML. Wird im Cockpit
   * vom Rollen-Filter-Chip-Bar konsumiert. Spezialwert 'alle-mitarbeitende'
   * = Pflicht betrifft jeden, niemals durch Filter wegblenden.
   */
  verantwortlich: string[];
}

/** Spiegelt StatusHistoryEntry aus apps/backend/app/schemas/cockpit_atlas.py. */
export interface StatusHistoryEntry {
  id: number;
  alt_status: string | null;
  alt_status_quelle: string | null;
  neu_status: string;
  neu_status_quelle: string;
  geaendert_durch: string | null; // email
  grund: string | null;
  geaendert_am: string;
}

// ─── Issue #258: PflichtDetail ─────────────────────────────────────────────

interface QuelleRead {
  gesetz: string;
  paragraph: string | null;
  link: string;
  abgerufen: string; // ISO date
  lokal_kopie: string | null;
  fundstelle_in_quelle: string | null;
  fassung: string | null;
}

interface NachweisRead {
  typ: string | null;
  format: string | null;
  aufbewahrung_jahre: number | null;
}

interface PflichtInhaltRead {
  art: string;
  beschreibung: string;
  verantwortlich: string[];
  frequenz: string;
  erste_faelligkeit: string | null;
  nachweis: NachweisRead | null;
}

interface SanktionRead {
  ordnungswidrigkeit: boolean;
  geldbusse_bis_eur: number | null;
  freiheitsstrafe_bis_jahre: number | null;
  rechtsgrundlage: string | null;
  weitere_folgen: string[];
}

interface GeltungsbereichRead {
  rechtsform: string[];
  groesse: Record<string, number>;
  branche: string[];
  bundesland: string | string[];
  leistung: string[];
}

interface CrossRefRead {
  id: string;
  titel: string;
}

interface AbhaengigkeitenRead {
  setzt_voraus: CrossRefRead[];
  ersetzt: CrossRefRead[];
}

interface MdQprAspektRead {
  betrifft: string[];
  pruefteil: string[];
}

/**
 * Atlas-Template-File-Infrastructure — eine Vorlage zur Pflicht.
 * download_url ist relativ zum Backend-Root (Cookie-Auth, Inhaber/QMB).
 */
export interface TemplateRead {
  kind: string;
  format: string;
  titel: string;
  download_url: string;
  last_review: string | null;
}

/** Spiegelt PflichtDetailRead aus apps/backend/app/schemas/cockpit_atlas.py. */
export interface PflichtDetail {
  id: string;
  titel: string;
  kategorie: string;
  tier: PflichtTier;
  tags: string[];
  quelle: QuelleRead;
  pflicht: PflichtInhaltRead;
  sanktion: SanktionRead | null;
  geltungsbereich: GeltungsbereichRead;
  cross_refs: CrossRefRead[];
  abhaengigkeiten: AbhaengigkeitenRead;
  md_qpr_aspekt: MdQprAspektRead | null;
  recherche_notiz: string | null;
  /**
   * Cross-Link Atlas ↔ Readiness (Phase A): Readiness-Item-Codes (z.B.
   * "5.2.1"), die diese Atlas-Pflicht referenzieren. Leere Liste = kein
   * Mapping gepflegt — UI rendert keine "Im Readiness ansehen"-Pill.
   */
  readiness_qb_refs: string[];
  status: PflichtStatus | null;
  status_quelle: string | null;
  naechste_pruefung: string | null;
  ueberschrieben_durch_email: string | null;
  inferenz_begruendung: string | null;
  /**
   * Atlas-Template-File-Infrastructure: leere Liste wenn keine Vorlage
   * gepflegt — UI rendert dann den dezenten "Vorlagen werden gepflegt …"-
   * Hinweis statt die Sektion zu verstecken.
   */
  /** Radar Stufe 1: Datum der letzten Verifikation gegen die Primärquelle. */
  verifiziert_am: string | null;
  templates: TemplateRead[];
  /**
   * A7 (atlas_template_map): kuratierte Generator-Vorlagen, die diese Pflicht
   * (mit) belegen — UI rendert "Im Generator erstellen"-CTAs auf /dokumente.
   */
  generator_vorlagen: GeneratorVorlage[];
  /**
   * "extern" = Nachweis stammt zwingend von Dritten (Upload statt Vorlage),
   * "nicht-sinnvoll" = Rechtsgrundlagen-Wissen ohne eigenes Dokument,
   * null = Vorlage(n) vorhanden oder ehrliche Luecke.
   */
  vorlagen_hinweis: "extern" | "nicht-sinnvoll" | null;
}

/** Spiegelt GeneratorVorlageRead aus apps/backend/app/schemas/cockpit_atlas.py. */
export interface GeneratorVorlage {
  template_key: string;
  titel: string;
}

// ─── Issue #262: ComplianceScore ───────────────────────────────────────────

/** Spiegelt ComplianceScore aus apps/backend/app/schemas/cockpit_atlas.py. */
export interface ComplianceScore {
  /**
   * null wenn keine bewertbare Pflicht — UI MUSS in dem Fall „Noch nicht
   * bewertbar" rendern, nicht 0%.
   */
  score_prozent: number | null;
  relevante_pflichten: number;
  bewertbare_pflichten: number;
  erfuellte_pflichten: number;
  status_verteilung: Record<string, number>;
  branchen_median: number;
  /**
   * 'mock' bis Issue #262 echte Benchmark-Daten liefert — UI MUSS bei 'mock'
   * den Orientierungswert-Disclaimer rendern. Bewusst string, nicht enum,
   * damit Backend zukünftige Quellen ('benchmark_db', 'crawl', ...) ohne
   * Frontend-Lockstep ausspielen kann.
   */
  branchen_median_quelle: string;
  /**
   * 'nicht-bewertbar' | 'median' |
   * 'besser-als-median-um-N-prozentpunkte' |
   * 'schlechter-als-median-um-N-prozentpunkte'
   */
  vergleich: string;
}

/**
 * Issue #256: Bulk-Override-Item fuer den Express-Modus. Ein Result-Eintrag
 * pro Pflicht — Erfolge tragen `ok:true` + den frischen PflichtMitStatus,
 * Fehler tragen `ok:false` + extrahierten Detail-String fuer die UI.
 */
export interface BulkOverrideItem {
  pflicht_id: string;
  status: PflichtStatus;
  grund?: string;
}

export type BulkOverrideResult =
  | { ok: true; pflicht_id: string; pflicht: PflichtMitStatus }
  | { ok: false; pflicht_id: string; error: string };

interface UseAtlasPflichtenResult {
  pflichten: PflichtMitStatus[] | null;
  isLoading: boolean;
  loadError: string | null;
  reload: () => void;
  override: (
    pflicht_id: string,
    status: PflichtStatus,
    grund?: string,
  ) => Promise<PflichtMitStatus>;
  /**
   * Issue #256 — Express-Bulk-Bestaetigung. Parallele POST /status Calls
   * via Promise.allSettled, damit ein einzelner Fehler den Rest NICHT
   * killt. UI rendert die ok:false-Items separat.
   */
  bulkOverride: (items: BulkOverrideItem[]) => Promise<BulkOverrideResult[]>;
  loadHistory: (pflicht_id: string) => Promise<StatusHistoryEntry[]>;
  loadDetail: (pflicht_id: string) => Promise<PflichtDetail>;
  // Issue #262 — null wenn noch nie geladen oder Fehler beim Score-Fetch.
  // Score-Fehler blockt absichtlich NICHT das Cockpit (Pflichten-Liste
  // bleibt nutzbar, Widget rendert dann „Score nicht verfügbar").
  score: ComplianceScore | null;
  scoreError: string | null;
}

function extractError(e: unknown, fallback: string): string {
  if (e instanceof ApiRequestError) return e.detail;
  if (e instanceof Error) return e.message;
  return fallback;
}

/**
 * Issue #279 — Optionale Filter-Konfiguration.
 *
 * `nurMd=true` reicht das Query-Param ?nur_md=true an den Backend-Endpunkt
 * durch; die Pflichten-Liste wird auf md_qpr_aspekt-relevante Eintraege
 * eingegrenzt. Default (undefined / false) ist unveraendertes Verhalten,
 * damit bestehende Cockpit/Express-Calls nicht beeintraechtigt sind.
 */
interface UseAtlasPflichtenOptions {
  nurMd?: boolean;
}

export function useAtlasPflichten(
  options: UseAtlasPflichtenOptions = {},
): UseAtlasPflichtenResult {
  const { nurMd = false } = options;
  const [pflichten, setPflichten] = useState<PflichtMitStatus[] | null>(null);
  const [isLoading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [score, setScore] = useState<ComplianceScore | null>(null);
  const [scoreError, setScoreError] = useState<string | null>(null);

  const loadScore = useCallback(async (): Promise<void> => {
    // Bewusst NICHT mit setLoading(true) gekoppelt — Pflichten-Liste soll
    // weiter sichtbar bleiben, auch wenn der Score noch nachlädt oder failed.
    try {
      const s = await apiFetch<ComplianceScore>("/api/cockpit/atlas/score");
      setScore(s);
      setScoreError(null);
    } catch (e) {
      setScoreError(extractError(e, "Score konnte nicht geladen werden."));
    }
  }, []);

  const reload = useCallback(() => {
    setLoading(true);
    setLoadError(null);
    // Issue #279 — Query-Param nur anhaengen wenn aktiviert; sonst bleibt
    // die URL exakt wie vor diesem Hook-Change (= keine Cache-Kollision
    // im Browser/Service-Worker).
    const pflichtenUrl = nurMd
      ? "/api/cockpit/atlas/relevante-pflichten?nur_md=true"
      : "/api/cockpit/atlas/relevante-pflichten";
    // Parallel — Pflichten-Endpoint und Score-Endpoint blocken sich nicht.
    Promise.allSettled([
      apiFetch<PflichtMitStatus[]>(pflichtenUrl)
        .then((p) => setPflichten(p))
        .catch((e) => {
          setLoadError(extractError(e, "Pflichten konnten nicht geladen werden."));
        }),
      loadScore(),
    ]).finally(() => setLoading(false));
  }, [loadScore, nurMd]);

  useEffect(() => {
    reload();
  }, [reload]);

  const override = useCallback(
    async (
      pflicht_id: string,
      status: PflichtStatus,
      grund?: string,
    ): Promise<PflichtMitStatus> => {
      const updated = await apiFetch<PflichtMitStatus>(
        "/api/cockpit/atlas/status",
        {
          method: "POST",
          body: JSON.stringify({ pflicht_id, status, grund: grund || null }),
        },
      );
      // Inplace-Update der Liste — kein full reload nötig.
      setPflichten((cur) =>
        cur === null
          ? cur
          : cur.map((p) => (p.id === pflicht_id ? updated : p)),
      );
      // Score nachladen — Status-Verteilung und Score-Prozent ändern sich
      // durch jeden Override. Fire-and-forget; Fehler werden im scoreError
      // gespiegelt und das Widget rendert dann „nicht verfügbar".
      void loadScore();
      return updated;
    },
    [loadScore],
  );

  const bulkOverride = useCallback(
    async (items: BulkOverrideItem[]): Promise<BulkOverrideResult[]> => {
      // Promise.allSettled, NICHT Promise.all — sonst killt der erste 4xx
      // alle uebrigen Bestaetigungen. Express-Workflow muss robust sein.
      const settled = await Promise.allSettled(
        items.map((it) =>
          apiFetch<PflichtMitStatus>("/api/cockpit/atlas/status", {
            method: "POST",
            body: JSON.stringify({
              pflicht_id: it.pflicht_id,
              status: it.status,
              grund: it.grund ?? null,
            }),
          }),
        ),
      );
      const results: BulkOverrideResult[] = settled.map((r, i) => {
        const id = items[i].pflicht_id;
        if (r.status === "fulfilled") {
          return { ok: true, pflicht_id: id, pflicht: r.value };
        }
        return {
          ok: false,
          pflicht_id: id,
          error: extractError(r.reason, "Status konnte nicht gesetzt werden."),
        };
      });
      // Inplace-Update aller Erfolgs-Rows — kein Vollreload noetig.
      setPflichten((cur) => {
        if (cur === null) return cur;
        const byId = new Map<string, PflichtMitStatus>();
        for (const r of results) if (r.ok) byId.set(r.pflicht_id, r.pflicht);
        if (byId.size === 0) return cur;
        return cur.map((p) => byId.get(p.id) ?? p);
      });
      // Score nachladen — Status-Verteilung hat sich (potenziell stark)
      // veraendert. Fire-and-forget wie bei override().
      void loadScore();
      return results;
    },
    [loadScore],
  );

  const loadHistory = useCallback(
    async (pflicht_id: string): Promise<StatusHistoryEntry[]> => {
      // pflicht_id muss URL-encoded werden — IDs enthalten Paragraph-Zeichen (§).
      const path = `/api/cockpit/atlas/status/${encodeURIComponent(pflicht_id)}/history`;
      return apiFetch<StatusHistoryEntry[]>(path);
    },
    [],
  );

  const loadDetail = useCallback(
    async (pflicht_id: string): Promise<PflichtDetail> => {
      // Issue #258: volle Atlas-Sicht für den Drawer (Quelle, Sanktion,
      // Cross-Refs, Nachweis, recherche_notiz). § im id wird URL-encoded.
      const path = `/api/cockpit/atlas/pflicht/${encodeURIComponent(pflicht_id)}`;
      return apiFetch<PflichtDetail>(path);
    },
    [],
  );

  return {
    pflichten,
    isLoading,
    loadError,
    reload,
    override,
    bulkOverride,
    loadHistory,
    loadDetail,
    score,
    scoreError,
  };
}
