/**
 * Hook für GET/PUT /api/cockpit/atlas/profil (Issue #251).
 *
 * - useAtlasProfil() lädt einmalig das Profil und gibt einen save(felder)-Callback
 *   zurück, der debounced (500 ms) an den Server schickt — sonst spammt der
 *   Wizard pro Tastendruck die API.
 * - geantwortete_felder ist Teil des Profils; UI nutzt es für Fortschritts-Pings.
 */
"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";

/** Komplettes Profil-Read-Modell — spiegelt apps/backend/app/schemas/profil_wizard.py */
export interface AtlasProfil {
  // geltungsbereich
  rechtsform: string | null;
  groesse_min_beschaeftigte: number | null;
  groesse_max_beschaeftigte: number | null;
  groesse_min_patienten: number | null;
  branche: string[];
  bundesland: string[];
  leistung: string[];
  // org.*
  org_btm_behandlung: boolean;
  org_medizinprodukte_eigenbestand: boolean;
  org_dienst_kfz: boolean;
  org_ausbildende_einrichtung: boolean;
  org_auslandskraefte: boolean;
  org_pflegesoftware: string | null;
  org_cloud_pflegesoftware: boolean;
  org_standorte_anzahl: number;
  org_bestehende_rollen: Record<string, boolean | number>;
  org_beschaeftigte_unter_18: boolean;
  org_schwangere_beschaeftigte: boolean;
  org_schwerbehinderte_beschaeftigte: boolean;
  org_tarifgebunden: boolean;
  org_eigene_geschaeftsraeume: boolean;
  org_biostoffe_schutzstufe_3_4: boolean;
  org_alleinarbeit: boolean;
  org_bargeldannahme: boolean;
  org_eigene_lebensmittelabgabe: boolean;
  org_kfz_personenbefoerderung: boolean;
  org_handytelefonie_dienstlich: boolean;
  geantwortete_felder: string[];
}

interface UpdateResult {
  profil: AtlasProfil;
  geaenderte_felder: string[];
}

export type ProfilFelderUpdate = Record<string, unknown>;

interface UseAtlasProfilResult {
  profil: AtlasProfil | null;
  isLoading: boolean;
  loadError: string | null;
  saveError: string | null;
  isSaving: boolean;
  /** Debounced save (500 ms). Mehrere Aufrufe in Folge merge'n. */
  save: (felder: ProfilFelderUpdate) => void;
  /** Sofortiges Speichern (z. B. beim „Weiter"-Klick). Returnt Promise. */
  saveImmediate: (felder: ProfilFelderUpdate) => Promise<void>;
  reload: () => void;
}

const DEBOUNCE_MS = 500;

export function useAtlasProfil(): UseAtlasProfilResult {
  const [profil, setProfil] = useState<AtlasProfil | null>(null);
  const [isLoading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [isSaving, setSaving] = useState(false);

  // gemerkter Debounce-Timer + offene Felder, die gemerged werden.
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pendingRef = useRef<ProfilFelderUpdate>({});

  const reload = useCallback(() => {
    setLoading(true);
    setLoadError(null);
    apiFetch<AtlasProfil>("/api/cockpit/atlas/profil")
      .then((p) => setProfil(p))
      .catch((e) => {
        const msg =
          e instanceof ApiRequestError
            ? e.detail
            : e instanceof Error
              ? e.message
              : "Profil konnte nicht geladen werden.";
        setLoadError(msg);
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  const flush = useCallback(async () => {
    const payload = pendingRef.current;
    pendingRef.current = {};
    if (Object.keys(payload).length === 0) return;
    setSaving(true);
    setSaveError(null);
    try {
      const res = await apiFetch<UpdateResult>("/api/cockpit/atlas/profil", {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      setProfil(res.profil);
    } catch (e) {
      setSaveError(
        e instanceof ApiRequestError
          ? e.detail
          : e instanceof Error
            ? e.message
            : "Profil konnte nicht gespeichert werden.",
      );
    } finally {
      setSaving(false);
    }
  }, []);

  const save = useCallback(
    (felder: ProfilFelderUpdate) => {
      pendingRef.current = { ...pendingRef.current, ...felder };
      // Optimistic local update — UI rendert sofort
      setProfil((cur) => {
        if (!cur) return cur;
        const next = { ...cur } as Record<string, unknown>;
        const rollen: Record<string, boolean | number> = { ...cur.org_bestehende_rollen };
        let touchedRollen = false;
        const answered = new Set(cur.geantwortete_felder);
        for (const [path, value] of Object.entries(felder)) {
          answered.add(path);
          // Pfad → orgprofil-Feldname (vereinfacht, parallel zum Backend-Mapping)
          if (path.startsWith("org.bestehende_rollen.")) {
            const sub = path.substring("org.bestehende_rollen.".length);
            rollen[sub] = value as boolean | number;
            touchedRollen = true;
          } else if (path === "rechtsform" || path === "branche" || path === "bundesland" || path === "leistung") {
            next[path] = value;
          } else if (path === "groesse.min_beschaeftigte") {
            next["groesse_min_beschaeftigte"] = value;
          } else if (path === "groesse.max_beschaeftigte") {
            next["groesse_max_beschaeftigte"] = value;
          } else if (path === "groesse.min_patienten") {
            next["groesse_min_patienten"] = value;
          } else if (path.startsWith("org.")) {
            const feld = "org_" + path.substring(4);
            next[feld] = value;
          }
        }
        if (touchedRollen) next.org_bestehende_rollen = rollen;
        next.geantwortete_felder = Array.from(answered).sort();
        return next as unknown as AtlasProfil;
      });

      if (timerRef.current) clearTimeout(timerRef.current);
      timerRef.current = setTimeout(() => {
        timerRef.current = null;
        void flush();
      }, DEBOUNCE_MS);
    },
    [flush],
  );

  const saveImmediate = useCallback(
    async (felder: ProfilFelderUpdate) => {
      pendingRef.current = { ...pendingRef.current, ...felder };
      if (timerRef.current) {
        clearTimeout(timerRef.current);
        timerRef.current = null;
      }
      await flush();
    },
    [flush],
  );

  // Cleanup: bei Unmount offenen Debounce noch ausfeuern (sonst gehen die
  // letzten Änderungen verloren, wenn der User die Seite verlässt).
  useEffect(() => {
    return () => {
      if (timerRef.current) {
        clearTimeout(timerRef.current);
        timerRef.current = null;
        void flush();
      }
    };
  }, [flush]);

  return {
    profil,
    isLoading,
    loadError,
    saveError,
    isSaving,
    save,
    saveImmediate,
    reload,
  };
}
