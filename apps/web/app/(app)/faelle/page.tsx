"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { CareCase, StichprobeVorschlag } from "@/lib/types";
import { CaseForm } from "@/components/cases/CaseForm";
import {
  HKP_OPTIONS,
  KOGNITION_OPTIONS,
  MOBILITAET_OPTIONS,
} from "@/components/cases/constants";
import {
  Alert,
  Button,
  Card,
  EmptyState,
  PageHeader,
  Spinner,
  controlClass,
} from "@/components/ui";

function merkmal(value: string | null, options: { value: string; label: string }[]) {
  if (!value) return "—";
  return options.find((o) => o.value === value)?.label ?? value;
}

export default function FaellePage() {
  const [cases, setCases] = useState<CareCase[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);

  const [filterMobil, setFilterMobil] = useState("");
  const [filterKogn, setFilterKogn] = useState("");
  const [filterHkp, setFilterHkp] = useState("");

  const [vorschlag, setVorschlag] = useState<StichprobeVorschlag | null>(null);
  const [vorschlagLoading, setVorschlagLoading] = useState(false);

  const loadCases = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const params = new URLSearchParams();
      if (filterMobil) params.set("mobilitaet", filterMobil);
      if (filterKogn) params.set("kognition", filterKogn);
      if (filterHkp) params.set("hkp_aufwand", filterHkp);
      const query = params.toString() ? `?${params.toString()}` : "";
      const data = await apiFetch<CareCase[]>(`/api/cases${query}`);
      setCases(data);
    } catch (err) {
      setLoadError(
        err instanceof ApiRequestError ? err.detail : "Fehler beim Laden der Fälle.",
      );
    } finally {
      setLoading(false);
    }
  }, [filterMobil, filterKogn, filterHkp]);

  useEffect(() => {
    loadCases();
  }, [loadCases]);

  async function loadVorschlag() {
    setVorschlagLoading(true);
    try {
      const data = await apiFetch<StichprobeVorschlag>(
        "/api/cases/stichprobe/vorschlag?ziel=9",
      );
      setVorschlag(data);
    } catch {
      setVorschlag(null);
    } finally {
      setVorschlagLoading(false);
    }
  }

  function handleCreated(created: CareCase) {
    setCases((prev) => [created, ...prev]);
    setShowForm(false);
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <PageHeader
        title="Fälle & Plausibilität"
        description="Spielen Sie je versorgter Person (pseudonym) die Wirksamkeits-Kette Bedarf → Planung → Durchführung → Wirksamkeit → Nachsteuerung durch und schließen Sie schwache Glieder vor dem Prüftag."
        actions={
          <Button onClick={() => setShowForm((v) => !v)}>Neuer Fall</Button>
        }
      />

      {/* Kompakte Hinweis-Pills + ausklappbares „Warum?" (Design-Refresh #114) */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="inline-flex items-center gap-1.5 rounded-md border border-petrol-200 bg-petrol-50 px-2.5 py-1 text-xs font-medium text-petrol-700">
          ⓘ Selbsteinschätzung — keine MD-Bewertung, kein Gesamtscore
        </span>
        <span className="inline-flex items-center gap-1.5 rounded-md border border-amber-200 bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-800">
          🔒 Datenschutz: nur Pseudonyme, keine Klarnamen oder Geburtsdaten
        </span>
        <details className="group">
          <summary className="cursor-pointer list-none text-xs font-semibold text-petrol-700 hover:underline">
            Warum? Details ansehen →
          </summary>
          <div className="mt-2 rounded-lg border border-gray-200 bg-white p-3 text-xs leading-relaxed text-gray-600">
            Dieses Modul erzeugt eine pseudonyme Selbst-Plausibilisierung der Wirksamkeits-Kette
            (Bedarf → Planung → Durchführung → Wirksamkeit → Nachsteuerung). Es ist weder eine
            amtliche Note noch ein fallübergreifender Gesamtscore und ersetzt keine MD-Bewertung.
            Leitlinie: lieber falsch-gelb als falsch-grün. Bitte in keinem Feld Klarnamen,
            Geburtsdaten oder andere personenbezogene Daten eintragen — nur Pseudonyme („Person 3").
          </div>
        </details>
      </div>

      {showForm && (
        <CaseForm onCreated={handleCreated} onCancel={() => setShowForm(false)} />
      )}

      {/* ── Stichproben-Vorschlag für den Prüftag (Design-Refresh #114) ──────── */}
      <div
        className="rounded-2xl p-5 text-white shadow-sm"
        style={{ background: "linear-gradient(135deg, var(--color-petrol-700), var(--color-petrol-900))" }}
      >
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="text-base font-bold">Stichproben-Vorschlag für den Prüftag</p>
            <p className="mt-0.5 text-sm text-white/80">
              Automatisch ausgewogener Bei-Mix nach den MD-Achsen — schwache Glieder zuerst.
            </p>
          </div>
          <button
            type="button"
            onClick={loadVorschlag}
            disabled={vorschlagLoading || cases.length === 0}
            className="shrink-0 rounded-lg bg-white/15 px-4 py-2 text-sm font-semibold text-white ring-1 ring-white/30 transition-colors hover:bg-white/25 disabled:opacity-50"
          >
            {vorschlagLoading ? "Lädt …" : vorschlag ? "Mix neu vorschlagen" : "Mix vorschlagen"}
          </button>
        </div>
        {vorschlag && (
          <div className="mt-4">
            <p className="text-xs font-medium uppercase tracking-wide text-white/70">
              Vorgeschlagene Auswahl · {vorschlag.vorschlag.length} Fälle ·{" "}
              {vorschlag.schwaechste_glieder.length} schwächste Glieder
            </p>
            <div className="mt-2 flex flex-wrap gap-2">
              {vorschlag.vorschlag.map((v) => (
                <Link
                  key={v.public_token}
                  href={`/faelle/${v.public_token}`}
                  className="rounded-full bg-white/15 px-3 py-1 text-xs font-medium text-white ring-1 ring-white/25 transition-colors hover:bg-white/25"
                >
                  {v.person_ref}
                </Link>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* ── Filter ────────────────────────────────────────────────────────── */}
      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-sm font-medium text-gray-600">Filter:</span>
          <select
            value={filterMobil}
            onChange={(e) => setFilterMobil(e.target.value)}
            className={`${controlClass} w-auto min-w-[160px] py-1.5`}
          >
            <option value="">Alle Mobilität</option>
            {MOBILITAET_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
          <select
            value={filterKogn}
            onChange={(e) => setFilterKogn(e.target.value)}
            className={`${controlClass} w-auto min-w-[160px] py-1.5`}
          >
            <option value="">Alle Kognition</option>
            {KOGNITION_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
          <select
            value={filterHkp}
            onChange={(e) => setFilterHkp(e.target.value)}
            className={`${controlClass} w-auto min-w-[160px] py-1.5`}
          >
            <option value="">Alle HKP-Aufwände</option>
            {HKP_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </div>
      </Card>

      {/* ── Tabelle ───────────────────────────────────────────────────────── */}
      {loadError ? (
        <Alert tone="error">{loadError}</Alert>
      ) : loading ? (
        <div className="flex items-center justify-center h-40 text-cta">
          <Spinner size={32} />
        </div>
      ) : cases.length === 0 ? (
        <EmptyState
          title="Noch keine Fälle erfasst"
          description="Legen Sie eine erste versorgte Person (pseudonym) an, um die Wirksamkeits-Kette durchzuspielen."
          action={
            !showForm ? (
              <Button variant="secondary" onClick={() => setShowForm(true)}>
                Ersten Fall anlegen
              </Button>
            ) : undefined
          }
        />
      ) : (
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-100 bg-gray-50">
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Person
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Mobilität
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Kognition
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    HKP-Aufwand
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">
                    Stichprobe
                  </th>
                  <th className="px-4 py-3" />
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {cases.map((c) => (
                  <tr key={c.public_token} className="hover:bg-gray-50">
                    <td className="px-4 py-3 font-medium text-gray-800">
                      {c.person_ref}
                    </td>
                    <td className="px-4 py-3 text-gray-600">
                      {merkmal(c.mobilitaet, MOBILITAET_OPTIONS)}
                    </td>
                    <td className="px-4 py-3 text-gray-600">
                      {merkmal(c.kognition, KOGNITION_OPTIONS)}
                    </td>
                    <td className="px-4 py-3 text-gray-600">
                      {merkmal(c.hkp_aufwand, HKP_OPTIONS)}
                    </td>
                    <td className="px-4 py-3">
                      {c.in_musterstichprobe ? (
                        <span className="inline-flex items-center gap-1 rounded-md bg-green-100 px-2 py-0.5 text-xs font-semibold text-green-700">
                          ✓ Ja
                        </span>
                      ) : (
                        <span className="text-gray-300">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link
                        href={`/faelle/${c.public_token}`}
                        className="inline-flex items-center gap-1 text-sm font-medium text-petrol-700 hover:underline"
                      >
                        Öffnen
                        <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                          <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                        </svg>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
