"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ApiRequestError } from "@/lib/api";
import {
  finishSession,
  getOptions,
  startSession,
  submitAnswer,
  type FgMode,
  type FgOptions,
  type FgSessionSummary,
  type FgTurn,
} from "@/lib/fachgespraech";
import { DisclaimerBanner } from "@/components/fachgespraech/DisclaimerBanner";
import { TurnBubble } from "@/components/fachgespraech/TurnBubble";
import {
  Alert,
  Button,
  Card,
  CardBody,
  PageHeader,
  Select,
  Spinner,
  Textarea,
} from "@/components/ui";

type Phase = "auswahl" | "gespraech" | "abschluss";

export default function FachgespraechPage() {
  const [options, setOptions] = useState<FgOptions | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [qbKey, setQbKey] = useState("");
  const [mode, setMode] = useState<FgMode>("standard");

  const [phase, setPhase] = useState<Phase>("auswahl");
  const [session, setSession] = useState<FgSessionSummary | null>(null);
  const [turns, setTurns] = useState<FgTurn[]>([]);
  const [openTurn, setOpenTurn] = useState<FgTurn | null>(null);
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(false);
  const [summary, setSummary] = useState<Record<string, unknown> | null>(null);

  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    (async () => {
      try {
        const opts = await getOptions();
        setOptions(opts);
        if (opts.qbs.length > 0) setQbKey(opts.qbs[0].qb_key);
      } catch (err) {
        setError(
          err instanceof ApiRequestError ? err.detail : "Optionen konnten nicht geladen werden."
        );
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns, openTurn]);

  const handleStart = useCallback(async () => {
    if (!qbKey) return;
    setBusy(true);
    setError(null);
    try {
      const res = await startSession(qbKey, mode);
      setSession(res.session);
      setTurns([]);
      setOpenTurn(res.frage);
      setPhase("gespraech");
    } catch (err) {
      setError(
        err instanceof ApiRequestError ? err.detail : "Das Gespräch konnte nicht gestartet werden."
      );
    } finally {
      setBusy(false);
    }
  }, [qbKey, mode]);

  const handleAnswer = useCallback(async () => {
    if (!session || !openTurn || !answer.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const res = await submitAnswer(session.id, answer.trim());
      setTurns((prev) => [...prev, res.bewerteter_turn]);
      setAnswer("");
      if (res.naechste_frage) {
        setOpenTurn(res.naechste_frage);
      } else {
        setOpenTurn(null);
      }
    } catch (err) {
      setError(
        err instanceof ApiRequestError ? err.detail : "Die Antwort konnte nicht verarbeitet werden."
      );
    } finally {
      setBusy(false);
    }
  }, [session, openTurn, answer]);

  const handleFinish = useCallback(async () => {
    if (!session) return;
    setBusy(true);
    setError(null);
    try {
      const res = await finishSession(session.id);
      setSummary(res.summary);
      setPhase("abschluss");
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.detail : "Abschluss fehlgeschlagen.");
    } finally {
      setBusy(false);
    }
  }, [session]);

  const handleReset = useCallback(() => {
    setSession(null);
    setTurns([]);
    setOpenTurn(null);
    setAnswer("");
    setSummary(null);
    setPhase("auswahl");
  }, []);

  if (loading) {
    return (
      <div className="flex justify-center py-16">
        <Spinner />
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto space-y-5">
      <PageHeader
        title="Fachgespräch üben"
        description="Trainieren Sie das mündliche Fachgespräch der QPR-2026 mit einem KI-Prüfer."
      />

      <DisclaimerBanner text={options?.disclaimer} />

      {error && (
        <Alert tone="error" title="Fehler">
          {error}
        </Alert>
      )}

      {phase === "auswahl" && (
        <Card>
          <CardBody className="space-y-4">
            <Select
              label="Qualitätsbereich"
              value={qbKey}
              onChange={(e) => setQbKey(e.target.value)}
            >
              {options?.qbs.map((q) => (
                <option key={q.qb_key} value={q.qb_key}>
                  {q.qb_key} — {q.qb_title}
                </option>
              ))}
            </Select>
            <Select
              label="Schwierigkeitsgrad"
              value={mode}
              onChange={(e) => setMode(e.target.value as FgMode)}
            >
              {options?.modes.map((m) => (
                <option key={m.key} value={m.key}>
                  {m.label}
                </option>
              ))}
            </Select>
            <Button onClick={handleStart} disabled={busy || !qbKey}>
              {busy ? "Wird gestartet …" : "Gespräch starten"}
            </Button>
          </CardBody>
        </Card>
      )}

      {phase === "gespraech" && (
        <Card>
          <CardBody className="space-y-5">
            <div className="space-y-5">
              {turns.map((t) => (
                <TurnBubble key={t.id} turn={t} />
              ))}
              {openTurn && <TurnBubble turn={openTurn} />}
              <div ref={bottomRef} />
            </div>

            {openTurn ? (
              <div className="space-y-2 border-t border-gray-100 pt-4">
                <Textarea
                  label="Ihre Antwort"
                  hint="Datenschutz: Geben Sie keine identifizierenden Daten versorgter Personen ein — nur Pseudonyme."
                  rows={4}
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  placeholder="Antworten Sie fachlich."
                />
                <div className="flex flex-wrap gap-2">
                  <Button onClick={handleAnswer} disabled={busy || !answer.trim()}>
                    {busy ? "Wird ausgewertet …" : "Antwort senden"}
                  </Button>
                  <Button variant="secondary" onClick={handleFinish} disabled={busy}>
                    Gespräch beenden
                  </Button>
                </div>
              </div>
            ) : (
              <div className="border-t border-gray-100 pt-4">
                <Alert tone="info" title="Gespräch abgeschlossen">
                  Die KI hat das Gespräch beendet. Sehen Sie sich die Auswertung an.
                </Alert>
                <div className="mt-3">
                  <Button onClick={handleFinish} disabled={busy}>
                    Auswertung anzeigen
                  </Button>
                </div>
              </div>
            )}
          </CardBody>
        </Card>
      )}

      {phase === "abschluss" && summary && (
        <Card>
          <CardBody className="space-y-4">
            <h2 className="text-lg font-semibold text-gray-900">Auswertung</h2>
            <SummaryView summary={summary} />
            <Button onClick={handleReset}>Neues Gespräch</Button>
          </CardBody>
        </Card>
      )}
    </div>
  );
}

function SummaryView({ summary }: { summary: Record<string, unknown> }) {
  const verteilung = (summary.verteilung as Record<string, number>) || {};
  const topLuecken = (summary.top_luecken as string[]) || [];
  const empfehlung = summary.empfehlung as string | undefined;

  return (
    <div className="space-y-4 text-sm text-gray-700">
      <div>
        <p className="font-medium text-gray-900">Verteilung der Einschätzungen</p>
        {Object.keys(verteilung).length === 0 ? (
          <p className="text-gray-500">Keine bewerteten Antworten.</p>
        ) : (
          <ul className="list-disc pl-5">
            {Object.entries(verteilung).map(([k, v]) => (
              <li key={k}>
                {k}: {v}
              </li>
            ))}
          </ul>
        )}
      </div>
      {topLuecken.length > 0 && (
        <div>
          <p className="font-medium text-gray-900">Top-Lücken</p>
          <ul className="list-disc pl-5">
            {topLuecken.map((l, i) => (
              <li key={i}>{l}</li>
            ))}
          </ul>
        </div>
      )}
      {empfehlung && (
        <div>
          <p className="font-medium text-gray-900">Übungsempfehlung</p>
          <p>{empfehlung}</p>
        </div>
      )}
    </div>
  );
}
