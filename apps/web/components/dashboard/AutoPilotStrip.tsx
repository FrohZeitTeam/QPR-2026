"use client";

/**
 * AutoPilotStrip — Status-Tiles der laufenden Auto-Pilot-Routinen.
 *
 * Liest GET /api/auto-pilot/jobs (echte Jobs der Org). Zeigt NIE statische
 * Fantasiewerte (R15: der frühere Mock widersprach der echten Auto-Pilot-
 * Seite). Ohne Jobs: ehrlicher Empty-State mit Link zur Auto-Pilot-Seite.
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";

interface AutoPilotJob {
  id: number;
  job_typ: string;
  naechste_ausfuehrung: string;
  letzte_ausfuehrung: string | null;
  aktiv: boolean;
}

const JOB_META: Record<string, { label: string; icon: string }> = {
  "dguv-aushaenge": { label: "DGUV-Aushänge", icon: "📋" },
  "weiterbildungs-tracker": { label: "Weiterbildungs-Tracker", icon: "🎓" },
  "update-push": { label: "Update-Push", icon: "🔔" },
  "voice-memo": { label: "Voice-Memo", icon: "🎙️" },
};

type Tone = "green" | "amber" | "grey";

const STATUS_DOT: Record<Tone, string> = {
  green: "bg-green-500",
  amber: "bg-amber-500",
  grey: "bg-gray-300",
};

const BORDER_LEFT: Record<Tone, string> = {
  green: "border-l-green-500",
  amber: "border-l-amber-500",
  grey: "border-l-gray-300",
};

function fmt(iso: string): string {
  const d = new Date(iso);
  return Number.isFinite(d.getTime()) ? d.toLocaleDateString("de-DE") : iso;
}

function tileFor(job: AutoPilotJob): { tone: Tone; value: string } {
  if (!job.aktiv) return { tone: "grey", value: "pausiert" };
  const due = new Date(job.naechste_ausfuehrung);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  if (Number.isFinite(due.getTime()) && due < today) {
    return { tone: "amber", value: `Lauf fällig seit ${fmt(job.naechste_ausfuehrung)}` };
  }
  const last = job.letzte_ausfuehrung ? ` · zuletzt ${fmt(job.letzte_ausfuehrung)}` : "";
  return { tone: "green", value: `nächster Lauf ${fmt(job.naechste_ausfuehrung)}${last}` };
}

export function AutoPilotStrip() {
  const [jobs, setJobs] = useState<AutoPilotJob[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    apiFetch<AutoPilotJob[]>("/api/auto-pilot/jobs")
      .then((rows) => {
        if (!cancelled) setJobs(Array.isArray(rows) ? rows : []);
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <section className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
      <div className="flex items-baseline justify-between mb-3.5">
        <h2 className="text-xl font-bold text-petrol-900 m-0">Auto-Pilot</h2>
        <Link
          href="/cockpit/auto-pilot"
          className="text-xs font-medium text-petrol-700 hover:underline"
        >
          Verwalten →
        </Link>
      </div>

      {failed ? (
        <p className="text-sm text-gray-500 m-0">
          Auto-Pilot-Status konnte nicht geladen werden.
        </p>
      ) : jobs === null ? (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3.5" aria-hidden>
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="h-24 rounded-lg bg-gray-100 animate-pulse" />
          ))}
        </div>
      ) : jobs.length === 0 ? (
        <p className="text-sm text-gray-500 m-0">
          Noch keine Routinen eingerichtet —{" "}
          <Link href="/cockpit/auto-pilot" className="text-petrol-700 hover:underline">
            auf der Auto-Pilot-Seite aktivieren
          </Link>
          .
        </p>
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3.5">
          {jobs.map((job) => {
            const meta = JOB_META[job.job_typ] ?? { label: job.job_typ, icon: "⚙️" };
            const t = tileFor(job);
            return (
              <div
                key={job.id}
                className={`relative p-3.5 rounded-lg bg-gray-50 border border-gray-200 border-l-[3px] ${BORDER_LEFT[t.tone]}`}
              >
                <div className="text-xl mb-1.5" aria-hidden>{meta.icon}</div>
                <div className="text-[0.6875rem] font-bold uppercase tracking-wider text-gray-600 mb-1">
                  {meta.label}
                </div>
                <div className="text-xs font-semibold text-petrol-900 leading-relaxed">
                  {t.value}
                </div>
                <span
                  className={`absolute top-3.5 right-3.5 w-2.5 h-2.5 rounded-full ${STATUS_DOT[t.tone]}`}
                  aria-hidden="true"
                />
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
