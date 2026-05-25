"use client";

import { useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { CaseChain, CaseSignal, ChainGlied } from "@/lib/types";
import { GLIEDER, SIGNAL_DOT, SIGNAL_LABEL, SIGNAL_OPTIONS } from "./constants";
import { Alert, controlClass } from "@/components/ui";

interface ChainStrandProps {
  token: string;
  chain: CaseChain;
  onChanged: () => void;
}

// Ein „Bruch" liegt vor, wenn ein belegtes Glied (stark/teil) von einem offenen
// Glied gefolgt wird — visuell als roter Übergang markiert.
function isBreak(prev: CaseSignal | undefined, cur: CaseSignal | undefined): boolean {
  const belegt = prev === "stark" || prev === "teil";
  return belegt && cur === "offen";
}

export function ChainStrand({ token, chain, onChanged }: ChainStrandProps) {
  const [editing, setEditing] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const byGlied = new Map<string, ChainGlied>();
  chain.glieder.forEach((g) => byGlied.set(g.glied_intern, g));

  async function setSignal(gliedKey: string, signal: CaseSignal) {
    setSaving(true);
    setError(null);
    try {
      await apiFetch(`/api/cases/${token}/chain/${chain.aspect_code}/${gliedKey}`, {
        method: "PUT",
        body: JSON.stringify({
          qb_key: chain.qb_key,
          signal,
        }),
      });
      setEditing(null);
      onChanged();
    } catch (err) {
      setError(
        err instanceof ApiRequestError ? err.detail : "Fehler beim Speichern.",
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="border border-gray-200 rounded-lg p-4 bg-white">
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm font-semibold text-gray-700">
          {chain.qb_key} · {chain.aspect_code}
        </span>
      </div>

      <div className="flex flex-wrap items-stretch gap-2">
        {GLIEDER.map((gl, idx) => {
          const cur = byGlied.get(gl.key);
          const prev = idx > 0 ? byGlied.get(GLIEDER[idx - 1].key) : undefined;
          const broken = isBreak(prev?.signal, cur?.signal);
          const signal = cur?.signal;
          return (
            <div key={gl.key} className="flex items-center">
              {idx > 0 && (
                <div
                  className={`w-6 h-0.5 mx-0.5 ${broken ? "bg-red-500" : "bg-gray-200"}`}
                  aria-hidden
                  title={broken ? "Bruch in der Kette" : undefined}
                />
              )}
              <button
                type="button"
                onClick={() => setEditing(editing === gl.key ? null : gl.key)}
                className={`flex flex-col items-center gap-1 rounded-md border px-3 py-2 text-xs transition ${
                  editing === gl.key
                    ? "border-cta ring-2 ring-cta/30"
                    : "border-gray-200 hover:border-gray-300"
                } ${broken ? "border-red-300" : ""}`}
              >
                <span
                  className={`w-3 h-3 rounded-full ${
                    signal ? SIGNAL_DOT[signal] : "bg-gray-200"
                  }`}
                />
                <span className="font-medium text-gray-700">{gl.label}</span>
                <span className="text-gray-400">
                  {signal ? SIGNAL_LABEL[signal] : "—"}
                </span>
              </button>
            </div>
          );
        })}
      </div>

      {editing && (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="text-xs text-gray-500">
            Signal für „{GLIEDER.find((g) => g.key === editing)?.label}“:
          </span>
          <select
            disabled={saving}
            defaultValue={byGlied.get(editing)?.signal ?? ""}
            onChange={(e) => setSignal(editing, e.target.value as CaseSignal)}
            className={`${controlClass} w-auto min-w-[180px] py-1.5`}
          >
            <option value="" disabled>
              Signal wählen …
            </option>
            {SIGNAL_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </div>
      )}

      {error && (
        <div className="mt-2">
          <Alert tone="error">{error}</Alert>
        </div>
      )}
    </div>
  );
}
