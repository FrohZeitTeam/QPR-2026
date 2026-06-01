"use client";

/**
 * PflichtDetail (Issue #259 + Issue #258) — Drawer mit voller Atlas-Sicht +
 * Override-Form + History.
 *
 * Aufbau (von oben nach unten, Issue #258):
 *   1. Header: Titel + Tier + Status (bestehend, Issue #259)
 *   2. Beschreibung
 *   3. Quelle (Gesetz, §, externer Link, abgerufen-Datum, Fundstelle)
 *   4. Verantwortlich + Frequenz (Chips)
 *   5. Sanktion (OWi-Markierung + Bußgeld + Rechtsgrundlage)
 *   6. Verwandte Pflichten (cross_refs + setzt_voraus) → Klick = Drawer-Switch
 *   7. Nachweis (typ + format + Aufbewahrung)
 *   8. Inferenz-Begründung (bestehend)
 *   9. Override-Form (bestehend)
 *  10. Recherche-Notiz (klein, grau — Audit-Trail-Hinweis)
 *  11. History (bestehend)
 *
 * Detail wird LAZY beim Öffnen geladen (parallel zur History) — keine
 * N×Detail-Requests beim Listing.
 */

import { useEffect, useState } from "react";
import { Alert, Badge, Button, Select, Spinner, Textarea } from "@/components/ui";
import type {
  PflichtDetail as PflichtDetailType,
  PflichtMitStatus,
  PflichtStatus,
  StatusHistoryEntry,
} from "@/hooks/useAtlasPflichten";
import { DelegationButton } from "./DelegationButton";
import { StatusBadge, STATUS_OPTIONS, statusLabel } from "./StatusBadge";
import { TierBadge } from "./TierBadge";
import { VoiceRecorder } from "./VoiceRecorder";

interface PflichtDetailProps {
  pflicht: PflichtMitStatus;
  onClose: () => void;
  onOverride: (
    pflicht_id: string,
    status: PflichtStatus,
    grund: string,
  ) => Promise<void>;
  loadHistory: (pflicht_id: string) => Promise<StatusHistoryEntry[]>;
  loadDetail: (pflicht_id: string) => Promise<PflichtDetailType>;
  /**
   * Cross-Ref-Klick — schaltet den Drawer auf eine andere Pflicht um.
   * Optional: wenn nicht gesetzt, wird kein Klick-Handler gerendert
   * (Drawer ist read-only auf die aktuelle Pflicht).
   */
  onSwitchPflicht?: (pflicht_id: string) => void;
  /**
   * Set der für die aktuelle Org N1-relevanten Pflicht-IDs. Cross-Refs auf
   * NICHT relevante Pflichten werden disabled gerendert mit Tooltip
   * "für diese Org nicht relevant" — kein silent No-Op (Review-Fix #258).
   */
  relevantIds?: Set<string>;
}

