"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Button, Input, Badge, Alert, Spinner, EmptyState } from "@/components/ui";
import { STAFF_FUNCTIONS, STAFF_FUNCTION_LABELS } from "@/lib/types";
import type { StaffMember } from "@/lib/types";

interface Training {
  theme?: string;
  date?: string;
  hours?: number;
}

interface FormState {
  first_name: string;
  last_name: string;
  email: string;
  phone: string;
  functions: string[];
  primary_qualification: string;
  qualification_date: string;
  weiterbildung_ue: string;
  employment_date: string;
}

const EMPTY: FormState = {
  first_name: "", last_name: "", email: "", phone: "",
  functions: [], primary_qualification: "", qualification_date: "",
  weiterbildung_ue: "", employment_date: "",
};

export function StaffSection({ canManage }: { canManage: boolean }) {
  const [staff, setStaff] = useState<StaffMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [formOpen, setFormOpen] = useState(false);
  const [editId, setEditId] = useState<number | null>(null);
  const [form, setForm] = useState<FormState>(EMPTY);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [expandedId, setExpandedId] = useState<number | null>(null);

  function load() {
    setLoading(true);
    apiFetch<StaffMember[]>("/api/staff")
      .then(setStaff)
      .catch(() => setError("Mitarbeiterliste konnte nicht geladen werden."))
      .finally(() => setLoading(false));
  }
  useEffect(load, []);

  function openCreate() {
    setEditId(null);
    setForm(EMPTY);
    setFormError(null);
    setFormOpen(true);
  }
  function openEdit(m: StaffMember) {
    setEditId(m.id);
    setForm({
      first_name: m.first_name, last_name: m.last_name,
      email: m.email ?? "", phone: m.phone ?? "",
      functions: m.functions ?? [],
      primary_qualification: m.primary_qualification ?? "",
      qualification_date: m.qualification_date ?? "",
      weiterbildung_ue: m.weiterbildung_ue != null ? String(m.weiterbildung_ue) : "",
      employment_date: m.employment_date ?? "",
    });
    setFormError(null);
    setFormOpen(true);
  }

  function toggleFn(key: string) {
    setForm((f) => ({
      ...f,
      functions: f.functions.includes(key)
        ? f.functions.filter((x) => x !== key)
        : [...f.functions, key],
    }));
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setFormError(null);
    const body = {
      first_name: form.first_name.trim(),
      last_name: form.last_name.trim(),
      email: form.email.trim() || null,
      phone: form.phone.trim() || null,
      functions: form.functions,
      primary_qualification: form.primary_qualification.trim() || null,
      qualification_date: form.qualification_date || null,
      weiterbildung_ue: form.weiterbildung_ue ? Number(form.weiterbildung_ue) : null,
      employment_date: form.employment_date || null,
    };
    try {
      if (editId != null) {
        await apiFetch(`/api/staff/${editId}`, { method: "PATCH", body: JSON.stringify(body) });
      } else {
        await apiFetch("/api/staff", { method: "POST", body: JSON.stringify(body) });
      }
      setFormOpen(false);
      load();
    } catch (err) {
      setFormError(err instanceof ApiRequestError ? err.detail : "Speichern fehlgeschlagen.");
    } finally {
      setSaving(false);
    }
  }

  async function remove(m: StaffMember) {
    if (!window.confirm(`„${m.first_name} ${m.last_name}" wirklich entfernen?`)) return;
    try {
      await apiFetch(`/api/staff/${m.id}`, { method: "DELETE" });
      load();
    } catch {
      setError("Löschen fehlgeschlagen.");
    }
  }

  if (loading) {
    return <div className="flex items-center gap-2 text-gray-500 text-sm"><Spinner size={16} /> Lädt …</div>;
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm text-gray-600">
          Pflegen Sie Ihren Personalstamm mit Funktionen &amp; Qualifikationen. Diese
          Angaben füllen Dokumente wie Qualifikationsmatrix, Organigramm und Dienstplan.
        </p>
        {canManage && (
          <Button size="sm" onClick={openCreate} className="shrink-0">+ Mitarbeiter:in</Button>
        )}
      </div>

      {error && <Alert tone="error">{error}</Alert>}

      {/* Formular */}
      {formOpen && (
        <form onSubmit={save} className="rounded-lg border border-petrol-200 bg-petrol-50/40 p-4 space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Input label="Vorname" value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} required />
            <Input label="Nachname" value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} required />
            <Input label="E-Mail" hint="optional" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            <Input label="Telefon" hint="optional" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1.5">Funktionen / Rollen</label>
            <div className="flex flex-wrap gap-1.5">
              {STAFF_FUNCTIONS.map((f) => {
                const on = form.functions.includes(f.key);
                return (
                  <button
                    key={f.key}
                    type="button"
                    onClick={() => toggleFn(f.key)}
                    className={`px-2.5 py-1 rounded-full border text-xs font-medium transition-colors ${
                      on
                        ? "bg-cta text-white border-cta"
                        : "bg-white text-gray-600 border-gray-300 hover:border-gray-400"
                    }`}
                  >
                    {f.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Input label="Qualifikation / Abschluss" hint="z. B. Exam. Pflegefachkraft" value={form.primary_qualification} onChange={(e) => setForm({ ...form, primary_qualification: e.target.value })} />
            <Input label="Qualifikation seit" type="date" value={form.qualification_date} onChange={(e) => setForm({ ...form, qualification_date: e.target.value })} />
            <Input label="Weiterbildung (UE-Stunden)" hint="z. B. 460 (Leitung) / 173 (Betreuungskraft)" type="number" min={0} value={form.weiterbildung_ue} onChange={(e) => setForm({ ...form, weiterbildung_ue: e.target.value })} />
            <Input label="Eintrittsdatum" type="date" value={form.employment_date} onChange={(e) => setForm({ ...form, employment_date: e.target.value })} />
          </div>

          {formError && <Alert tone="error">{formError}</Alert>}

          <div className="flex items-center gap-2">
            <Button type="submit" size="sm" loading={saving}>{editId != null ? "Speichern" : "Anlegen"}</Button>
            <Button type="button" size="sm" variant="secondary" onClick={() => setFormOpen(false)}>Abbrechen</Button>
          </div>
        </form>
      )}

      {/* Karten-Grid */}
      {staff.length === 0 ? (
        <EmptyState
          title="Noch keine Mitarbeitenden erfasst"
          description="Legen Sie Ihr Team an, um Dokumente automatisch korrekt zu befüllen."
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-3.5">
          {staff.map((m) => {
            const trainings = (m.training_history ?? []) as Training[];
            const expanded = expandedId === m.id;
            const initials = `${m.first_name.charAt(0)}${m.last_name.charAt(0)}`.toUpperCase() || "?";
            const since = m.qualification_date ? m.qualification_date.slice(0, 4) : null;
            const qualLine = [m.primary_qualification, since ? `seit ${since}` : null]
              .filter(Boolean)
              .join(" · ");
            return (
              <div
                key={m.id}
                className={`rounded-xl border border-gray-200 bg-white p-4 flex flex-col gap-3 ${
                  !m.is_active ? "opacity-60" : ""
                }`}
              >
                {/* Kopf: Avatar + Name + Aktionen */}
                <div className="flex items-start gap-3">
                  <div className="h-10 w-10 shrink-0 rounded-full bg-petrol-50 text-petrol-700 grid place-items-center font-bold text-sm">
                    {initials}
                  </div>
                  <div className="min-w-0">
                    <div className="font-semibold text-petrol-900 leading-tight truncate">
                      {m.first_name} {m.last_name}
                      {!m.is_active && (
                        <span className="ml-1.5 text-xs font-normal text-gray-400">(inaktiv)</span>
                      )}
                    </div>
                    {qualLine && <div className="text-xs text-gray-500 mt-0.5">{qualLine}</div>}
                  </div>
                  {canManage && (
                    <div className="ml-auto flex items-center gap-1 shrink-0">
                      <button
                        type="button"
                        onClick={() => openEdit(m)}
                        title="Bearbeiten"
                        aria-label={`${m.first_name} ${m.last_name} bearbeiten`}
                        className="h-8 w-8 grid place-items-center rounded-md border border-gray-200 bg-white text-gray-500 hover:bg-gray-50 hover:text-petrol-700 transition-colors"
                      >
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                          <path d="M11 4H5a2 2 0 00-2 2v13a2 2 0 002 2h13a2 2 0 002-2v-6" />
                          <path d="M18.5 2.5a2.1 2.1 0 013 3L12 15l-4 1 1-4z" />
                        </svg>
                      </button>
                      <button
                        type="button"
                        onClick={() => remove(m)}
                        title="Entfernen"
                        aria-label={`${m.first_name} ${m.last_name} entfernen`}
                        className="h-8 w-8 grid place-items-center rounded-md border border-gray-200 bg-white text-gray-500 hover:bg-red-50 hover:text-ampel-rot hover:border-red-200 transition-colors"
                      >
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                          <path d="M3 6h18M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2m2 0v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6" />
                          <path d="M10 11v6M14 11v6" />
                        </svg>
                      </button>
                    </div>
                  )}
                </div>

                {/* Funktions-Badges + UE */}
                <div className="flex flex-wrap items-center gap-1.5">
                  {m.functions.length === 0 ? (
                    <span className="text-xs text-gray-400">Keine Funktion hinterlegt</span>
                  ) : (
                    m.functions.map((f) => (
                      <Badge key={f} tone="petrol">{STAFF_FUNCTION_LABELS[f] ?? f}</Badge>
                    ))
                  )}
                  {m.weiterbildung_ue != null && (
                    <Badge tone="gray" className="tabular-nums">{m.weiterbildung_ue} UE</Badge>
                  )}
                </div>

                {/* Fortbildungen */}
                {canManage && (
                  <div className="border-t border-gray-100 pt-2.5">
                    <button
                      type="button"
                      onClick={() => setExpandedId(expanded ? null : m.id)}
                      className="text-petrol-700 hover:underline text-xs font-medium"
                    >
                      {expanded
                        ? "Fortbildungen ▲"
                        : `Fortbildungen${trainings.length ? ` (${trainings.length})` : ""} ▾`}
                    </button>
                    {expanded && (
                      <div className="mt-3 space-y-3">
                        <div className="rounded-lg bg-petrol-50/40 p-3">
                          <TrainingCertificates staff={m} />
                        </div>
                        {canManage && (
                          <div className="rounded-lg bg-amber-50/40 p-3">
                            <BestellungSection staff={m} onBestellt={load} />
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

/**
 * Fortbildungen einer Mitarbeiterin / eines Mitarbeiters mit der Möglichkeit,
 * je Eintrag ein Teilnahmebescheinigungs-PDF zu erzeugen. Das Zertifikat wird
 * serverseitig als Dokument abgelegt und erscheint automatisch im
 * Fortbildungsnachweis-Slot der Prüfungsmappe. Zusätzlich kann ad hoc eine
 * Fortbildung erfasst und sofort bescheinigt werden.
 */
function TrainingCertificates({ staff }: { staff: StaffMember }) {
  const trainings = (staff.training_history ?? []) as Training[];
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  // Auswahl: Historie-Eintrag (Index) ODER Ad-hoc (null = Ad-hoc-Felder nutzen)
  const [selectedIdx, setSelectedIdx] = useState<number | null>(null);
  const [formOpen, setFormOpen] = useState(false);

  // Ad-hoc-Fortbildung (ohne dauerhafte Speicherung in der Historie)
  const [theme, setTheme] = useState("");
  const [date, setDate] = useState("");
  const [hours, setHours] = useState("");

  // A6-Härtung: Bescheinigung nur mit Referent:in, Inhalten und aktiver
  // Durchführungs-Bestätigung (Backend antwortet sonst 422).
  const [referent, setReferent] = useState("");
  const [inhalte, setInhalte] = useState("");
  const [bestaetigt, setBestaetigt] = useState(false);

  function openFor(idx: number | null) {
    setSelectedIdx(idx);
    setFormOpen(true);
    setDone(null);
    setErr(null);
  }

  async function submitCert(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    if (selectedIdx === null && !theme.trim()) {
      setErr("Bitte ein Thema angeben.");
      return;
    }
    if (referent.trim().length < 2) {
      setErr("Bitte Referent:in / durchführende Person angeben.");
      return;
    }
    if (inhalte.trim().length < 10) {
      setErr("Bitte die vermittelten Inhalte kurz beschreiben (mind. 10 Zeichen).");
      return;
    }
    if (!bestaetigt) {
      setErr("Bitte die Durchführung der Fortbildung aktiv bestätigen.");
      return;
    }
    const base =
      selectedIdx !== null
        ? { training_index: selectedIdx }
        : { theme: theme.trim(), date: date || null, hours: hours ? Number(hours) : null };
    setBusy(true);
    setDone(null);
    try {
      const doc = await apiFetch<{ title: string }>(`/api/staff/${staff.id}/certificate`, {
        method: "POST",
        body: JSON.stringify({
          ...base,
          referent: referent.trim(),
          inhalte: inhalte.trim(),
          bestaetigung: true,
        }),
      });
      setDone(doc.title);
      setFormOpen(false);
      setSelectedIdx(null);
      setTheme("");
      setDate("");
      setHours("");
      setReferent("");
      setInhalte("");
      setBestaetigt(false);
    } catch (e) {
      setErr(e instanceof ApiRequestError ? e.detail : "Zertifikat konnte nicht erstellt werden.");
    } finally {
      setBusy(false);
    }
  }

  const selectedTraining = selectedIdx !== null ? trainings[selectedIdx] : null;

  return (
    <div className="space-y-3">
      <p className="text-xs font-medium text-gray-700">Fortbildungen & Zertifikate</p>

      {done && (
        <Alert tone="success">
          „{done}" wurde erstellt und in der{" "}
          <Link href="/dokumente" className="underline font-medium">Prüfungsmappe (Dokumente)</Link>{" "}
          hinterlegt.
        </Alert>
      )}
      {err && <Alert tone="error">{err}</Alert>}

      {trainings.length === 0 ? (
        <p className="text-xs text-gray-500">Keine Fortbildungen in der Historie hinterlegt.</p>
      ) : (
        <ul className="space-y-1.5">
          {trainings.map((t, i) => (
            <li key={i} className="flex items-center justify-between gap-3 text-sm bg-white rounded border border-gray-200 px-3 py-2">
              <span className="text-gray-700">
                <span className="font-medium">{t.theme ?? "—"}</span>
                {t.date && <span className="text-gray-500"> · {t.date}</span>}
                {t.hours != null && <span className="text-gray-500"> · {t.hours} UE</span>}
              </span>
              <Button size="sm" variant="secondary" onClick={() => openFor(i)}>
                Bescheinigen …
              </Button>
            </li>
          ))}
        </ul>
      )}

      {!formOpen && (
        <Button size="sm" variant="secondary" onClick={() => openFor(null)}>
          Weitere Fortbildung bescheinigen …
        </Button>
      )}

      {formOpen && (
        <form onSubmit={submitCert} className="rounded border border-gray-200 bg-white p-3 space-y-2">
          <p className="text-xs text-gray-600">
            {selectedTraining
              ? <>Bescheinigung für: <span className="font-medium">{selectedTraining.theme ?? "—"}</span></>
              : "Weitere Fortbildung bescheinigen:"}
          </p>
          {selectedIdx === null && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <Input label="Thema" value={theme} onChange={(e) => setTheme(e.target.value)} />
              <Input label="Datum" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
              <Input label="Umfang (UE)" hint="optional" type="number" min={0} value={hours} onChange={(e) => setHours(e.target.value)} />
            </div>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <Input
              label="Referent:in / durchgeführt von"
              value={referent}
              onChange={(e) => setReferent(e.target.value)}
              placeholder="z. B. PDL M. Muster"
            />
            <Input
              label="Vermittelte Inhalte"
              value={inhalte}
              onChange={(e) => setInhalte(e.target.value)}
              placeholder="Stichpunkte, z. B. Händehygiene, PSA, Dokumentation"
            />
          </div>
          <label className="flex items-start gap-2 text-xs text-gray-700">
            <input
              type="checkbox"
              checked={bestaetigt}
              onChange={(e) => setBestaetigt(e.target.checked)}
              className="mt-0.5"
            />
            <span>
              Ich bestätige, dass diese Fortbildung/Unterweisung wie angegeben durchgeführt
              wurde. Die Bestätigung wird im Audit-Protokoll festgehalten.
            </span>
          </label>
          <div className="flex items-center gap-2">
            <Button type="submit" size="sm" loading={busy}>Bescheinigung erstellen</Button>
            <Button type="button" size="sm" variant="secondary" onClick={() => setFormOpen(false)}>
              Abbrechen
            </Button>
          </div>
        </form>
      )}
    </div>
  );
}


interface BestellungsRolle {
  key: string;
  titel: string;
  rechtsgrundlage: string;
  aufgaben: string[];
  quali_hinweis: string;
}

/**
 * Bestellungsurkunden-Generator (B5): "Funktion bestellen" je Mitarbeiter:in.
 *
 * 8-Rollen-Allowlist vom Backend (/api/bestellungen/rollen); die Urkunde wird
 * serverseitig erzeugt, landet gelenkt im Mappen-Slot qb5.bestellungen_beauftragte
 * und synct staff.functions + Profil-Fact. Quali-Check ist eine Warnung mit
 * Bestätigungspflicht — keine harte Sperre, aber kein Ein-Klick.
 * Nur Inhaber:innen (Backend erzwingt das; QMB sehen 403).
 */
function BestellungSection({ staff, onBestellt }: { staff: StaffMember; onBestellt: () => void }) {
  const [rollen, setRollen] = useState<BestellungsRolle[]>([]);
  const [open, setOpen] = useState(false);
  const [rolle, setRolle] = useState<string>("");
  const [qualiOk, setQualiOk] = useState(false);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!open || rollen.length > 0) return;
    apiFetch<BestellungsRolle[]>("/api/bestellungen/rollen")
      .then(setRollen)
      .catch(() => setErr("Rollenliste konnte nicht geladen werden."));
  }, [open, rollen.length]);

  const aktiveRolle = rollen.find((r) => r.key === rolle) ?? null;

  async function bestellen(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    if (!rolle) {
      setErr("Bitte eine Rolle wählen.");
      return;
    }
    if (!qualiOk) {
      setErr("Bitte die Eignungs-/Qualifikationsprüfung bestätigen.");
      return;
    }
    setBusy(true);
    setDone(null);
    try {
      const doc = await apiFetch<{ title: string }>("/api/bestellungen", {
        method: "POST",
        body: JSON.stringify({ staff_id: staff.id, rolle, quali_bestaetigt: true }),
      });
      setDone(doc.title);
      setOpen(false);
      setRolle("");
      setQualiOk(false);
      onBestellt();
    } catch (e) {
      setErr(
        e instanceof ApiRequestError
          ? e.status === 403
            ? "Bestellungen sind der Inhaberin / dem Inhaber vorbehalten."
            : e.detail
          : "Bestellung konnte nicht erstellt werden.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-2">
      <p className="text-xs font-medium text-gray-700">Funktion bestellen (Urkunde)</p>

      {done && (
        <Alert tone="success">
          „{done}" wurde erstellt und in der{" "}
          <Link href="/dokumente" className="underline font-medium">Prüfungsmappe</Link>{" "}
          (QB5 · Bestellungen der Beauftragten) hinterlegt.
        </Alert>
      )}
      {err && <Alert tone="error">{err}</Alert>}

      {!open ? (
        <Button size="sm" variant="secondary" onClick={() => setOpen(true)}>
          Funktion bestellen …
        </Button>
      ) : (
        <form onSubmit={bestellen} className="rounded border border-gray-200 bg-white p-3 space-y-2">
          <label className="block text-xs font-medium text-gray-700">
            Rolle
            <select
              value={rolle}
              onChange={(e) => {
                setRolle(e.target.value);
                setQualiOk(false);
              }}
              className="mt-1 block w-full rounded border border-gray-300 px-2 py-1.5 text-sm"
            >
              <option value="">— Rolle wählen —</option>
              {rollen.map((r) => (
                <option key={r.key} value={r.key}>
                  {r.titel}
                </option>
              ))}
            </select>
          </label>

          {aktiveRolle && (
            <div className="rounded bg-amber-50 border border-amber-200 px-3 py-2 text-xs text-amber-900 space-y-1">
              <p>
                <span className="font-semibold">Rechtsgrundlage:</span> {aktiveRolle.rechtsgrundlage}
              </p>
              <p>
                <span className="font-semibold">Qualifikations-Hinweis:</span> {aktiveRolle.quali_hinweis}
              </p>
            </div>
          )}

          <label className="flex items-start gap-2 text-xs text-gray-700">
            <input
              type="checkbox"
              checked={qualiOk}
              onChange={(e) => setQualiOk(e.target.checked)}
              className="mt-0.5"
            />
            <span>
              Ich habe die Eignung und Qualifikation für diese Rolle geprüft. Die
              Bestätigung wird im Audit-Protokoll festgehalten.
            </span>
          </label>

          <div className="flex items-center gap-2">
            <Button type="submit" size="sm" loading={busy}>Urkunde erstellen</Button>
            <Button type="button" size="sm" variant="secondary" onClick={() => setOpen(false)}>
              Abbrechen
            </Button>
          </div>
        </form>
      )}
    </div>
  );
}
