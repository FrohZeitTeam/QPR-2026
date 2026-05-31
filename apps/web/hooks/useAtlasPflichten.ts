/**
 * Hook für das Pflichten-Cockpit (Issues #257 + #253 + #254 + #259).
 *
 * - usePflichten()  lädt GET /api/cockpit/atlas/relevante-pflichten
 * - override()      POST /api/cockpit/atlas/status (User-Override)
 * - loadHistory()   GET /api/cockpit/atlas/status/{id}/history
 *
 * Der Hook hält die Liste lokal, override() updated die betroffene Zeile
 * in-place (kein Vollreload) — schnelle UI-Reaktion.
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

/** Spiegelt PflichtMitStatus aus apps/backend/app/schemas/cockpit_atlas.py. */
export interface PflichtMitStatus {
  id: string;
  titel: string;
  kategorie: string;
  status: PflichtStatus | null;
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

export interface QuelleRead {
  gesetz: string;
  paragraph: string | null;
  link: string;
  abgerufen: string; // ISO date
  lokal_kopie: string | null;
  fundstelle_in_quelle: string | null;
}

export interface NachweisRead {
  typ: string | null;
  format: string | null;
  aufbewahrung_jahre: number | null;
}

export interface PflichtInhaltRead {
  art: string;
  beschreibung: string;
  verantwortlich: string[];
  frequenz: string;
  erste_faelligkeit: string | null;
  nachweis: NachweisRead | null;
}

export interface SanktionRead {
  ordnungswidrigkeit: boolean;
  geldbusse_bis_eur: number | null;
  freiheitsstrafe_bis_jahre: number | null;
  rechtsgrundlage: string | null;
  weitere_folgen: string[];
}

export interface GeltungsbereichRead {
  rechtsform: string[];
  groesse: Record<string, number>;
  branche: string[];
  bundesland: string | string[];
  leistung: string[];
}

export interface CrossRefRead {
  id: string;
  titel: string;
}

export interface AbhaengigkeitenRead {
  setzt_voraus: CrossRefRead[];
  ersetzt: CrossRefRead[];
}

export interface MdQprAspektRead {
  betrifft: string[];
  pruefteil: string[];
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
  status: PflichtStatus | null;
  status_quelle: string | null;
  naechste_pruefung: string | null;
  ueberschrieben_durch_email: string | null;
  inferenz_begruendung: string | null;
}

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
  loadHistory: (pflicht_id: string) => Promise<StatusHistoryEntry[]>;
  loadDetail: (pflicht_id: string) => Promise<PflichtDetail>;
}

function extractError(e: unknown, fallback: string): string {
  if (e instanceof ApiRequestError) return e.detail;
  if (e instanceof Error) return e.message;
  return fallback;
}

export function useAtlasPflichten(): UseAtlasPflichtenResult {
  const [pflichten, setPflichten] = useState<PflichtMitStatus[] | null>(null);
  const [isLoading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const reload = useCallback(() => {
    setLoading(true);
    setLoadError(null);
    apiFetch<PflichtMitStatus[]>("/api/cockpit/atlas/relevante-pflichten")
      .then((p) => setPflichten(p))
      .catch((e) => setLoadError(extractError(e, "Pflichten konnten nicht geladen werden.")))
      .finally(() => setLoading(false));
  }, []);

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
      return updated;
    },
    [],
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
    loadHistory,
    loadDetail,
  };
}
