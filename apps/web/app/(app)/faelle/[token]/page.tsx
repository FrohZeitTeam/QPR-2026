"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { CasePlausibilityDetail, CaseSignal } from "@/lib/types";
import { ChainStrand } from "@/components/cases/ChainStrand";
import { StrangAmpel } from "@/components/cases/StrangAmpel";
import {
  HKP_OPTIONS,
  KOGNITION_OPTIONS,
  MOBILITAET_OPTIONS,
  SCHWERE_LABEL,
  SCHWERE_TONE,
} from "@/components/cases/constants";
import {
  Alert,
  Badge,
  Button,
  Card,
  PageHeader,
  Spinner,
  controlClass,
} from "@/components/ui";

function merkmal(value: string | null, options: { value: string; label: string }[]) {
  if (!value) return "—";
  return options.find((o) => o.value === value)?.label ?? value;
}

export default function FallDetailPage() {
  const params = useParams<{ token: string }>();
  const token = params.token;

  const [detail, setDetail] = useState<CasePlausibilityDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Neuer Kettenstrang (QB + Aspekt-Code).
  const [newQb, setNewQb] = useState("QB2");
  const [newAspect, setNewAspect] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<CasePlausibilityDetail>(`/api/cases/${token}`);
      setDetail(data);
    } catch (err) {
      setError(
        err instanceof ApiRequestError ? err.detail : "Fehler beim Laden des Falls.",
      );
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    load();
  }, [load]);

  async function addChain() {
    if (!newAspect.trim()) return;
    try {
      // Ein erstes Glied (bedarf, offen) anlegen, damit der Strang erscheint.
      await apiFetch(
        `/api/cases/${token}/chain/${newAspect.trim()}/bedarf`,
        {
          method: "PUT",
          body: JSON.stringify({ qb_key: newQb, signal: "offen" as CaseSignal }),
        },
      );
      setNewAspect("");
      load();
    } catch (err) {
      setError(
        err instanceof ApiRequestError ? err.detail : "Fehler beim Anlegen.",
      );
    }
  }

  async function quitVertretbar(findingId: number) {
    try {
      await apiFetch(`/api/cases/${token}/findings/${findingId}/vertretbar`, {
        method: "POST",
        body: JSON.stringify({ vertretbar: true }),
      });
      load();
    } catch {
      /* ignore */
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-cta">
        <Spinner size={32} />
      </div>
    );
  }

  if (error || !detail) {
    return (
      <div className="max-w-4xl mx-auto space-y-4">
        <Alert tone="error">{error ?? "Fall nicht gefunden."}</Alert>
        <Link href="/faelle" className="text-cta underline text-sm">
          Zurück zur Übersicht
        </Link>
      </div>
    );
  }

  const c = detail.case;
  const schutzChains = detail.chains.filter((ch) =>
    ch.glieder.some((g) => g.signal_strang === "schutz"),
  );
  const ergChains = detail.chains.filter(
    (ch) => !ch.glieder.some((g) => g.signal_strang === "schutz"),
  );

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div>
        <Link href="/faelle" className="text-cta underline text-sm">
          ← Zurück zur Übersicht
        </Link>
      </div>

      <PageHeader
        title={c.person_ref}
        description={`Prüfteil ${c.pruefteil} · Mobilität: ${merkmal(
          c.mobilitaet,
          MOBILITAET_OPTIONS,
        )} · Kognition: ${merkmal(c.kognition, KOGNITION_OPTIONS)} · HKP: ${merkmal(
          c.hkp_aufwand,
          HKP_OPTIONS,
        )}`}
      />

      {!detail.fachabnahme_aktiv && (
        <Alert tone="info" title="Entwurfsmodus (keine grünen Signale)">
          Solange keine dokumentierte Fachabnahme vorliegt, gibt dieses Modul
          keine „grüne“ Ergebnis-Ampel aus (lieber falsch-gelb als falsch-grün).
        </Alert>
      )}

      {/* ── Strang-Ampeln (getrennt) ──────────────────────────────────────── */}
      <StrangAmpel straenge={detail.straenge} />

      {/* ── Wirksamkeits-Ketten (Ergebnisqualität) ────────────────────────── */}
      <Card className="p-5 space-y-4">
        <div>
          <h2 className="text-sm font-semibold text-gray-700">
            Wirksamkeits-Ketten (Ergebnisqualität)
          </h2>
          <p className="text-xs text-gray-500">
            Klicken Sie ein Glied an, um sein Signal zu setzen. Ein roter Übergang
            markiert einen Bruch (z. B. Bedarf erfasst, aber Planung offen).
          </p>
        </div>

        {ergChains.length === 0 && (
          <p className="text-sm text-gray-400">Noch keine Kette angelegt.</p>
        )}
        {ergChains.map((ch) => (
          <ChainStrand
            key={`${ch.qb_key}-${ch.aspect_code}`}
            token={token}
            chain={ch}
            onChanged={load}
          />
        ))}

        <div className="flex flex-wrap items-end gap-2 border-t border-gray-100 pt-4">
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">
              QB
            </label>
            <select
              value={newQb}
              onChange={(e) => setNewQb(e.target.value)}
              className={`${controlClass} w-auto py-1.5`}
            >
              {["QB1", "QB2", "QB3", "QB4"].map((q) => (
                <option key={q} value={q}>
                  {q}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">
              Aspekt-Code
            </label>
            <input
              value={newAspect}
              onChange={(e) => setNewAspect(e.target.value)}
              placeholder="z. B. QB2.1"
              className={`${controlClass} w-auto py-1.5`}
            />
          </div>
          <Button variant="secondary" onClick={addChain} disabled={!newAspect.trim()}>
            Kette hinzufügen
          </Button>
        </div>
      </Card>

      {/* ── Schutz-Strang (beschreibend, separat) ─────────────────────────── */}
      {schutzChains.length > 0 && (
        <Card className="p-5 space-y-4">
          <div>
            <h2 className="text-sm font-semibold text-gray-700">
              Schutz (QB4) – beschreibend, nicht benotet
            </h2>
            <p className="text-xs text-gray-500">
              Dieser Strang färbt die Ergebnis-Ampel nicht.
            </p>
          </div>
          {schutzChains.map((ch) => (
            <ChainStrand
              key={`${ch.qb_key}-${ch.aspect_code}`}
              token={token}
              chain={ch}
              onChanged={load}
            />
          ))}
        </Card>
      )}

      {/* ── Befunde (wahrscheinliche Prüferfragen) ────────────────────────── */}
      <Card className="p-5 space-y-3">
        <h2 className="text-sm font-semibold text-gray-700">
          Plausibilitäts-Befunde
        </h2>
        {detail.findings.length === 0 ? (
          <p className="text-sm text-gray-400">
            Keine Befunde – die Ketten sind plausibel bearbeitet.
          </p>
        ) : (
          <ul className="space-y-3">
            {detail.findings.map((f, idx) => (
              <li
                key={f.id ?? idx}
                className="border border-gray-100 rounded-lg p-3"
              >
                <div className="flex items-center gap-2 flex-wrap">
                  <Badge tone={SCHWERE_TONE[f.schwere]}>
                    {SCHWERE_LABEL[f.schwere]}
                  </Badge>
                  <span className="text-xs text-gray-400">
                    {f.qb_key} · {f.aspect_code}
                    {f.item_code ? ` · ${f.item_code}` : ""}
                  </span>
                  {f.vertretbar && (
                    <Badge tone="gray">als erklärbar quittiert</Badge>
                  )}
                </div>
                <p className="text-sm text-gray-700 mt-1">{f.begruendung}</p>
                {f.id !== null && !f.vertretbar && (
                  <button
                    type="button"
                    onClick={() => quitVertretbar(f.id as number)}
                    className="mt-2 text-xs text-cta underline hover:no-underline"
                  >
                    Im Gespräch erklärbar (quittieren)
                  </button>
                )}
                {f.vertretbar && (
                  <p className="text-[11px] text-gray-400 mt-1">
                    Quittung deckt nicht zu – Schwere und Ampel bleiben
                    unverändert.
                  </p>
                )}
              </li>
            ))}
          </ul>
        )}
      </Card>

      <p className="text-xs text-gray-400">{detail.disclaimer}</p>
    </div>
  );
}
