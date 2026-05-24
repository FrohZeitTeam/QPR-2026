"use client";

import { useState } from "react";
import { friendlyError } from "@/lib/errors";
import {
  submitDocument,
  archiveDocument,
  newDocumentVersion,
  canApprove,
  isReleasedLike,
} from "@/lib/doc-workflow";
import type { Document, UserRole } from "@/lib/types";
import { useAuth } from "@/lib/auth-context";
import { RejectDocModal } from "./RejectDocModal";
import { ReleaseDocModal } from "./ReleaseDocModal";
import { VersionsModal } from "./VersionsModal";

interface WorkflowActionsProps {
  /** Dokument-ID. */
  docId: number;
  /** Aktueller Lebenszyklus-Status. */
  status: string;
  /** Versionsnummer (für „Versionen"-Button-Kontext). */
  version?: number;
  /** Titel (für Modal-Überschriften). */
  title: string;
  /**
   * Vollständiges Dokument — nur erforderlich für die Freigabe (Vorbelegung
   * von valid_from/until/review_date). In der Slot-Ansicht ggf. nicht vorhanden;
   * dann wird ein Minimal-Stub verwendet.
   */
  doc?: Document | null;
  /** Wird nach jeder erfolgreichen Mutation aufgerufen (Coverage/Slots/Liste neu laden). */
  onChanged: (updated?: Document) => void;
  /** Kompakte Darstellung (kleinere Buttons) für die Slot-Liste. */
  compact?: boolean;
}

const baseBtn =
  "inline-flex items-center gap-1 rounded text-xs font-medium transition-colors disabled:opacity-50";

/**
 * Kontextabhängige Workflow-Aktionen je Dokument (Status + Rolle).
 *
 *   entwurf       → „Zur Prüfung einreichen" (submit)
 *   in_pruefung   → „Freigeben" + „Zurückweisen" (nur inhaber/qmb)
 *   freigegeben /
 *   abgelaufen    → „Neue Version" + „Archivieren" (archive nur inhaber/qmb)
 *
 * Plus jederzeit: „Versionen" (Historie). Aktionen, die die Rolle nicht darf,
 * werden ausgeblendet bzw. mit Hinweis deaktiviert. friendlyError für 403/409.
 */
