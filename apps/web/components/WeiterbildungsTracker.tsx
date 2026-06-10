"use client";

/**
 * Weiterbildungs-Tracker fuer eine/n Mitarbeiter:in (Issue #275).
 *
 * Wird im Mitarbeiter-Detail eingebunden. Listet alle Pflicht-Weiterbildungen
 * (Erste-Hilfe, Hygiene, Brandschutz, Datenschutz, sonstige) der Person,
 * markiert abgelaufene/bald ablaufende Eintraege farblich und bietet ein
 * Inline-Formular fuer Anlegen + Edit.
 *
 * Schreibzugriff (POST/PUT/DELETE) ist im Backend auf inhaber/qmb beschraenkt
 * — die UI versteckt die Buttons fuer andere Rollen via ``canManage``.
 */

import { useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import {
  Alert,
  Badge,
  Button,
  EmptyState,
  Input,
  Select,
  Spinner,
} from "@/components/ui";
import {
  WEITERBILDUNGS_TYP_LABELS,
  type Weiterbildung,
  type WeiterbildungsTyp,
} from "@/lib/weiterbildung-types";

const TYP_KEYS: WeiterbildungsTyp[] = [
  "erste-hilfe",
  "hygiene",
  "brandschutz",
  "datenschutz",
  "sonstige",
];

interface FormState {
  weiterbildungs_typ: WeiterbildungsTyp;
  absolviert_am: string;
  gueltig_bis: string;
  nachweis_datei_url: string;
  notiz: string;
}

const EMPTY: FormState = {
  weiterbildungs_typ: "erste-hilfe",
  absolviert_am: "",
  gueltig_bis: "",
  nachweis_datei_url: "",
  notiz: "",
};

interface Props {
  mitarbeiterId: number;
  canManage: boolean;
}

/** Tage bis Ablauf — negativ = bereits abgelaufen. */
function daysUntil(iso: string): number {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const target = new Date(iso);
  target.setHours(0, 0, 0, 0);
  const diff = target.getTime() - today.getTime();
  return Math.round(diff / (1000 * 60 * 60 * 24));
}

function statusTone(days: number): {
  tone: "petrol" | "red" | "orange" | "gray";
  label: string;
} {
  if (days < 0) return { tone: "red", label: `${Math.abs(days)} Tage abgelaufen` };
  if (days <= 30) return { tone: "orange", label: `in ${days} Tagen faellig` };
  if (days <= 90) return { tone: "petrol", label: `in ${days} Tagen faellig` };
  return { tone: "gray", label: `gueltig bis ${days} Tage` };
}

export function WeiterbildungsTracker({ mitarbeiterId, canManage }: Props) {
  const [items, setItems] = useState<Weiterbildung[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [formOpen, setFormOpen] = useState(false);
  const [editId, setEditId] = useState<number | null>(null);
  const [form, setForm] = useState<FormState>(EMPTY);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  function load() {
    setLoading(true);
    apiFetch<Weiterbildung[]>(
      `/api/weiterbildungen?mitarbeiter_id=${mitarbeiterId}`,
    )
      .then(setItems)
      .catch(() => setError("Weiterbildungen konnten nicht geladen werden."))
      .finally(() => setLoading(false));
  }

  useEffect(load, [mitarbeiterId]);

  function openCreate() {
    setEditId(null);
    setForm(EMPTY);
    setFormError(null);
    setFormOpen(true);
  }

  function openEdit(w: Weiterbildung) {
    setEditId(w.id);
    setForm({
      weiterbildungs_typ: w.weiterbildungs_typ,
      absolviert_am: w.absolviert_am,
      gueltig_bis: w.gueltig_bis,
      nachweis_datei_url: w.nachweis_datei_url ?? "",
      notiz: w.notiz ?? "",
    });
    setFormError(null);
    setFormOpen(true);
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setFormError(null);
    const body = {
      mitarbeiter_id: mitarbeiterId,
      weiterbildungs_typ: form.weiterbildungs_typ,
      absolviert_am: form.absolviert_am,
      gueltig_bis: form.gueltig_bis,
      nachweis_datei_url: form.nachweis_datei_url.trim() || null,
      notiz: form.notiz.trim() || null,
    };
    try {
      if (editId != null) {
        // PUT erlaubt keine mitarbeiter_id-Aenderung — extrahieren.
        const { mitarbeiter_id: _ignore, ...patch } = body;
        await apiFetch(`/api/weiterbildungen/${editId}`, {
          method: "PUT",
          body: JSON.stringify(patch),
        });
      } else {
        await apiFetch("/api/weiterbildungen", {
          method: "POST",
          body: JSON.stringify(body),
        });
      }
      setFormOpen(false);
      load();
    } catch (err) {
      setFormError(
        err instanceof ApiRequestError ? err.detail : "Speichern fehlgeschlagen.",
      );
    } finally {
      setSaving(false);
    }
  }

  async function remove(w: Weiterbildung) {
    if (
      !window.confirm(
        `Weiterbildung „${WEITERBILDUNGS_TYP_LABELS[w.weiterbildungs_typ]}" wirklich loeschen?`,
      )
    )
      return;
    try {
      await apiFetch(`/api/weiterbildungen/${w.id}`, { method: "DELETE" });
      load();
    } catch {
      setError("Loeschen fehlgeschlagen.");
    }
  }

  if (loading) {
    return (
      <div className="flex items-center gap-2 text-gray-500 text-sm">
        <Spinner size={16} /> Laedt …
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm text-gray-600">
          Jaehrliche Pflicht-Weiterbildungen (Erste-Hilfe, Hygiene, Brandschutz,
          Datenschutz) — Cockpit alarmiert ab 30 Tagen vor Ablauf.
        </p>
        {canManage && (
          <Button size="sm" onClick={openCreate} className="shrink-0">
            + Eintrag
          </Button>
        )}
      </div>

      {error && <Alert tone="error">{error}</Alert>}

      {formOpen && (
        <form
          onSubmit={save}
          className="rounded-lg border border-petrol-200 bg-petrol-50/40 p-4 space-y-3"
        >
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Select
              label="Typ"
              value={form.weiterbildungs_typ}
              onChange={(e) =>
                setForm({
                  ...form,
                  weiterbildungs_typ: e.target.value as WeiterbildungsTyp,
                })
              }
              required
            >
              {TYP_KEYS.map((k) => (
                <option key={k} value={k}>
                  {WEITERBILDUNGS_TYP_LABELS[k]}
                </option>
              ))}
            </Select>
            <div />
            <Input
              label="Absolviert am"
              type="date"
              value={form.absolviert_am}
              onChange={(e) =>
                setForm({ ...form, absolviert_am: e.target.value })
              }
              required
            />
            <Input
              label="Gueltig bis"
              type="date"
              value={form.gueltig_bis}
              onChange={(e) =>
                setForm({ ...form, gueltig_bis: e.target.value })
              }
              required
            />
            <Input
              label={
                form.weiterbildungs_typ === "erste-hilfe" || form.weiterbildungs_typ === "brandschutz"
                  ? "Nachweis (URL/Pfad) — erforderlich"
                  : "Nachweis (URL/Pfad, optional)"
              }
              value={form.nachweis_datei_url}
              onChange={(e) =>
                setForm({ ...form, nachweis_datei_url: e.target.value })
              }
            />
            <Input
              label="Notiz (optional)"
              value={form.notiz}
              onChange={(e) => setForm({ ...form, notiz: e.target.value })}
            />
          </div>

          {(form.weiterbildungs_typ === "erste-hilfe" || form.weiterbildungs_typ === "brandschutz") && (
            <p className="text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded px-3 py-2">
              Ersthelfer- und Brandschutzhelfer-Ausbildungen werden von ermächtigten
              externen Stellen bescheinigt (DGUV V1 § 26 / ASR A2.2). Bitte den
              Original-Nachweis hochladen bzw. verlinken — eine interne
              Selbstbescheinigung genügt dem MD nicht.
            </p>
          )}

          {formError && <Alert tone="error">{formError}</Alert>}

          <div className="flex items-center gap-2">
            <Button type="submit" size="sm" loading={saving}>
              {editId != null ? "Speichern" : "Anlegen"}
            </Button>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={() => setFormOpen(false)}
            >
              Abbrechen
            </Button>
          </div>
        </form>
      )}

      {items.length === 0 ? (
        <EmptyState
          title="Noch keine Weiterbildungen erfasst"
          description="Legen Sie z. B. den juengsten Erste-Hilfe-Kurs an, damit das Cockpit rechtzeitig alarmiert."
        />
      ) : (
        <div className="space-y-2">
          {items.map((w) => {
            const days = daysUntil(w.gueltig_bis);
            const st = statusTone(days);
            return (
              <div
                key={w.id}
                className="flex items-start gap-3 rounded-lg border border-gray-200 bg-white p-3"
              >
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-semibold text-petrol-900">
                      {WEITERBILDUNGS_TYP_LABELS[w.weiterbildungs_typ]}
                    </span>
                    <Badge tone={st.tone}>{st.label}</Badge>
                  </div>
                  <div className="text-xs text-gray-500 mt-1">
                    Absolviert am {w.absolviert_am} · gueltig bis {w.gueltig_bis}
                  </div>
                  {w.notiz && (
                    <div className="text-xs text-gray-600 mt-1">{w.notiz}</div>
                  )}
                  {w.nachweis_datei_url && (
                    <a
                      href={w.nachweis_datei_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs text-petrol-700 hover:underline"
                    >
                      Nachweis oeffnen
                    </a>
                  )}
                </div>
                {canManage && (
                  <div className="flex items-center gap-1 shrink-0">
                    <button
                      type="button"
                      onClick={() => openEdit(w)}
                      title="Bearbeiten"
                      className="h-8 w-8 grid place-items-center rounded-md border border-gray-200 bg-white text-gray-500 hover:text-petrol-700"
                    >
                      <svg
                        width="14"
                        height="14"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                      >
                        <path d="M11 4H5a2 2 0 00-2 2v13a2 2 0 002 2h13a2 2 0 002-2v-6" />
                        <path d="M18.5 2.5a2.1 2.1 0 013 3L12 15l-4 1 1-4z" />
                      </svg>
                    </button>
                    <button
                      type="button"
                      onClick={() => remove(w)}
                      title="Loeschen"
                      className="h-8 w-8 grid place-items-center rounded-md border border-gray-200 bg-white text-gray-500 hover:text-ampel-rot"
                    >
                      <svg
                        width="14"
                        height="14"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                      >
                        <path d="M3 6h18M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2m2 0v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6" />
                        <path d="M10 11v6M14 11v6" />
                      </svg>
                    </button>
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
