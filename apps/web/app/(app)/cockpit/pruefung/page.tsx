"use client";

/**
 * /cockpit/pruefung — Prüfmodus v0 (Produktplan §3.4, UI/UX-Plan U2).
 *
 * Beantwortet eine Frage: „Der MD kommt — was muss bis dahin passieren?"
 * Countdown auf den gepflegten Termin, darunter das Live-Aggregat aus
 * GET /api/pruefung/lage: Pflicht-Fälligkeiten bis zum Termin, ablaufende
 * Weiterbildungs-Nachweise und der Mappen-Stand.
 *
 * Haftungslinie: bewusst keine Bestehens-Prognose, kein Score — nur
 * Bearbeitungs- und Belegstand.
 */

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { dedupeFaelligkeiten, restzeitLabel } from "@/lib/faelligkeit";
import {
  Alert,
  Badge,
  Button,
  Card,
  CardBody,
  CardHeader,
  CardTitle,
  Input,
  PageHeader,
  Spinner,
} from "@/components/ui";

interface Faelligkeit {
  pflicht_id: string;
  titel: string;
  faellig_am: string;
  mahn_typ: string;
}

interface WbAblauf {
  mitarbeiter_name: string;
  weiterbildungs_typ: string;
  gueltig_bis: string;
  tage_verbleibend: number;
}

interface Lage {
  termin: string | null;
  notiz: string | null;
  tage_bis: number | null;
  faelligkeiten: Faelligkeit[];
  weiterbildungs_ablaeufe: WbAblauf[];
  mappe: {
    slots_required: number;
    slots_fulfilled: number;
    coverage_percent: number;
  } | null;
}

function fmt(iso: string): string {
  return new Date(iso).toLocaleDateString("de-DE");
}

function CountdownHero({ lage }: { lage: Lage }) {
  if (!lage.termin || lage.tage_bis === null) return null;
  const t = lage.tage_bis;
  const tone =
    t <= 7 ? "border-red-200 bg-red-50" : t <= 30 ? "border-amber-200 bg-amber-50" : "border-petrol-200 bg-petrol-50";
  const zahlColor = t <= 7 ? "text-red-700" : t <= 30 ? "text-amber-700" : "text-petrol-700";
  return (
    <div className={`rounded-xl border ${tone} px-6 py-5 flex flex-wrap items-center gap-x-8 gap-y-3`}>
      <div>
        <p className={`m-0 text-4xl font-bold tabular-nums ${zahlColor}`}>
          {t < 0 ? "—" : t}
        </p>
        <p className="m-0 mt-0.5 text-xs font-medium uppercase tracking-wide text-gray-500">
          {t === 1 ? "Tag bis zur Prüfung" : "Tage bis zur Prüfung"}
        </p>
      </div>
      <div className="min-w-0">
        <p className="m-0 text-sm font-semibold text-petrol-900">
          MD-Prüfung am {fmt(lage.termin)}
        </p>
        {lage.notiz && <p className="m-0 mt-0.5 text-xs text-gray-600">{lage.notiz}</p>}
      </div>
    </div>
  );
}

