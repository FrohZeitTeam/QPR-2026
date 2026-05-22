"use client";

import { useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Button, Input, Badge, Alert, Spinner, EmptyState } from "@/components/ui";
import { STAFF_FUNCTIONS, STAFF_FUNCTION_LABELS } from "@/lib/types";
import type { StaffMember } from "@/lib/types";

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

      {/* Liste */}
      {staff.length === 0 ? (
        <EmptyState
          title="Noch keine Mitarbeitenden erfasst"
          description="Legen Sie Ihr Team an, um Dokumente automatisch korrekt zu befüllen."
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-100 text-left text-gray-600">
                <th className="py-2 pr-4 font-medium">Name</th>
                <th className="py-2 pr-4 font-medium">Funktionen</th>
                <th className="py-2 pr-4 font-medium">Qualifikation</th>
                <th className="py-2 pr-4 font-medium tabular-nums">UE</th>
                {canManage && <th className="py-2 font-medium">Aktionen</th>}
              </tr>
            </thead>
            <tbody>
              {staff.map((m) => (
                <tr key={m.id} className="border-b border-gray-50 last:border-0 align-top">
                  <td className="py-2 pr-4 text-gray-800 whitespace-nowrap">
                    {m.first_name} {m.last_name}
                    {!m.is_active && <span className="ml-1 text-xs text-gray-400">(inaktiv)</span>}
                  </td>
                  <td className="py-2 pr-4">
                    <div className="flex flex-wrap gap-1">
                      {m.functions.length === 0 ? (
                        <span className="text-gray-400">—</span>
                      ) : (
                        m.functions.map((f) => (
                          <Badge key={f} tone="petrol">{STAFF_FUNCTION_LABELS[f] ?? f}</Badge>
                        ))
                      )}
                    </div>
                  </td>
                  <td className="py-2 pr-4 text-gray-600">{m.primary_qualification ?? "—"}</td>
                  <td className="py-2 pr-4 text-gray-600 tabular-nums">{m.weiterbildung_ue ?? "—"}</td>
                  {canManage && (
                    <td className="py-2 whitespace-nowrap">
                      <button onClick={() => openEdit(m)} className="text-petrol-700 hover:underline text-xs mr-3">Bearbeiten</button>
                      <button onClick={() => remove(m)} className="text-ampel-rot hover:underline text-xs">Entfernen</button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
