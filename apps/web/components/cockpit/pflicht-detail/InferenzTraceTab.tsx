"use client";

/**
 * InferenzTraceTab — Admin-only-Tab im PflichtDetail-Drawer.
 *
 * Visualisiert, WIE die Inferenz-Engine zur aktuellen Empfehlung kam:
 *   - welche Regel hat gematcht (rule_index + status_vorschlag)
 *   - pro wenn-Bedingung: erwarteter Atlas-Wert vs. tatsaechlicher Profil-
 *     Wert; OK gruen, FEHLT rot
 *   - profil_unvollstaendig_felder: amber-Warnung "Profil ergaenzen"
 *
 * Liest vom Backend:
 *   GET /api/cockpit/atlas/pflicht/{pflicht_id}/inferenz-trace
 *
 * Strikt require_admin im Backend — die UI gated zusaetzlich, damit
 * Non-Admins den Tab gar nicht sehen.
 *
 * Loading-/Empty-States:
 *   - loading: Spinner
 *   - 404: "Trace fuer diese Pflicht/Org nicht verfuegbar"
 *   - keine Regel matched: graue Karte, Hinweis + profil-unvollst.-Liste
 */

import { useEffect, useState } from "react";
import { Alert, Spinner } from "@/components/ui";
import { apiFetch, ApiRequestError } from "@/lib/api";

interface InferenzTraceWennFeld {
  feld: string;
  profil_wert: unknown;
  vergleich: string;
  atlas_wert: unknown;
  ok: boolean;
}

interface InferenzTraceRead {
  pflicht_id: string;
  status_vorschlag: string | null;
  begruendung: string;
  matched_rule_index: number | null;
  matched_wenn_fields: InferenzTraceWennFeld[];
  profil_unvollstaendig_felder: string[];
}

interface Props {
  pflichtId: string;
}

function formatWert(v: unknown): string {
  if (v === null || v === undefined) return "—";
  if (typeof v === "boolean") return v ? "true" : "false";
  if (Array.isArray(v)) return v.length === 0 ? "[]" : v.map(formatWert).join(", ");
  if (typeof v === "object") {
    try {
      return JSON.stringify(v);
    } catch {
      return String(v);
    }
  }
  return String(v);
}

export function InferenzTraceTab({ pflichtId }: Props) {
  const [trace, setTrace] = useState<InferenzTraceRead | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    setTrace(null);
    apiFetch<InferenzTraceRead>(
      `/api/cockpit/atlas/pflicht/${encodeURIComponent(pflichtId)}/inferenz-trace`,
    )
      .then((t) => {
        if (!cancelled) setTrace(t);
      })
      .catch((e: unknown) => {
        if (cancelled) return;
        if (e instanceof ApiRequestError) {
          setError(
            e.status === 404
              ? "Inferenz-Trace fuer diese Pflicht nicht verfuegbar."
              : `Trace konnte nicht geladen werden (${e.status}): ${e.detail}`,
          );
        } else {
          setError("Trace konnte nicht geladen werden.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [pflichtId]);

  if (loading) {
    return (
      <section className="flex items-center gap-2 text-sm text-gray-500">
        <Spinner size={14} /> Inferenz-Trace wird geladen …
      </section>
    );
  }

  if (error) {
    return (
      <section>
        <Alert tone="error">{error}</Alert>
      </section>
    );
  }

  if (!trace) {
    return (
      <section>
        <p className="text-sm italic text-gray-500">
          Kein Trace fuer diese Pflicht verfuegbar.
        </p>
      </section>
    );
  }

  const noRule = trace.matched_rule_index === null;

  return (
    <section data-testid="inferenz-trace-tab">
      <div className="mb-3 flex items-center gap-2">
        <h3 className="text-base font-bold text-petrol-800">
          Inferenz-Trace
        </h3>
        <span className="rounded-full bg-petrol-700 px-2 py-0.5 text-[9px] font-bold uppercase tracking-wider text-white">
          Admin
        </span>
      </div>

      <div
        className={
          "rounded-lg border-2 border-dashed p-5 " +
          (noRule
            ? "border-gray-300 bg-gray-50"
            : "border-petrol-200 bg-petrol-50")
        }
      >
        <div className="mb-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <div className="text-[11px] font-bold uppercase tracking-wider text-gray-600">
              Gematchte Regel
            </div>
            <div className="text-sm font-semibold text-petrol-800">
              {noRule ? "keine Regel gegriffen" : `Regel #${trace.matched_rule_index}`}
            </div>
          </div>
          <div>
            <div className="text-[11px] font-bold uppercase tracking-wider text-gray-600">
              Status-Vorschlag
            </div>
            <div className="text-sm font-semibold text-petrol-800">
              <code className="rounded bg-white px-1.5 py-0.5 font-mono text-xs">
                {trace.status_vorschlag ?? "—"}
              </code>
            </div>
          </div>
        </div>

        {trace.matched_wenn_fields.length > 0 && (
          <>
            <div className="mb-2 text-[11px] font-bold uppercase tracking-wider text-petrol-700">
              wenn-Bedingungen (Atlas-Wert vs. Profil-Wert)
            </div>
            <ul className="mb-4 space-y-2">
              {trace.matched_wenn_fields.map((f, i) => (
                <li
                  key={`${f.feld}-${i}`}
                  className={
                    "rounded-md border px-3 py-2 text-sm " +
                    (f.ok
                      ? "border-green-200 bg-green-50"
                      : "border-red-200 bg-red-50")
                  }
                >
                  <div className="flex items-start gap-2">
                    <span
                      aria-hidden
                      className={
                        "mt-0.5 inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full text-[10px] font-bold text-white " +
                        (f.ok ? "bg-green-600" : "bg-red-600")
                      }
                    >
                      {f.ok ? "✓" : "✗"}
                    </span>
                    <div className="flex-1">
                      <div className="font-mono text-xs font-semibold text-gray-800">
                        {f.feld}
                      </div>
                      <div className="mt-1 grid grid-cols-1 gap-1 text-[11px] sm:grid-cols-2">
                        <div>
                          <span className="text-gray-500">Atlas erwartet:</span>{" "}
                          <code className="rounded bg-white/70 px-1 font-mono">
                            {f.vergleich} {formatWert(f.atlas_wert)}
                          </code>
                        </div>
                        <div>
                          <span className="text-gray-500">Profil-Wert:</span>{" "}
                          <code className="rounded bg-white/70 px-1 font-mono">
                            {formatWert(f.profil_wert)}
                          </code>
                        </div>
                      </div>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          </>
        )}

        <div className="mb-1 text-[11px] font-bold uppercase tracking-wider text-petrol-700">
          Begruendung
        </div>
        <p className="text-sm leading-relaxed text-gray-700">{trace.begruendung}</p>

        {trace.profil_unvollstaendig_felder.length > 0 && (
          <div className="mt-4 rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
            <div className="mb-1 font-semibold uppercase tracking-wider">
              Profil unvollstaendig
            </div>
            <p>
              Fuer eine sichere Bewertung fehlen folgende Profil-Felder. Bitte
              im Org-Profil ergaenzen:
            </p>
            <ul className="mt-1 list-disc pl-5">
              {trace.profil_unvollstaendig_felder.map((f) => (
                <li key={f} className="font-mono">
                  {f}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </section>
  );
}