export default function PruefungPage() {
  const [lage, setLage] = useState<Lage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [formOpen, setFormOpen] = useState(false);
  const [termin, setTermin] = useState("");
  const [notiz, setNotiz] = useState("");
  const [saving, setSaving] = useState(false);

  const load = useCallback(() => {
    setLoading(true);
    apiFetch<Lage>("/api/pruefung/lage")
      .then((l) => {
        setLage(l);
        setTermin(l.termin ?? "");
        setNotiz(l.notiz ?? "");
      })
      .catch((e) =>
        setError(e instanceof ApiRequestError ? e.detail : "Lage konnte nicht geladen werden."),
      )
      .finally(() => setLoading(false));
  }, []);
  useEffect(load, [load]);

  async function saveTermin(e: React.FormEvent) {
    e.preventDefault();
    if (!termin) return;
    setSaving(true);
    setError(null);
    try {
      const l = await apiFetch<Lage>("/api/pruefung/termin", {
        method: "PUT",
        body: JSON.stringify({ termin, notiz: notiz.trim() || null }),
      });
      setLage(l);
      setFormOpen(false);
    } catch (e) {
      setError(e instanceof ApiRequestError ? e.detail : "Termin konnte nicht gespeichert werden.");
    } finally {
      setSaving(false);
    }
  }

  async function removeTermin() {
    if (!window.confirm("Prüfungstermin wirklich entfernen?")) return;
    try {
      await apiFetch("/api/pruefung/termin", { method: "DELETE" });
      load();
    } catch {
      setError("Termin konnte nicht entfernt werden.");
    }
  }

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center text-petrol-600">
        <Spinner size={32} />
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <PageHeader
        title="Prüfungstermin"
        description="Der MD kommt — was muss bis dahin passieren? Countdown, Fälligkeiten und Belegstand auf einen Blick."
        actions={
          lage?.termin ? (
            <div className="flex items-center gap-2">
              <Button size="sm" variant="secondary" onClick={() => setFormOpen(true)}>
                Termin ändern
              </Button>
              <Button size="sm" variant="ghost" onClick={removeTermin}>
                Entfernen
              </Button>
            </div>
          ) : (
            <Button size="sm" onClick={() => setFormOpen(true)}>
              Termin eintragen
            </Button>
          )
        }
      />

      {error && <Alert tone="error">{error}</Alert>}

      {formOpen && (
        <form
          onSubmit={saveTermin}
          className="rounded-lg border border-petrol-200 bg-petrol-50/40 p-4 space-y-3"
        >
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <Input
              label="Prüfungstermin"
              type="date"
              value={termin}
              onChange={(e) => setTermin(e.target.value)}
              required
            />
            <Input
              label="Notiz"
              hint="optional, z. B. „Regelprüfung, angekündigt am …“"
              value={notiz}
              onChange={(e) => setNotiz(e.target.value)}
              maxLength={500}
            />
          </div>
          <div className="flex items-center gap-2">
            <Button type="submit" size="sm" loading={saving}>
              Speichern
            </Button>
            <Button type="button" size="sm" variant="secondary" onClick={() => setFormOpen(false)}>
              Abbrechen
            </Button>
          </div>
        </form>
      )}

      {lage && lage.termin ? (
        <CountdownHero lage={lage} />
      ) : (
        !formOpen && (
          <div className="rounded-xl border border-gray-200 bg-white px-6 py-8 text-center">
            <p className="m-0 text-sm text-gray-600">
              Noch kein Prüfungstermin hinterlegt. Sobald Sie einen Termin eintragen,
              richtet sich diese Seite darauf aus — Fälligkeiten, Nachweise und
              Mappen-Stand bis zum Tag der Prüfung.
            </p>
          </div>
        )
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Pflicht-Fälligkeiten */}
        <Card>
          <CardHeader>
            <CardTitle>Fällige Pflichten{lage?.termin ? " bis zur Prüfung" : ""}</CardTitle>
          </CardHeader>
          <CardBody className="px-6 py-4">
            {lage && lage.faelligkeiten.length > 0 ? (
              <ul className="m-0 list-none divide-y divide-gray-100 p-0">
                {/* Kalender liefert je Pflicht mehrere Mahnstufen mit dem
                    MAHN-Datum in faellig_am — hier dedupliziert + echte
                    Fälligkeit (R16-UX: Chips waren vertauscht, Duplikate). */}
                {dedupeFaelligkeiten(lage.faelligkeiten).map((f) => {
                  const chip = restzeitLabel(f.tage_rest);
                  return (
                    <li key={f.pflicht_id} className="flex items-center justify-between gap-3 py-2.5">
                      <div className="min-w-0">
                        <p className="m-0 truncate text-sm text-gray-800">{f.titel}</p>
                        <p className="m-0 mt-0.5 text-xs text-gray-500">fällig am {fmt(f.faellig_echt)}</p>
                      </div>
                      <Badge tone={chip.tone}>{chip.text}</Badge>
                    </li>
                  );
                })}
              </ul>
            ) : (
              <p className="m-0 text-sm text-gray-500">
                Keine Pflicht-Fälligkeiten im Zeitraum — gut so.
              </p>
            )}
          </CardBody>
        </Card>

        {/* Weiterbildungs-Abläufe */}
        <Card>
          <CardHeader>
            <CardTitle>Ablaufende Nachweise</CardTitle>
          </CardHeader>
          <CardBody className="px-6 py-4">
            {lage && lage.weiterbildungs_ablaeufe.length > 0 ? (
              <ul className="m-0 list-none divide-y divide-gray-100 p-0">
                {lage.weiterbildungs_ablaeufe.map((w) => (
                  <li key={`${w.mitarbeiter_name}-${w.gueltig_bis}-${w.weiterbildungs_typ}`} className="flex items-center justify-between gap-3 py-2.5">
                    <div className="min-w-0">
                      <p className="m-0 truncate text-sm text-gray-800">
                        {w.mitarbeiter_name} · {w.weiterbildungs_typ}
                      </p>
                      <p className="m-0 mt-0.5 text-xs text-gray-500">gültig bis {fmt(w.gueltig_bis)}</p>
                    </div>
                    <Badge tone={w.tage_verbleibend < 0 ? "red" : w.tage_verbleibend <= 14 ? "orange" : "yellow"}>
                      {w.tage_verbleibend < 0
                        ? "abgelaufen"
                        : `${w.tage_verbleibend} Tage`}
                    </Badge>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="m-0 text-sm text-gray-500">
                Keine Weiterbildungs-Nachweise laufen im Zeitraum ab.{" "}
                <Link href="/mitarbeiter" className="underline hover:text-petrol-700">
                  Tracker pflegen
                </Link>
              </p>
            )}
          </CardBody>
        </Card>
      </div>

      {/* Mappen-Stand */}
      {lage?.mappe && (
        <Card>
          <CardHeader>
            <CardTitle>Prüfungsmappe</CardTitle>
          </CardHeader>
          <CardBody className="px-6 py-4">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="min-w-[220px] flex-1">
                <div className="flex items-baseline gap-2">
                  <span className="text-2xl font-bold tabular-nums text-petrol-800">
                    {Math.round(lage.mappe.coverage_percent)} %
                  </span>
                  <span className="text-sm text-gray-600">
                    {lage.mappe.slots_fulfilled} von {lage.mappe.slots_required} Slots belegt
                  </span>
                </div>
                <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-gray-100">
                  <div
                    className="h-full rounded-full bg-petrol-600 transition-all"
                    style={{ width: `${Math.min(100, lage.mappe.coverage_percent)}%` }}
                  />
                </div>
              </div>
              <Link
                href="/cockpit/mappe"
                className="rounded-md bg-petrol-700 px-4 py-2 text-sm font-medium text-white hover:bg-petrol-800"
              >
                Mappe öffnen
              </Link>
            </div>
          </CardBody>
        </Card>
      )}

      <p className="text-xs leading-relaxed text-gray-400">
        Diese Übersicht zeigt Bearbeitungs- und Belegstand Ihrer Vorbereitung. Sie ist
        keine Aussage über das Ergebnis der MD-Prüfung — geprüft werden auch
        Versorgungsqualität und Fachgespräch vor Ort.
      </p>
    </div>
  );
}
