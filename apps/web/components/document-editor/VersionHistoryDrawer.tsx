"use client";

/**
 * Versions-Historie fuer Document-Template-Drafts (Issue #266).
 *
 * Seitlicher Drawer mit:
 *   - Liste aller Versionen (neueste zuerst)
 *   - Diff-View: ausgewaehlte Version vs. aktueller Draft-Inhalt
 *   - Rollback-Button mit Bestaetigungs-Modal
 *
 * Backend-Routen unter /api/cockpit/document-drafts/{draftId}/...
 */
import { useCallback, useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { friendlyError } from "@/lib/errors";
import { Alert, Button, Spinner } from "@/components/ui";

interface VersionListItem {
  version_nr: number;
  created_at: string;
  created_by_email: string | null;
}

interface VersionDetail extends VersionListItem {
  content_html: string;
}

interface RestoreResponse {
  restored_from_version_nr: number;
  new_version_nr: number;
  content_html: string;
}

interface VersionHistoryDrawerProps {
  draftId: number;
  /** Aktueller Editor-Inhalt — wird gegen die Version diff'd. */
  currentContentHtml: string;
  onClose: () => void;
  /** Wird nach erfolgreichem Rollback mit dem restored HTML aufgerufen. */
  onRestored?: (newContentHtml: string, newVersionNr: number) => void;
}

function fmtDateTime(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleString("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/** Sehr einfacher Block-Diff: pro Zeile rot/gruen/grau. Reicht fuer das
 *  Akzeptieren/Verwerfen-Aha — kein voller Word-Diff. */
function renderDiffLines(oldHtml: string, newHtml: string) {
  const oldLines = oldHtml.split(/\r?\n/);
  const newLines = newHtml.split(/\r?\n/);
  const max = Math.max(oldLines.length, newLines.length);
  const rows: { kind: "same" | "add" | "del"; text: string }[] = [];
  for (let i = 0; i < max; i++) {
    const o = oldLines[i] ?? "";
    const n = newLines[i] ?? "";
    if (o === n) {
      rows.push({ kind: "same", text: o });
    } else {
      if (o) rows.push({ kind: "del", text: o });
      if (n) rows.push({ kind: "add", text: n });
    }
  }
  return rows;
}

export function VersionHistoryDrawer({
  draftId,
  currentContentHtml,
  onClose,
  onRestored,
}: VersionHistoryDrawerProps) {
  const [versions, setVersions] = useState<VersionListItem[] | null>(null);
  const [selected, setSelected] = useState<VersionDetail | null>(null);
  const [selectedNr, setSelectedNr] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [restoreOpen, setRestoreOpen] = useState(false);
  const [restoring, setRestoring] = useState(false);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await apiFetch<VersionListItem[]>(
        `/api/cockpit/document-drafts/${draftId}/versions`,
      );
      setVersions(list);
    } catch (e) {
      setError(friendlyError(e));
    } finally {
      setLoading(false);
    }
  }, [draftId]);

  useEffect(() => {
    void reload();
  }, [reload]);

  // Escape closes
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  async function selectVersion(nr: number) {
    setSelectedNr(nr);
    setSelected(null);
    try {
      const detail = await apiFetch<VersionDetail>(
        `/api/cockpit/document-drafts/${draftId}/versions/${nr}`,
      );
      setSelected(detail);
    } catch (e) {
      setError(friendlyError(e));
    }
  }

  async function confirmRestore() {
    if (selectedNr === null) return;
    setRestoring(true);
    setError(null);
    try {
      const res = await apiFetch<RestoreResponse>(
        `/api/cockpit/document-drafts/${draftId}/restore/${selectedNr}`,
        { method: "POST" },
      );
      setRestoreOpen(false);
      onRestored?.(res.content_html, res.new_version_nr);
      await reload();
    } catch (e) {
      if (e instanceof ApiRequestError && e.status === 404) {
        setError("Diese Version existiert nicht (mehr).");
      } else {
        setError(friendlyError(e));
      }
    } finally {
      setRestoring(false);
    }
  }

  const diffRows = selected
    ? renderDiffLines(selected.content_html, currentContentHtml)
    : null;

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 z-40 bg-black/40"
        onClick={onClose}
        aria-hidden
      />
      {/* Drawer */}
      <aside
        role="dialog"
        aria-modal="true"
        aria-label="Versions-Historie"
        className="fixed right-0 top-0 z-50 h-full w-full max-w-3xl bg-white shadow-2xl flex flex-col"
      >
        <header className="flex items-center justify-between border-b px-6 py-4">
          <h2 className="text-lg font-semibold">Versions-Historie</h2>
          <button
            type="button"
            onClick={onClose}
            className="text-sm text-gray-500 hover:text-gray-900"
            aria-label="Schliessen"
          >
            Schliessen
          </button>
        </header>

        {error && (
          <div className="px-6 py-3">
            <Alert tone="error">{error}</Alert>
          </div>
        )}

        <div className="flex flex-1 overflow-hidden">
          {/* Linke Liste */}
          <nav className="w-64 shrink-0 overflow-y-auto border-r">
            {loading && (
              <div className="p-6">
                <Spinner />
              </div>
            )}
            {!loading && versions && versions.length === 0 && (
              <p className="p-6 text-sm text-gray-500">
                Noch keine Versionen vorhanden.
              </p>
            )}
            {!loading && versions && versions.length > 0 && (
              <ul className="divide-y">
                {versions.map((v) => {
                  const active = v.version_nr === selectedNr;
                  return (
                    <li key={v.version_nr}>
                      <button
                        type="button"
                        onClick={() => selectVersion(v.version_nr)}
                        className={
                          "block w-full px-4 py-3 text-left text-sm hover:bg-gray-50 " +
                          (active ? "bg-blue-50 font-medium" : "")
                        }
                      >
                        <div>v{v.version_nr}</div>
                        <div className="text-xs text-gray-500">
                          {fmtDateTime(v.created_at)}
                        </div>
                        {v.created_by_email && (
                          <div className="truncate text-xs text-gray-400">
                            {v.created_by_email}
                          </div>
                        )}
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </nav>

          {/* Rechte Diff-Ansicht */}
          <section className="flex-1 overflow-y-auto px-6 py-4">
            {!selected && (
              <p className="text-sm text-gray-500">
                Waehle links eine Version, um die Aenderungen zum aktuellen
                Stand zu sehen.
              </p>
            )}
            {selected && diffRows && (
              <>
                <div className="mb-3 flex items-center justify-between">
                  <div>
                    <h3 className="text-base font-semibold">
                      Diff: v{selected.version_nr} - aktueller Stand
                    </h3>
                    <p className="text-xs text-gray-500">
                      Rot = nur in v{selected.version_nr} - Gruen = nur im
                      aktuellen Editor
                    </p>
                  </div>
                  <Button
                    variant="secondary"
                    onClick={() => setRestoreOpen(true)}
                  >
                    Auf v{selected.version_nr} zuruecksetzen
                  </Button>
                </div>
                <pre className="whitespace-pre-wrap rounded border bg-gray-50 p-3 text-xs leading-relaxed">
                  {diffRows.map((row, idx) => {
                    if (row.kind === "same") {
                      return (
                        <div key={idx} className="text-gray-700">
                          {row.text || " "}
                        </div>
                      );
                    }
                    if (row.kind === "del") {
                      return (
                        <div
                          key={idx}
                          className="bg-red-100 text-red-900"
                          aria-label="entfernt"
                        >
                          - {row.text}
                        </div>
                      );
                    }
                    return (
                      <div
                        key={idx}
                        className="bg-green-100 text-green-900"
                        aria-label="hinzugefuegt"
                      >
                        + {row.text}
                      </div>
                    );
                  })}
                </pre>
              </>
            )}
          </section>
        </div>
      </aside>

      {/* Bestaetigungs-Modal Rollback */}
      {restoreOpen && selectedNr !== null && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Rollback bestaetigen"
          className="fixed inset-0 z-[60] flex items-center justify-center bg-black/50"
        >
          <div className="w-full max-w-md rounded bg-white p-6 shadow-xl">
            <h3 className="text-lg font-semibold">Auf v{selectedNr} zuruecksetzen?</h3>
            <p className="mt-2 text-sm text-gray-600">
              Der Inhalt von Version {selectedNr} wird als neue, aktuelle
              Version uebernommen. Die Historie bleibt erhalten — du kannst
              jederzeit wieder auf eine andere Version zuruecksetzen.
            </p>
            <div className="mt-5 flex justify-end gap-3">
              <Button
                variant="secondary"
                onClick={() => setRestoreOpen(false)}
                disabled={restoring}
              >
                Abbrechen
              </Button>
              <Button
                variant="primary"
                onClick={confirmRestore}
                disabled={restoring}
              >
                {restoring ? "Setze zurueck …" : "Ja, zuruecksetzen"}
              </Button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
