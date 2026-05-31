"use client";

/**
 * AutoPilotJobsList — Liste der Auto-Pilot-Jobs (Issue #273).
 *
 * Pro Job-Typ eine Karte mit:
 *  - Naechste/letzte Ausfuehrung
 *  - Toggle "Aktiv/Pausiert"
 *  - Button "Jetzt ausfuehren" (manueller Trigger, Debug/Test)
 *
 * Tenant-/Role-Gate steckt im Backend. Auf Frontend-Seite reicht es, die
 * Endpunkte zu schicken — ein 403 erscheint als Fehlermeldung.
 */

import { useCallback, useEffect, useState } from "react";

import {
  Alert,
  Badge,
  Button,
  Card,
  CardBody,
  CardHeader,
  CardTitle,
  EmptyState,
  Spinner,
} from "@/components/ui";
import { apiFetch, ApiRequestError } from "@/lib/api";

interface AutoPilotJob {
  id: number;
  org_id: number;
  job_typ: string;
  naechste_ausfuehrung: string; // ISO-Date
  letzte_ausfuehrung: string | null;
  aktiv: boolean;
  created_at: string;
  updated_at: string;
}

interface RunNowResponse {
  job_typ: string;
  generated_documents: number[];
  skipped: string[];
  qmb_recipients: number;
  email_sent: boolean;
}

const JOB_LABELS: Record<string, { title: string; description: string }> = {
  "dguv-aushaenge": {
    title: "DGUV-Aushaenge",
    description:
      "Generiert jaehrlich automatisch alle DGUV-Pflicht-Aushaenge fuer Ihre Einrichtung und benachrichtigt die QMB per E-Mail.",
  },
  "weiterbildungs-tracker": {
    title: "Weiterbildungs-Tracker",
    description: "Behaelt Fortbildungs-Faelligkeiten Ihrer Mitarbeiter im Blick.",
  },
  "update-push": {
    title: "Update-Push",
    description: "Informiert Sie ueber Aenderungen im Compliance-Atlas.",
  },
  "voice-memo": {
    title: "Voice-Memo-Auswertung",
    description: "Automatisierte Auswertung von Sprachnotizen aus dem Pflegealltag.",
  },
};

function labelForJob(typ: string): { title: string; description: string } {
  return JOB_LABELS[typ] ?? { title: typ, description: "" };
}

function formatDate(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

function friendly(err: unknown, fallback: string): string {
  if (err instanceof ApiRequestError) {
    if (err.status === 403) return "Keine Berechtigung — nur Inhaber und QMB.";
    if (err.status === 501) return "Dieser Auto-Pilot-Typ ist noch nicht aktiv.";
    return err.message || fallback;
  }
  return fallback;
}

export function AutoPilotJobsList() {
  const [jobs, setJobs] = useState<AutoPilotJob[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [busyTyp, setBusyTyp] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionInfo, setActionInfo] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoadError(null);
    try {
      const data = await apiFetch<AutoPilotJob[]>("/api/auto-pilot/jobs");
      setJobs(data);
    } catch (err) {
      setLoadError(friendly(err, "Auto-Pilot-Jobs konnten nicht geladen werden."));
      setJobs([]);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleToggle(job: AutoPilotJob): Promise<void> {
    setBusyTyp(job.job_typ);
    setActionError(null);
    setActionInfo(null);
    try {
      const path = job.aktiv ? "deaktivieren" : "aktivieren";
      const updated = await apiFetch<AutoPilotJob>(
        `/api/auto-pilot/jobs/${job.job_typ}/${path}`,
        { method: "PUT" },
      );
      setJobs((prev) =>
        (prev ?? []).map((j) => (j.job_typ === updated.job_typ ? updated : j)),
      );
    } catch (err) {
      setActionError(friendly(err, "Status konnte nicht geaendert werden."));
    } finally {
      setBusyTyp(null);
    }
  }

  async function handleRunNow(job: AutoPilotJob): Promise<void> {
    const ok = window.confirm(
      `Den Job "${labelForJob(job.job_typ).title}" jetzt sofort ausfuehren? ` +
        "Es werden Dokumente generiert und ggf. E-Mails versendet.",
    );
    if (!ok) return;

    setBusyTyp(job.job_typ);
    setActionError(null);
    setActionInfo(null);
    try {
      const result = await apiFetch<RunNowResponse>(
        `/api/auto-pilot/jobs/${job.job_typ}/run-now`,
        { method: "POST" },
      );
      const msg = [
        `${result.generated_documents.length} Dokumente erzeugt.`,
        `E-Mail an QMB: ${result.email_sent ? "verschickt" : "nicht verschickt"} ` +
          `(${result.qmb_recipients} Empfaenger)`,
      ].join(" ");
      setActionInfo(msg);
      // Nach erfolgreichem Run die Liste neu laden (naechste/letzte
      // Ausfuehrung haben sich geaendert).
      void load();
    } catch (err) {
      setActionError(friendly(err, "Job konnte nicht ausgefuehrt werden."));
    } finally {
      setBusyTyp(null);
    }
  }

  if (jobs === null) {
    return (
      <div className="flex items-center gap-2 text-sm text-gray-600">
        <Spinner /> Lade Auto-Pilot-Jobs ...
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {loadError && <Alert tone="error">{loadError}</Alert>}
      {actionError && <Alert tone="error">{actionError}</Alert>}
      {actionInfo && <Alert tone="success">{actionInfo}</Alert>}

      {jobs.length === 0 ? (
        <EmptyState
          title="Keine Auto-Pilot-Jobs"
          description="Sobald ein Job konfiguriert ist, erscheint er hier."
        />
      ) : (
        <ul className="space-y-3">
          {jobs.map((job) => {
            const label = labelForJob(job.job_typ);
            const busy = busyTyp === job.job_typ;
            return (
              <li key={job.id}>
                <Card>
                  <CardHeader>
                    <div className="flex items-center justify-between gap-3">
                      <CardTitle>{label.title}</CardTitle>
                      <Badge tone={job.aktiv ? "green" : "gray"}>
                        {job.aktiv ? "Aktiv" : "Pausiert"}
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardBody>
                    <p className="text-sm text-gray-600 mb-3">
                      {label.description}
                    </p>
                    <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-sm mb-4">
                      <dt className="text-gray-500">Naechste Ausfuehrung</dt>
                      <dd>{formatDate(job.naechste_ausfuehrung)}</dd>
                      <dt className="text-gray-500">Letzte Ausfuehrung</dt>
                      <dd>{formatDate(job.letzte_ausfuehrung)}</dd>
                    </dl>
                    <div className="flex flex-wrap gap-2">
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => void handleToggle(job)}
                        disabled={busy}
                      >
                        {job.aktiv ? "Pausieren" : "Aktivieren"}
                      </Button>
                      <Button
                        variant="primary"
                        size="sm"
                        onClick={() => void handleRunNow(job)}
                        disabled={busy || !job.aktiv}
                      >
                        Jetzt ausfuehren
                      </Button>
                    </div>
                  </CardBody>
                </Card>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

export default AutoPilotJobsList;
