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

      <Alert tone="info" title="Selbsteinschätzung, keine MD-Bewertung">
        Dieses Modul erzeugt eine pseudonyme Selbst-Plausibilisierung. Es ist
        weder eine amtliche Note noch ein Fall-übergreifender Gesamtscore und
        ersetzt keine MD-Bewertung. Leitlinie: lieber falsch-gelb als
        falsch-grün.
      </Alert>

      <Alert tone="warning" title="Datenschutz">
        Bitte in keinem Feld Klarnamen, Geburtsdaten oder andere personenbezogene
        Daten eintragen. Verwenden Sie ausschließlich Pseudonyme („Person 3“).
      </Alert>

      {showForm && (
        <CaseForm onCreated={handleCreated} onCancel={() => setShowForm(false)} />
      )}

      {/* ── Stichproben-Vorbereitung ──────────────────────────────────────── */}
      <Card className="p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-sm font-semibold text-gray-700">
              Stichproben-Vorbereitung
            </p>
            <p className="text-xs text-gray-500">
              Stellen Sie Ihre ~9er-Stichprobe nach den MD-Achsen zusammen.
            </p>
          </div>
          <Button
            variant="secondary"
            onClick={loadVorschlag}
            disabled={vorschlagLoading || cases.length === 0}
          >
            {vorschlagLoading ? "Lädt …" : "Mix vorschlagen"}
          </Button>
        </div>
        {vorschlag && (
          <div className="mt-4 space-y-3">
            <p className="text-xs text-gray-500">
              Vorschlag ({vorschlag.vorschlag.length} Fälle) – schwächste Glieder:{" "}
              {vorschlag.schwaechste_glieder.length}
            </p>
            <div className="flex flex-wrap gap-2">
              {vorschlag.vorschlag.map((v) => (
                <Link
                  key={v.public_token}
                  href={`/faelle/${v.public_token}`}
                  className="text-xs rounded-full border border-gray-200 px-3 py-1 hover:border-gray-300"
                >
                  {v.person_ref}
                </Link>
              ))}
            </div>
          </div>
        )}
      </Card>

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
                    <td className="px-4 py-3 text-gray-600">
                      {c.in_musterstichprobe ? "Ja" : "—"}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link
                        href={`/faelle/${c.public_token}`}
                        className="text-cta text-sm underline hover:no-underline"
                      >
                        Öffnen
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