export function WorkflowActions({
  docId,
  status,
  version,
  title,
  doc,
  onChanged,
  compact = false,
}: WorkflowActionsProps) {
  const { user } = useAuth();
  const approver = canApprove(user?.role as UserRole | undefined);

  const [busy, setBusy] = useState<null | string>(null);
  const [error, setError] = useState<string | null>(null);
  const [showReject, setShowReject] = useState(false);
  const [showRelease, setShowRelease] = useState(false);
  const [showVersions, setShowVersions] = useState(false);
  const [confirmArchive, setConfirmArchive] = useState(false);

  const pad = compact ? "px-2 py-1" : "px-2.5 py-1.5";

  async function run(key: string, fn: () => Promise<Document>) {
    setBusy(key);
    setError(null);
    try {
      const updated = await fn();
      onChanged(updated);
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(null);
    }
  }

  /** Stub-Dokument für die Release-Modal-Vorbelegung, falls kein volles doc vorliegt. */
  const releaseDoc: Document =
    doc ??
    ({
      id: docId,
      title,
      status,
      version: version ?? 1,
      valid_from: null,
      valid_until: null,
      review_date: null,
    } as unknown as Document);

  return (
    <>
      {showReject && (
        <RejectDocModal
          docId={docId}
          docTitle={title}
          onClose={() => setShowReject(false)}
          onRejected={(updated) => {
            setShowReject(false);
            onChanged(updated);
          }}
        />
      )}
      {showRelease && (
        <ReleaseDocModal
          doc={releaseDoc}
          onClose={() => setShowRelease(false)}
          onReleased={(updated) => {
            setShowRelease(false);
            onChanged(updated);
          }}
        />
      )}
      {showVersions && (
        <VersionsModal docId={docId} docTitle={title} onClose={() => setShowVersions(false)} />
      )}

      <div className="flex flex-wrap items-center gap-1.5">
        {/* entwurf: Inhaber/QMB geben direkt frei (klare Hauptaktion); „zur Prüfung
            einreichen" ist nur der optionale Vier-Augen-Schritt (de-emphasized).
            Pflegekräfte (kein Freigaberecht) reichen ein. */}
        {status === "entwurf" && (
          approver ? (
            <>
              <button
                type="button"
                onClick={() => setShowRelease(true)}
                disabled={busy !== null}
                className={`${baseBtn} ${pad} bg-green-600 text-white border border-green-600 hover:bg-green-700`}
                title="Dokument als fertig freigeben — danach zählt es in der Prüfungsmappe."
              >
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                </svg>
                Freigeben
              </button>
              <button
                type="button"
                onClick={() => run("submit", () => submitDocument(docId))}
                disabled={busy !== null}
                className="text-[11px] text-gray-400 underline hover:text-gray-600 disabled:opacity-50"
                title="Optional (Vier-Augen-Prinzip): erst von einer zweiten Person prüfen lassen, dann freigeben. Für Einzeldienste nicht nötig."
              >
                {busy === "submit" ? "…" : "oder: zur Prüfung einreichen"}
              </button>
            </>
          ) : (
            <button
              type="button"
              onClick={() => run("submit", () => submitDocument(docId))}
              disabled={busy !== null}
              className={`${baseBtn} ${pad} bg-blue-50 text-blue-700 border border-blue-200 hover:bg-blue-100`}
              title="Zur Prüfung einreichen — Inhaber/QMB gibt anschließend frei."
            >
              {busy === "submit" ? (
                <span className="w-3 h-3 border-2 border-current border-t-transparent rounded-full animate-spin" />
              ) : null}
              Zur Prüfung einreichen
            </button>
          )
        )}

        {/* in_pruefung → release + reject (nur inhaber/qmb) */}
        {status === "in_pruefung" && (
          approver ? (
            <>
              <button
                type="button"
                onClick={() => setShowRelease(true)}
                disabled={busy !== null}
                className={`${baseBtn} ${pad} bg-green-50 text-green-700 border border-green-200 hover:bg-green-100`}
                title="Freigeben"
              >
                Freigeben
              </button>
              <button
                type="button"
                onClick={() => setShowReject(true)}
                disabled={busy !== null}
                className={`${baseBtn} ${pad} bg-red-50 text-red-700 border border-red-200 hover:bg-red-100`}
                title="Zurückweisen"
              >
                Zurückweisen
              </button>
            </>
          ) : (
            <span
              className={`${baseBtn} ${pad} bg-gray-50 text-gray-400 border border-gray-200 cursor-not-allowed`}
              title="Nur Inhaber oder QMB dürfen freigeben/zurückweisen."
            >
              Wartet auf Prüfung (Inhaber/QMB)
            </span>
          )
        )}

        {/* freigegeben / abgelaufen → neue Version + archivieren */}
        {isReleasedLike(status) && (
          <>
            <button
              type="button"
              onClick={() => run("new-version", () => newDocumentVersion(docId))}
              disabled={busy !== null}
              className={`${baseBtn} ${pad} bg-petrol-50 text-petrol-700 hover:bg-petrol-100`}
              title="Neue Version als Entwurf anlegen"
            >
              {busy === "new-version" ? (
                <span className="w-3 h-3 border-2 border-current border-t-transparent rounded-full animate-spin" />
              ) : null}
              Neue Version
            </button>
            {approver ? (
              confirmArchive ? (
                <span className="inline-flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => run("archive", () => archiveDocument(docId))}
                    disabled={busy !== null}
                    className={`${baseBtn} ${pad} bg-gray-700 text-white hover:bg-gray-800`}
                  >
                    {busy === "archive" ? "…" : "Archivieren?"}
                  </button>
                  <button
                    type="button"
                    onClick={() => setConfirmArchive(false)}
                    className={`${baseBtn} ${pad} bg-gray-100 text-gray-600 hover:bg-gray-200`}
                  >
                    Abbruch
                  </button>
                </span>
              ) : (
                <button
                  type="button"
                  onClick={() => setConfirmArchive(true)}
                  disabled={busy !== null}
                  className={`${baseBtn} ${pad} bg-gray-50 text-gray-600 border border-gray-200 hover:bg-gray-100`}
                  title="Archivieren"
                >
                  Archivieren
                </button>
              )
            ) : null}
          </>
        )}

        {/* Versionshistorie — immer verfügbar */}
        <button
          type="button"
          onClick={() => setShowVersions(true)}
          className={`${baseBtn} ${pad} text-gray-500 hover:bg-gray-100`}
          title="Versionshistorie anzeigen"
        >
          <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          Versionen
        </button>
      </div>

      {/* Hinweis für Entwürfe: erklärt „Freigeben" in einfacher Sprache */}
      {status === "entwurf" && (
        <p className={`text-[11px] text-gray-500 ${compact ? "mt-1" : "mt-1.5"} max-w-md leading-relaxed`}>
          {approver
            ? "Freigeben bedeutet: Das Dokument ist fertig und zählt ab dann in der Prüfungsmappe. Tipp: vorher mit der Ansehen-Schaltfläche anschauen und mit Ihren Angaben befüllen."
            : "Mit Zur-Prüfung-einreichen geht der Entwurf an Inhaber:in/QMB. Erst nach deren Freigabe zählt er in der Prüfungsmappe."}
        </p>
      )}

      {error && <p className="text-xs text-red-600 mt-1 max-w-md">{error}</p>}
    </>
  );
}
