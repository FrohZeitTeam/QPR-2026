"use client";

/**
 * ProtokollSection — Teambesprechungs-Protokolle und interne Schulungen.
 *
 * Zwei Flows gegen /api/protokolle:
 * - Teambesprechung: Teilnehmer aus dem Personalstamm, Themen, Beschlüsse →
 *   gelenktes PDF im Mappen-Slot QB5 · Audit-/Qualitätszirkel-Protokolle.
 * - Interne Schulung: Thema/Referent:in/Inhalte/UE + Teilnehmer → Sammel-
 *   protokoll mit Unterschriftsspalte; optional je Teilnehmer:in eine
 *   Teilnahmebescheinigung (gehärteter A6-Pfad) und ein Tracker-Eintrag.
 *
 * A6-Linie: Durchführung wird aktiv bestätigt; Ersthelfer-/Brandschutzhelfer-
 * Themen blockt das Backend (extern auszustellende Nachweise).
 */

import { useState } from "react";
import Link from "next/link";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Alert, Button, Input } from "@/components/ui";
import type { StaffMember } from "@/lib/types";

const TRACKER_TYPEN = [
  { key: "", label: "— kein Tracker-Eintrag —" },
  { key: "hygiene", label: "Hygiene" },
  { key: "datenschutz", label: "Datenschutz" },
  { key: "sonstige", label: "Sonstige" },
];

function TeilnehmerPicker({
  staff,
  selected,
  onToggle,
}: {
  staff: StaffMember[];
  selected: number[];
  onToggle: (id: number) => void;
}) {
  if (staff.length === 0) {
    return <p className="text-xs text-gray-500">Bitte zuerst Mitarbeiter:innen anlegen.</p>;
  }
  return (
    <div>
      <p className="block text-xs font-medium text-gray-700 mb-1.5">Teilnehmer:innen</p>
      <div className="flex flex-wrap gap-1.5">
        {staff.map((m) => {
          const on = selected.includes(m.id);
          return (
            <button
              key={m.id}
              type="button"
              onClick={() => onToggle(m.id)}
              className={`px-2.5 py-1 rounded-full border text-xs font-medium transition-colors ${
                on
                  ? "bg-cta text-white border-cta"
                  : "bg-white text-gray-600 border-gray-300 hover:border-gray-400"
              }`}
            >
              {m.first_name} {m.last_name}
            </button>
          );
        })}
      </div>
    </div>
  );
}

