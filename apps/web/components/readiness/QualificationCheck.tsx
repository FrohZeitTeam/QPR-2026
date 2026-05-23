"use client";

/**
 * QualificationCheck — automatischer Abgleich einer Personal-/Qualifikationsfrage
 * gegen den Mitarbeiterstamm (QM-Konzept Prinzip 5). Zeigt eine Ampel + Begründung
 * direkt an der Frage, statt den Nutzer raten zu lassen.
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";

// item_codes mit serverseitigem Check — Union über beide Prüfteile (1a QB5.3.x,
// 1b QB3.3.x). Das Backend entscheidet prüfteil-genau; die Komponente versteckt
// sich, wenn der Check für die aktuelle Org null liefert.
export const QUALIFICATION_CHECK_ITEMS = new Set([
  "QB5.3.1", "QB5.3.2", "QB5.3.3", "QB5.3.6",
  "QB3.3.1", "QB3.3.2", "QB3.3.3", "QB3.3.4",
]);

export function hasQualificationCheck(itemCode: string | null | undefined): boolean {
  return !!itemCode && QUALIFICATION_CHECK_ITEMS.has(itemCode);
}

interface CheckResult {
  status: "ok" | "warnung" | "fehlt";
  message: string;
  members: { name: string; ok: boolean; note: string }[];
}

const TONE: Record<CheckResult["status"], { box: string; dot: string; label: string }> = {
  ok: { box: "border-green-200 bg-green-50", dot: "bg-green-500", label: "text-green-800" },
  warnung: { box: "border-amber-200 bg-amber-50", dot: "bg-amber-500", label: "text-amber-800" },
  fehlt: { box: "border-red-200 bg-red-50", dot: "bg-red-500", label: "text-red-800" },
};

export function QualificationCheck({ itemCode }: { itemCode: string }) {
  const [result, setResult] = useState<CheckResult | null>(null);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    apiFetch<CheckResult | null>(
      `/api/staff/qualification-check?item_code=${encodeURIComponent(itemCode)}`
    )
      .then((r) => setResult(r))
      .catch(() => setResult(null))
      .finally(() => setLoaded(true));
  }, [itemCode]);

  if (!loaded || !result) return null;
  const tone = TONE[result.status];

  return (
    <div className={`mt-2 rounded-md border px-3 py-2 ${tone.box}`}>
      <div className="flex items-start gap-2">
        <span className={`mt-1 h-2 w-2 shrink-0 rounded-full ${tone.dot}`} aria-hidden="true" />
        <div className="min-w-0">
          <p className={`text-xs font-semibold ${tone.label}`}>
            Automatischer Mitarbeiter-Check
          </p>
          <p className="text-xs text-gray-700 mt-0.5">{result.message}</p>
          {result.members.length > 0 && (
            <ul className="mt-1 space-y-0.5">
              {result.members.map((m, i) => (
                <li key={i} className="text-xs text-gray-600">
                  <span className="font-medium">{m.name}</span>
                  {m.note ? ` — ${m.note}` : ""}
                </li>
              ))}
            </ul>
          )}
          {result.status !== "ok" && (
            <Link
              href="/mitarbeiter"
              className="inline-block mt-1 text-xs font-medium text-cta hover:underline"
            >
              Mitarbeiterprofil ergänzen →
            </Link>
          )}
        </div>
      </div>
    </div>
  );
}
