"use client";

import { useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type {
  DigestKind,
  DigestPreviewResponse,
  DigestSettingsResponse,
  DigestSubscription,
} from "@/lib/types";
import {
  Alert,
  Badge,
  Button,
  Select,
  Spinner,
} from "@/components/ui";

// ─── Labels ───────────────────────────────────────────────────────────────────

const KIND_LABELS: Record<DigestKind, { title: string; description: string; freq: string }> = {
  weekly_overview: {
    title: "Wöchentlicher QM-Überblick",
    description:
      "Jede Woche eine E-Mail mit ablaufenden Dokumenten, offenen Maßnahmen und Fortbildungshinweisen. Auch bei „alles grün" — schafft Vertrauen.",
    freq: "Wöchentlich",
  },
  training_guard: {
    title: "Fortbildungs-Wächter",
    description:
      "Benachrichtigung bei fehlenden Jahres-Fortbildungsstunden, ablaufenden Zusatzqualifikationen und überfälligen Pflichtbelehrungen.",
    freq: "Wöchentlich",
  },
  event_routine_weekly: {
    title: "Maßnahmen-Reminder",
    description:
      "Wöchentliche Liste offener und überfälliger Maßnahmen aus dem Ereignis-/Risikoprotokoll.",
    freq: "Wöchentlich",
  },
  event_routine_monthly: {
    title: "Monats-Auswertung Ereignisse",
    description:
      "Monatliche Häufigkeits- und Trendauswertung Ihrer Ereignisse (CIRS-/QB5.6.3-Pflicht). Mit Link zum Dokumentengenerator.",
    freq: "Monatlich (1. des Monats)",
  },
};

const WEEKDAY_LABELS: Record<number, string> = {
  0: "Montag",
  1: "Dienstag",
  2: "Mittwoch",
  3: "Donnerstag",
  4: "Freitag",
  5: "Samstag",
  6: "Sonntag",
};

const ROLE_OPTIONS = [
  { value: "inhaber,qmb", label: "Inhaber + QMB (Standard)" },
  { value: "inhaber", label: "Nur Inhaber" },
  { value: "qmb", label: "Nur QMB" },
];

const ALL_KINDS: DigestKind[] = [
  "weekly_overview",
  "training_guard",
  "event_routine_weekly",
  "event_routine_monthly",
];

// ─── Vorschau-Modal ───────────────────────────────────────────────────────────

function PreviewModal({
  kind,
  onClose,
}: {
  kind: DigestKind;
  onClose: () => void;
}) {
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<DigestPreviewResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const [sendMsg, setSendMsg] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<DigestPreviewResponse>(`/api/digest/preview?kind=${kind}`)
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Fehler beim Laden."))
      .finally(() => setLoading(false));
  }, [kind]);

  async function handleSendTest() {
    setSending(true);
    setSendMsg(null);
    try {
      const res = await apiFetch<{ sent: boolean; to: string; note: string }>(
        `/api/digest/send-test?kind=${kind}`,
        { method: "POST" }
      );
      setSendMsg(
        res.sent
          ? `E-Mail gesendet an ${res.to}`
          : `Kein SMTP konfiguriert — Vorschau nur lokal. (${res.note})`
      );
    } catch (e) {
      setSendMsg(
        e instanceof ApiRequestError ? e.detail : e instanceof Error ? e.message : "Fehler."
      );
    } finally {
      setSending(false);
    }
  }

  const label = KIND_LABELS[kind];

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="digest-preview-title"
    >
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-2xl flex flex-col max-h-[90vh]">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-100 shrink-0">
          <h3 id="digest-preview-title" className="font-semibold text-gray-800 text-base">
            Vorschau: {label.title}
          </h3>
          <button
            type="button"
            onClick={onClose}
            aria-label="Schließen"
            className="p-1 rounded hover:bg-gray-100 text-gray-400 hover:text-gray-600 transition-colors"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="overflow-y-auto flex-1 px-6 py-4">
          {loading && (
            <p className="flex items-center gap-2 text-sm text-gray-500">
              <Spinner size={16} className="text-cta" /> Wird geladen …
            </p>
          )}
          {error && <Alert tone="error">{error}</Alert>}
          {data && (
            <div className="space-y-4">
              <div className="flex items-center gap-2 flex-wrap">
                <Badge tone={data.item_count > 0 ? "yellow" : "green"}>
                  {data.item_count > 0 ? `${data.item_count} Einträge` : "Alles grün"}
                </Badge>
                <span className="text-xs text-gray-400">Zeitraum: {data.period_key}</span>
              </div>
              {data.rows.length === 0 ? (
                <p className="text-sm text-green-700 font-medium">
                  ✅ Kein Handlungsbedarf — dieser Digest wäre leer.
                </p>
              ) : (
                <ul className="space-y-2">
                  {data.rows.map((row, i) => (
                    <li
                      key={i}
                      className="text-sm text-gray-700 rounded-lg bg-gray-50 px-4 py-2 border border-gray-100"
                    >
                      <span className="font-medium text-gray-500 text-xs uppercase mr-2">
                        {row.category}
                      </span>
                      {row.text}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>

        <div className="px-6 py-4 border-t border-gray-100 flex flex-wrap items-center gap-3 shrink-0">
          <Button
            type="button"
            variant="secondary"
            onClick={handleSendTest}
            loading={sending}
            disabled={loading || !!error}
          >
            {sending ? "Wird gesendet …" : "Test an mich senden"}
          </Button>
          <Button type="button" variant="secondary" onClick={onClose}>
            Schließen
          </Button>
          {sendMsg && (
            <span className="text-sm text-gray-600" role="status" aria-live="polite">
              {sendMsg}
            </span>
          )}
        </div>
      </div>
    </div>
  );
}

// ─── Haupt-Komponente ─────────────────────────────────────────────────────────

export function DigestSettings({ isInhaberOrQmb }: { isInhaberOrQmb: boolean }) {
  const [subs, setSubs] = useState<DigestSubscription[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [saveMsg, setSaveMsg] = useState<string | null>(null);
  const [previewKind, setPreviewKind] = useState<DigestKind | null>(null);

  // Lokale Edit-Kopie (map kind → sub)
  const [local, setLocal] = useState<Record<DigestKind, DigestSubscription>>({} as never);

  function load() {
    setLoading(true);
    setError(null);
    apiFetch<DigestSettingsResponse>("/api/digest/settings")
      .then((resp) => {
        setSubs(resp.subscriptions);
        const m: Record<DigestKind, DigestSubscription> = {} as never;
        for (const s of resp.subscriptions) {
          m[s.digest_kind] = { ...s };
        }
        // Defaults für fehlende Kinds
        for (const k of ALL_KINDS) {
          if (!m[k]) {
            m[k] = {
              digest_kind: k,
              enabled: true,
              weekday: null,
              recipients_role: "inhaber,qmb",
              updated_at: new Date().toISOString(),
            };
          }
        }
        setLocal(m);
      })
      .catch((e) =>
        setError(e instanceof ApiRequestError ? e.detail : e instanceof Error ? e.message : "Fehler.")
      )
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  function toggleKind(kind: DigestKind) {
    setLocal((prev) => ({
      ...prev,
      [kind]: { ...prev[kind], enabled: !prev[kind].enabled },
    }));
  }

  function setWeekday(kind: DigestKind, val: string) {
    const wd = val === "" ? null : parseInt(val, 10);
    setLocal((prev) => ({ ...prev, [kind]: { ...prev[kind], weekday: wd } }));
  }

  function setRole(kind: DigestKind, val: string) {
    setLocal((prev) => ({ ...prev, [kind]: { ...prev[kind], recipients_role: val } }));
  }

  async function handleSave() {
    setSaving(true);
    setSaveMsg(null);
    try {
      await apiFetch<DigestSettingsResponse>("/api/digest/settings", {
        method: "PUT",
        body: JSON.stringify({
          subscriptions: ALL_KINDS.map((k) => ({
            digest_kind: k,
            enabled: local[k]?.enabled ?? true,
            weekday: local[k]?.weekday ?? null,
            recipients_role: local[k]?.recipients_role ?? "inhaber,qmb",
          })),
        }),
      });
      setSaveMsg("Einstellungen gespeichert.");
      load();
    } catch (e) {
      setSaveMsg(
        e instanceof ApiRequestError ? e.detail : e instanceof Error ? e.message : "Fehler."
      );
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <p className="flex items-center gap-2 text-sm text-gray-500">
        <Spinner size={16} className="text-cta" /> Wird geladen …
      </p>
    );
  }

  if (error) {
    return <Alert tone="error">{error}</Alert>;
  }

  return (
    <>
      {previewKind && (
        <PreviewModal kind={previewKind} onClose={() => setPreviewKind(null)} />
      )}

      <div className="space-y-4">
        <p className="text-sm text-gray-500">
          Legen Sie fest, welche automatischen QM-Digests Sie erhalten. Alle Digests
          werden als E-Mail an die gewählten Rollen versendet. Abmeldung jederzeit
          über den Link in der Mail oder hier.
        </p>

        {ALL_KINDS.map((kind) => {
          const info = KIND_LABELS[kind];
          const sub = local[kind];
          if (!sub) return null;
          const isWeekly = kind !== "event_routine_monthly";

          return (
            <div
              key={kind}
              className={`rounded-lg border px-4 py-4 space-y-3 ${
                sub.enabled ? "border-gray-200 bg-white" : "border-gray-100 bg-gray-50"
              }`}
            >
              {/* Kopfzeile */}
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-sm font-medium text-gray-800">{info.title}</span>
                    <Badge tone="gray">{info.freq}</Badge>
                    {sub.enabled ? (
                      <Badge tone="green" dot>Aktiv</Badge>
                    ) : (
                      <Badge tone="gray" dot>Deaktiviert</Badge>
                    )}
                  </div>
                  <p className="text-xs text-gray-500 mt-1">{info.description}</p>
                </div>

                {/* Toggle */}
                {isInhaberOrQmb && (
                  <button
                    type="button"
                    role="switch"
                    aria-checked={sub.enabled}
                    onClick={() => toggleKind(kind)}
                    className={`relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-cta focus:ring-offset-2 ${
                      sub.enabled ? "bg-cta" : "bg-gray-200"
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${
                        sub.enabled ? "translate-x-6" : "translate-x-1"
                      }`}
                    />
                  </button>
                )}
              </div>

              {/* Detail-Einstellungen (nur wenn aktiv und berechtigt) */}
              {sub.enabled && isInhaberOrQmb && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
                  {/* Versandtag (nur für Wochenjobs) */}
                  {isWeekly && (
                    <Select
                      label="Versandtag"
                      value={sub.weekday !== null ? String(sub.weekday) : ""}
                      onChange={(e) => setWeekday(kind, e.target.value)}
                    >
                      <option value="">Standard (Montag)</option>
                      {Object.entries(WEEKDAY_LABELS).map(([val, label]) => (
                        <option key={val} value={val}>
                          {label}
                        </option>
                      ))}
                    </Select>
                  )}

                  {/* Empfänger-Rollen */}
                  <Select
                    label="Empfänger"
                    value={sub.recipients_role}
                    onChange={(e) => setRole(kind, e.target.value)}
                  >
                    {ROLE_OPTIONS.map((o) => (
                      <option key={o.value} value={o.value}>
                        {o.label}
                      </option>
                    ))}
                  </Select>
                </div>
              )}

              {/* Vorschau-Button */}
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  onClick={() => setPreviewKind(kind)}
                >
                  Vorschau
                </Button>
              </div>
            </div>
          );
        })}

        {/* Speichern */}
        {isInhaberOrQmb && (
          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Button type="button" onClick={handleSave} loading={saving}>
              {saving ? "Wird gespeichert …" : "Einstellungen speichern"}
            </Button>
            {saveMsg && (
              <span
                className={`text-sm ${
                  saveMsg.includes("Fehler") ? "text-ampel-rot" : "text-green-700"
                }`}
                role="status"
                aria-live="polite"
              >
                {saveMsg}
              </span>
            )}
          </div>
        )}
      </div>
    </>
  );
}