export function ProtokollSection({ staff }: { staff: StaffMember[] }) {
  const [mode, setMode] = useState<"none" | "team" | "schulung">("none");
  const [done, setDone] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Gemeinsame Felder
  const [teilnehmer, setTeilnehmer] = useState<number[]>([]);
  const [datum, setDatum] = useState(() => new Date().toISOString().slice(0, 10));

  // Team
  const [titel, setTitel] = useState("");
  const [leitung, setLeitung] = useState("");
  const [themen, setThemen] = useState("");
  const [beschluesse, setBeschluesse] = useState("");

  // Schulung
  const [thema, setThema] = useState("");
  const [referent, setReferent] = useState("");
  const [inhalte, setInhalte] = useState("");
  const [ue, setUe] = useState("");
  const [zertifikate, setZertifikate] = useState(true);
  const [trackerTyp, setTrackerTyp] = useState("");
  const [gueltigBis, setGueltigBis] = useState("");
  const [bestaetigt, setBestaetigt] = useState(false);

  function reset(modeNext: "none" | "team" | "schulung") {
    setMode(modeNext);
    setErr(null);
    setTeilnehmer([]);
    setBestaetigt(false);
  }

  function toggleTeilnehmer(id: number) {
    setTeilnehmer((cur) =>
      cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id],
    );
  }

  async function submitTeam(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    if (teilnehmer.length === 0) return setErr("Bitte mindestens eine:n Teilnehmer:in wählen.");
    if (themen.trim().length < 10) return setErr("Bitte die Themen kurz beschreiben (mind. 10 Zeichen).");
    setBusy(true);
    setDone(null);
    try {
      const doc = await apiFetch<{ title: string }>("/api/protokolle/team", {
        method: "POST",
        body: JSON.stringify({
          titel: titel.trim(),
          datum,
          leitung: leitung.trim(),
          teilnehmer_ids: teilnehmer,
          themen: themen.trim(),
          beschluesse: beschluesse.trim() || null,
        }),
      });
      setDone(doc.title);
      reset("none");
      setTitel(""); setLeitung(""); setThemen(""); setBeschluesse("");
    } catch (e) {
      setErr(e instanceof ApiRequestError ? e.detail : "Protokoll konnte nicht erstellt werden.");
    } finally {
      setBusy(false);
    }
  }

  async function submitSchulung(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    if (teilnehmer.length === 0) return setErr("Bitte mindestens eine:n Teilnehmer:in wählen.");
    if (referent.trim().length < 2) return setErr("Bitte Referent:in angeben.");
    if (inhalte.trim().length < 10) return setErr("Bitte die vermittelten Inhalte beschreiben (mind. 10 Zeichen).");
    if (trackerTyp && !gueltigBis) return setErr("Für den Tracker-Eintrag bitte 'gültig bis' setzen.");
    if (!bestaetigt) return setErr("Bitte die Durchführung der Schulung aktiv bestätigen.");
    setBusy(true);
    setDone(null);
    try {
      const res = await apiFetch<{ protokoll: { title: string }; zertifikate: unknown[] }>(
        "/api/protokolle/schulung",
        {
          method: "POST",
          body: JSON.stringify({
            thema: thema.trim(),
            datum,
            referent: referent.trim(),
            inhalte: inhalte.trim(),
            ue: ue ? Number(ue) : null,
            teilnehmer_ids: teilnehmer,
            zertifikate_erstellen: zertifikate,
            tracker_typ: trackerTyp || null,
            gueltig_bis: trackerTyp ? gueltigBis : null,
            bestaetigung: true,
          }),
        },
      );
      setDone(
        `${res.protokoll.title}${res.zertifikate.length ? ` (+ ${res.zertifikate.length} Teilnahmebescheinigungen)` : ""}`,
      );
      reset("none");
      setThema(""); setReferent(""); setInhalte(""); setUe("");
      setTrackerTyp(""); setGueltigBis("");
    } catch (e) {
      setErr(e instanceof ApiRequestError ? e.detail : "Schulung konnte nicht dokumentiert werden.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3">
      <p className="text-sm text-gray-600">
        Besprechungen und interne Schulungen direkt als gelenkte PDF-Protokolle in der
        Prüfungsmappe ablegen — Schulungen optional mit Teilnahmebescheinigungen und
        Weiterbildungs-Tracker-Einträgen.
      </p>

      {done && (
        <Alert tone="success">
          „{done}" wurde erstellt und in der{" "}
          <Link href="/dokumente" className="underline font-medium">Prüfungsmappe</Link> hinterlegt.
        </Alert>
      )}
      {err && <Alert tone="error">{err}</Alert>}

      {mode === "none" && (
        <div className="flex flex-wrap gap-2">
          <Button size="sm" onClick={() => reset("team")}>Teambesprechung protokollieren …</Button>
          <Button size="sm" variant="secondary" onClick={() => reset("schulung")}>
            Interne Schulung dokumentieren …
          </Button>
        </div>
      )}

      {mode === "team" && (
        <form onSubmit={submitTeam} className="rounded-lg border border-petrol-200 bg-petrol-50/40 p-4 space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <Input label="Titel" value={titel} onChange={(e) => setTitel(e.target.value)} placeholder="z. B. Teamsitzung Juni" required />
            <Input label="Datum" type="date" value={datum} onChange={(e) => setDatum(e.target.value)} required />
            <Input label="Leitung / Protokollführung" value={leitung} onChange={(e) => setLeitung(e.target.value)} required />
          </div>
          <TeilnehmerPicker staff={staff} selected={teilnehmer} onToggle={toggleTeilnehmer} />
          <label className="block text-xs font-medium text-gray-700">
            Themen / Verlauf
            <textarea
              value={themen}
              onChange={(e) => setThemen(e.target.value)}
              rows={4}
              className="mt-1 block w-full rounded border border-gray-300 px-2 py-1.5 text-sm"
              placeholder="Ein Thema pro Zeile …"
            />
          </label>
          <label className="block text-xs font-medium text-gray-700">
            Beschlüsse / Maßnahmen (optional)
            <textarea
              value={beschluesse}
              onChange={(e) => setBeschluesse(e.target.value)}
              rows={2}
              className="mt-1 block w-full rounded border border-gray-300 px-2 py-1.5 text-sm"
            />
          </label>
          <div className="flex items-center gap-2">
            <Button type="submit" size="sm" loading={busy}>Protokoll erstellen</Button>
            <Button type="button" size="sm" variant="secondary" onClick={() => reset("none")}>Abbrechen</Button>
          </div>
        </form>
      )}

      {mode === "schulung" && (
        <form onSubmit={submitSchulung} className="rounded-lg border border-petrol-200 bg-petrol-50/40 p-4 space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <Input label="Thema" value={thema} onChange={(e) => setThema(e.target.value)} placeholder="z. B. Hygiene-Unterweisung" required />
            <Input label="Datum" type="date" value={datum} onChange={(e) => setDatum(e.target.value)} required />
            <Input label="Referent:in" value={referent} onChange={(e) => setReferent(e.target.value)} required />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <Input label="Umfang (UE)" hint="optional" type="number" min={0} value={ue} onChange={(e) => setUe(e.target.value)} />
            <label className="block text-xs font-medium text-gray-700">
              Weiterbildungs-Tracker
              <select
                value={trackerTyp}
                onChange={(e) => setTrackerTyp(e.target.value)}
                className="mt-1 block w-full rounded border border-gray-300 px-2 py-1.5 text-sm"
              >
                {TRACKER_TYPEN.map((t) => (
                  <option key={t.key} value={t.key}>{t.label}</option>
                ))}
              </select>
            </label>
            {trackerTyp && (
              <Input label="Gültig bis" type="date" value={gueltigBis} onChange={(e) => setGueltigBis(e.target.value)} required />
            )}
          </div>
          <label className="block text-xs font-medium text-gray-700">
            Vermittelte Inhalte
            <textarea
              value={inhalte}
              onChange={(e) => setInhalte(e.target.value)}
              rows={3}
              className="mt-1 block w-full rounded border border-gray-300 px-2 py-1.5 text-sm"
              placeholder="Stichpunkte, z. B. Händehygiene nach WHO-5, PSA, Flächendesinfektion"
            />
          </label>
          <TeilnehmerPicker staff={staff} selected={teilnehmer} onToggle={toggleTeilnehmer} />
          <label className="flex items-center gap-2 text-xs text-gray-700">
            <input type="checkbox" checked={zertifikate} onChange={(e) => setZertifikate(e.target.checked)} />
            <span>Je Teilnehmer:in eine Teilnahmebescheinigung erzeugen</span>
          </label>
          <label className="flex items-start gap-2 text-xs text-gray-700">
            <input type="checkbox" checked={bestaetigt} onChange={(e) => setBestaetigt(e.target.checked)} className="mt-0.5" />
            <span>
              Ich bestätige, dass diese Schulung wie angegeben durchgeführt wurde.
              Die Bestätigung wird im Audit-Protokoll festgehalten.
            </span>
          </label>
          <p className="text-[11px] text-gray-500">
            Hinweis: Ersthelfer- und Brandschutzhelfer-Ausbildungen können nicht intern
            bescheinigt werden — dafür den Original-Nachweis der Ausbildungsstelle hochladen.
          </p>
          <div className="flex items-center gap-2">
            <Button type="submit" size="sm" loading={busy}>Schulung dokumentieren</Button>
            <Button type="button" size="sm" variant="secondary" onClick={() => reset("none")}>Abbrechen</Button>
          </div>
        </form>
      )}
    </div>
  );
}