function fmtDateTime(iso: string): string {
  try {
    return new Intl.DateTimeFormat("de-DE", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

function fmtDate(iso: string): string {
  try {
    return new Intl.DateTimeFormat("de-DE", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

function fmtEur(n: number): string {
  try {
    return new Intl.NumberFormat("de-DE", {
      style: "currency",
      currency: "EUR",
      maximumFractionDigits: 0,
    }).format(n);
  } catch {
    return `${n} €`;
  }
}

export function PflichtDetail({
  pflicht,
  onClose,
  onOverride,
  loadHistory,
  loadDetail,
  onSwitchPflicht,
  relevantIds,
}: PflichtDetailProps) {
  const [overrideStatus, setOverrideStatus] = useState<PflichtStatus>(
    pflicht.status ?? "erforderlich",
  );
  const [overrideGrund, setOverrideGrund] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [showOverrideForm, setShowOverrideForm] = useState(false);

  const [history, setHistory] = useState<StatusHistoryEntry[] | null>(null);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState<string | null>(null);

  const [detail, setDetail] = useState<PflichtDetailType | null>(null);
  const [detailLoading, setDetailLoading] = useState(true);
  const [detailError, setDetailError] = useState<string | null>(null);

  // Detail + History parallel laden, sobald die Pflicht-ID wechselt.
  useEffect(() => {
    let cancelled = false;
    setHistoryLoading(true);
    setHistoryError(null);
    setHistory(null);
    setDetailLoading(true);
    setDetailError(null);
    setDetail(null);

    loadHistory(pflicht.id)
      .then((h) => {
        if (!cancelled) setHistory(h);
      })
      .catch((e: unknown) => {
        if (!cancelled) {
          setHistoryError(
            e instanceof Error ? e.message : "History konnte nicht geladen werden.",
          );
        }
      })
      .finally(() => {
        if (!cancelled) setHistoryLoading(false);
      });

    loadDetail(pflicht.id)
      .then((d) => {
        if (!cancelled) setDetail(d);
      })
      .catch((e: unknown) => {
        if (!cancelled) {
          setDetailError(
            e instanceof Error ? e.message : "Pflicht-Details konnten nicht geladen werden.",
          );
        }
      })
      .finally(() => {
        if (!cancelled) setDetailLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [pflicht.id, loadHistory, loadDetail]);

  // ESC schließt Drawer
  useEffect(() => {
    function handler(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [onClose]);

  async function submitOverride(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setSubmitError(null);
    try {
      await onOverride(pflicht.id, overrideStatus, overrideGrund);
      setShowOverrideForm(false);
      setOverrideGrund("");
      // History + Detail parallel neu laden: Detail enthält status_quelle,
      // ueberschrieben_durch_email, inferenz_begruendung — die wären sonst
      // stale ('Inferenz: ...' obwohl gerade per Override manuell überschrieben).
      const [fresh, freshDetail] = await Promise.all([
        loadHistory(pflicht.id),
        loadDetail(pflicht.id),
      ]);
      setHistory(fresh);
      setDetail(freshDetail);
    } catch (e: unknown) {
      setSubmitError(
        e instanceof Error ? e.message : "Override fehlgeschlagen.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  // verwandte Pflichten = cross_refs + abhaengigkeiten.setzt_voraus
  // (Dedup nach id, cross_refs gewinnt bei Konflikt — selten, aber möglich).
  const verwandte = (() => {
    if (!detail) return [];
    const seen = new Set<string>();
    const out: { id: string; titel: string; tone: "neutral" | "voraussetzt" }[] = [];
    for (const cr of detail.cross_refs) {
      if (!seen.has(cr.id)) {
        out.push({ id: cr.id, titel: cr.titel, tone: "neutral" });
        seen.add(cr.id);
      }
    }
    for (const cr of detail.abhaengigkeiten.setzt_voraus) {
      if (!seen.has(cr.id)) {
        out.push({ id: cr.id, titel: cr.titel, tone: "voraussetzt" });
        seen.add(cr.id);
      }
    }
    return out;
  })();

  return (
    <div className="fixed inset-0 z-50 flex">
      {/* Backdrop */}
      <button
        type="button"
        className="flex-1 bg-black/40"
        onClick={onClose}
        aria-label="Schließen"
      />
      {/* Drawer */}
      <aside
        className="w-full max-w-xl overflow-y-auto bg-white shadow-xl"
        role="dialog"
        aria-labelledby="pflicht-detail-titel"
      >
        <header className="sticky top-0 z-10 flex items-start justify-between gap-3 border-b border-gray-200 bg-white px-5 py-4">
          <div className="min-w-0">
            <div className="mb-1.5 flex flex-wrap items-center gap-1.5">
              <TierBadge tier={pflicht.tier} />
              <Badge tone="gray">{pflicht.kategorie}</Badge>
              <StatusBadge status={pflicht.status} />
            </div>
            <h2
              id="pflicht-detail-titel"
              className="text-lg font-bold text-petrol-800"
            >
              {pflicht.titel}
            </h2>
            <p className="mt-0.5 font-mono text-[10px] text-gray-400">
              {pflicht.id}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="grid h-9 w-9 place-items-center rounded-md border border-gray-200 text-gray-500 hover:bg-gray-50"
            aria-label="Schließen"
          >
            <svg
              aria-hidden
              className="h-4 w-4"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={2}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </header>

        <div className="space-y-5 px-5 py-5">
          {/* Detail-Loading-State (Atlas-Felder) */}
          {detailLoading && (
            <div className="flex items-center gap-2 text-xs text-gray-500">
              <Spinner size={14} /> Atlas-Details werden geladen …
            </div>
          )}
          {detailError && (
            <Alert tone="error">
              {detailError}
            </Alert>
          )}

          {/* 2. Beschreibung */}
          {detail?.pflicht?.beschreibung && (
            <section>
              <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-gray-500">
                Was ist zu tun
              </h3>
              <p className="whitespace-pre-line text-sm leading-relaxed text-gray-800">
                {detail.pflicht.beschreibung}
              </p>
            </section>
          )}

          {/* 3. Quelle */}
          {detail?.quelle && (
            <section>
              <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-gray-500">
                Quelle
              </h3>
              <div className="rounded-md border border-gray-200 bg-gray-50/60 px-3 py-2 text-sm">
                <p className="font-medium text-petrol-800">
                  {detail.quelle.gesetz}
                  {detail.quelle.paragraph ? ` · ${detail.quelle.paragraph}` : ""}
                </p>
                <p className="mt-1">
                  <a
                    href={detail.quelle.link}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-xs text-petrol-600 underline hover:text-petrol-800"
                  >
                    {detail.quelle.link}
                  </a>
                </p>
                {detail.quelle.fundstelle_in_quelle && (
                  <p className="mt-1 text-xs text-gray-600">
                    Fundstelle: {detail.quelle.fundstelle_in_quelle}
                  </p>
                )}
                <p className="mt-1 text-xs text-gray-500">
                  abgerufen: {fmtDate(detail.quelle.abgerufen)}
                  {detail.quelle.lokal_kopie ? ` · Kopie: ${detail.quelle.lokal_kopie}` : ""}
                </p>
              </div>
            </section>
          )}

          {/* 4. Verantwortlich + Frequenz */}
          {detail?.pflicht && (
            <section>
              <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-gray-500">
                Verantwortlich & Frequenz
              </h3>
              <div className="flex flex-wrap items-center gap-1.5">
                {detail.pflicht.verantwortlich.map((v) => (
                  <Badge key={`v-${v}`} tone="petrol">
                    {v}
                  </Badge>
                ))}
                <Badge tone="gray">Frequenz: {detail.pflicht.frequenz}</Badge>
                {detail.pflicht.erste_faelligkeit && (
                  <span className="text-xs text-gray-600">
                    · erste Fälligkeit: {detail.pflicht.erste_faelligkeit}
                  </span>
                )}
              </div>
            </section>
          )}

          {/* 5. Sanktion */}
          {detail?.sanktion && (
            <section>
              <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-gray-500">
                Sanktion bei Verstoß
              </h3>
              <div className="rounded-md border border-red-200 bg-red-50/70 px-3 py-2 text-sm">
                <div className="mb-1 flex flex-wrap items-center gap-1.5">
                  {detail.sanktion.ordnungswidrigkeit && (
                    <Badge tone="red">OWi</Badge>
                  )}
                  {detail.sanktion.geldbusse_bis_eur != null && (
                    <Badge tone="red">
                      Bußgeld bis {fmtEur(detail.sanktion.geldbusse_bis_eur)}
                    </Badge>
                  )}
                  {detail.sanktion.freiheitsstrafe_bis_jahre != null && (
                    <Badge tone="red">
                      Freiheitsstrafe bis {detail.sanktion.freiheitsstrafe_bis_jahre} J.
                    </Badge>
                  )}
                </div>
                {detail.sanktion.rechtsgrundlage && (
                  <p className="text-xs text-red-900">
                    Rechtsgrundlage: {detail.sanktion.rechtsgrundlage}
                  </p>
                )}
                {detail.sanktion.weitere_folgen.length > 0 && (
                  <p className="mt-1 text-xs text-red-900">
                    Weitere Folgen: {detail.sanktion.weitere_folgen.join(", ")}
                  </p>
                )}
              </div>
            </section>
          )}

          {/* 6. Verwandte Pflichten */}
          {verwandte.length > 0 && (
            <section>
              <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-gray-500">
                Verwandte Pflichten
              </h3>
              <ul className="space-y-1">
                {verwandte.map((v) => {
                  const isUnknown = v.titel === "[unbekannt]";
                  const isOutOfScope = !!(relevantIds && !relevantIds.has(v.id));
                  const isDisabled = isUnknown || isOutOfScope;
                  const tooltip = isUnknown
                    ? "Verwandte Pflicht ist im Atlas nicht (mehr) auffindbar"
                    : isOutOfScope
                    ? "Diese Pflicht ist für Ihre Org nicht relevant"
                    : "";
                  return (
                  <li key={v.id}>
                    {onSwitchPflicht ? (
                      <button
                        type="button"
                        onClick={() => onSwitchPflicht(v.id)}
                        disabled={isDisabled}
                        title={tooltip || undefined}
                        className="group flex w-full items-start gap-2 rounded-md border border-gray-200 bg-white px-2.5 py-1.5 text-left text-xs hover:border-petrol-300 hover:bg-petrol-50 disabled:cursor-not-allowed disabled:opacity-60"
                      >
                        {v.tone === "voraussetzt" && (
                          <Badge tone="yellow">setzt voraus</Badge>
                        )}
                        <span className="flex-1 text-gray-800 group-hover:text-petrol-800">
                          {v.titel}
                        </span>
                        <span className="font-mono text-[10px] text-gray-400">
                          {v.id}
                        </span>
                      </button>
                    ) : (
                      <div className="flex items-start gap-2 rounded-md border border-gray-200 bg-white px-2.5 py-1.5 text-xs">
                        {v.tone === "voraussetzt" && (
                          <Badge tone="yellow">setzt voraus</Badge>
                        )}
                        <span className="flex-1 text-gray-800">{v.titel}</span>
                        <span className="font-mono text-[10px] text-gray-400">
                          {v.id}
                        </span>
                      </div>
                    )}
                  </li>
                  );
                })}
              </ul>
            </section>
          )}

          {/* 7. Nachweis */}
          {detail?.pflicht?.nachweis &&
            (detail.pflicht.nachweis.typ ||
              detail.pflicht.nachweis.format ||
              detail.pflicht.nachweis.aufbewahrung_jahre != null) && (
              <section>
                <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-gray-500">
                  Nachweis
                </h3>
                <div className="flex flex-wrap items-center gap-1.5 text-xs">
                  {detail.pflicht.nachweis.typ && (
                    <Badge tone="gray">Typ: {detail.pflicht.nachweis.typ}</Badge>
                  )}
                  {detail.pflicht.nachweis.format && (
                    <Badge tone="gray">Format: {detail.pflicht.nachweis.format}</Badge>
                  )}
                  {detail.pflicht.nachweis.aufbewahrung_jahre != null && (
                    <Badge tone="gray">
                      Aufbewahrung: {detail.pflicht.nachweis.aufbewahrung_jahre} J.
                    </Badge>
                  )}
                </div>
              </section>
            )}

          {/* Inferenz-Status-Sektion (8 + 9 — bestehend) */}
          <section className="rounded-lg border border-gray-200 bg-gray-50/60 p-4">
            <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-500">
              Aktueller Status
            </p>
            <div className="mb-2 flex flex-wrap items-center gap-2">
              <StatusBadge status={pflicht.status} />
              <span className="text-xs text-gray-500">
                Quelle:{" "}
                {pflicht.status_quelle === "inferenz"
                  ? "automatisch (Inferenz-Engine)"
                  : pflicht.status_quelle === "manuell"
                    ? "manuell überschrieben"
                    : (pflicht.status_quelle ?? "—")}
              </span>
            </div>
            {pflicht.inferenz_begruendung && (
              <p className="mt-2 rounded border border-petrol-200 bg-white px-3 py-2 text-xs text-gray-700">
                <strong className="text-petrol-700">Begründung:</strong>{" "}
                {pflicht.inferenz_begruendung}
              </p>
            )}
            {pflicht.profil_unvollstaendig && (
              <p className="mt-2 rounded border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
                Für eine genauere Bewertung fehlt eine Profilangabe. Bitte im
                Profil ergänzen.
              </p>
            )}

            {!showOverrideForm && (
              <Button
                type="button"
                variant="secondary"
                size="sm"
                className="mt-3"
                onClick={() => setShowOverrideForm(true)}
              >
                Status überschreiben
              </Button>
            )}

            {showOverrideForm && (
              <form
                onSubmit={submitOverride}
                className="mt-3 space-y-3 rounded border border-petrol-200 bg-white p-3"
              >
                <Select
                  label="Neuer Status"
                  value={overrideStatus}
                  required
                  onChange={(e) =>
                    setOverrideStatus(e.target.value as PflichtStatus)
                  }
                >
                  {STATUS_OPTIONS.map((s) => (
                    <option key={s} value={s}>
                      {statusLabel(s)}
                    </option>
                  ))}
                </Select>
                <Textarea
                  label="Begründung (empfohlen)"
                  hint="Wird im Audit-Trail mitgeloggt — hilft später bei MD-Prüfungen und Übergaben."
                  value={overrideGrund}
                  onChange={(e) => setOverrideGrund(e.target.value)}
                  rows={3}
                  maxLength={2000}
                  placeholder="z.B. Nachweis liegt vor (Doku-Ordner Hygieneplan 2026)"
                />
                {submitError && <Alert tone="error">{submitError}</Alert>}
                <div className="flex items-center justify-end gap-2">
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => setShowOverrideForm(false)}
                    disabled={submitting}
                  >
                    Abbrechen
                  </Button>
                  <Button type="submit" size="sm" loading={submitting}>
                    Status setzen
                  </Button>
                </div>
              </form>
            )}
          </section>

          {/* 9b. Sprachnotiz (Issue #274) — Voice-Memo via Whisper anhaengen */}
          <section>
            <h3 className="mb-2 text-sm font-semibold text-petrol-800">
              Sprachnotiz
            </h3>
            <p className="mb-2 text-xs text-gray-500">
              Kurz aufnehmen, transkribieren lassen und als datierte
              Protokoll-Notiz an diese Pflicht anhaengen.
            </p>
            <VoiceRecorder
              pflichtId={pflicht.id}
              onAttached={() => {
                // Detail neu laden, damit die aktualisierte Notiz sichtbar wird.
                loadDetail(pflicht.id)
                  .then((d) => setDetail(d))
                  .catch(() => {
                    /* tolerieren — Notiz ist persistiert, nur die UI-Aktualisierung */
                  });
              }}
            />
          </section>

          {/* 9c. Delegation an Mitarbeiter:in (Issue #260) */}
          <section>
            <h3 className="mb-2 text-sm font-semibold text-petrol-800">
              An Mitarbeiter:in delegieren
            </h3>
            <p className="mb-2 text-xs text-gray-500">
              Generiert einen Self-Service-Upload-Link (gueltig 14 Tage). Die
              MA laedt den Nachweis ohne Login hoch — Sie bestaetigen ihn im
              Cockpit.
            </p>
            <DelegationButton
              pflichtId={pflicht.id}
              pflichtTitel={pflicht.titel}
            />
          </section>

          {/* 9b. Templates (Atlas-Template-File-Infrastructure) */}
          <section>
            <h3 className="mb-2 text-sm font-semibold text-petrol-800">
              Vorlagen
            </h3>
            {detail && detail.templates && detail.templates.length > 0 ? (
              <ul className="space-y-1.5">
                {detail.templates.map((tpl) => (
                  <li
                    key={`${tpl.kind}-${tpl.format}`}
                    className="flex items-center justify-between gap-3 rounded border border-gray-200 bg-white px-3 py-2 text-sm"
                  >
                    <div className="min-w-0">
                      <div className="truncate font-medium text-gray-800">
                        {tpl.titel}
                      </div>
                      <div className="text-[11px] uppercase tracking-wide text-gray-500">
                        {tpl.kind} &middot; {tpl.format}
                        {tpl.last_review && ` · Stand ${tpl.last_review}`}
                      </div>
                    </div>
                    <a
                      href={tpl.download_url}
                      className="shrink-0 rounded border border-petrol-300 px-2.5 py-1 text-xs font-medium text-petrol-700 hover:bg-petrol-50"
                      download
                    >
                      Download
                    </a>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-gray-500">
                Vorlagen werden gepflegt &mdash; derzeit keine spezifische
                Vorlage verfuegbar.
              </p>
            )}
          </section>

          {/* 10. Recherche-Notiz (Audit-Hinweis am Ende — klein, grau) */}
          {detail?.recherche_notiz && (
            <section>
              <h3 className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-gray-400">
                Recherche-Notiz (Atlas-intern)
              </h3>
              <p className="whitespace-pre-line rounded border border-dashed border-gray-200 bg-gray-50 px-3 py-2 text-[11px] leading-relaxed text-gray-500">
                {detail.recherche_notiz}
              </p>
            </section>
          )}

          {/* 11. History (bestehend) */}
          <section>
            <h3 className="mb-2 text-sm font-semibold text-petrol-800">
              Änderungshistorie
            </h3>
            {historyLoading && (
              <div className="flex items-center gap-2 text-sm text-gray-500">
                <Spinner size={14} /> wird geladen …
              </div>
            )}
            {historyError && <Alert tone="error">{historyError}</Alert>}
            {!historyLoading && history !== null && history.length === 0 && (
              <p className="text-xs text-gray-500">
                Noch keine Änderungen erfasst.
              </p>
            )}
            {!historyLoading && history && history.length > 0 && (
              <ol className="space-y-2">
                {history.map((h) => (
                  <li
                    key={h.id}
                    className="rounded-md border border-gray-200 bg-white px-3 py-2 text-xs"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-[10px] text-gray-400">
                        {fmtDateTime(h.geaendert_am)}
                      </span>
                      <span className="text-gray-700">
                        {h.alt_status ? `${h.alt_status} →` : "neu →"}{" "}
                        <strong className="text-petrol-700">
                          {h.neu_status}
                        </strong>
                      </span>
                      <Badge tone="gray">{h.neu_status_quelle}</Badge>
                    </div>
                    <p className="mt-1 text-gray-600">
                      <span className="text-gray-400">durch </span>
                      {h.geaendert_durch ?? "—"}
                      {h.grund ? <span className="text-gray-400"> · </span> : null}
                      {h.grund}
                    </p>
                  </li>
                ))}
              </ol>
            )}
          </section>
        </div>
      </aside>
    </div>
  );
}
