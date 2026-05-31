"use client";

/**
 * SnapshotPanel — Mappen-Snapshots erstellen, listen, downloaden, loeschen.
 *
 * Issue #272: Inhaber friert den aktuellen Mappen-Stand als ZIP ein (PDFs +
 * manifest.json). Pro Org max. 10 Snapshots (Auto-Rotation im Backend).
 *
 * UX-Flow:
 *   1) "Snapshot erstellen" oeffnet ein Modal mit optionaler Label-Eingabe.
 *   2) Nach Erfolg taucht der neue Snapshot oben in der Liste auf.
 *   3) Pro Eintrag: Download (ZIP-Stream) + Loeschen (mit Confirm).
 *
 * Tenant-/Role-Gate steckt im Backend. Wir bauen die UI defensiv (alle
 * Buttons sind sichtbar; ein 403 vom Backend erscheint als Fehlermeldung).
 */

import { useCallback, useEffect, useState } from "react";

import { Alert, Button, Card, CardBody, CardHeader, CardTitle, EmptyState, Field, Input, Spinner } from "@/components/ui";
import { apiBlob, apiFetch, ApiRequestError } from "@/lib/api";

interface Snapshot {
  id: number;
  created_at: string;
  created_by: number | null;
  label: string | null;
  size_bytes: number;
  item_count: number;
}

function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function friendly(err: unknown, fallback: string): string {
  if (err instanceof ApiRequestError) {
    if (err.status === 403) return "Keine Berechtigung — nur Inhaber und Q&MB.";
    if (err.status === 404) return "Snapshot nicht gefunden.";
    if (err.status === 410) return "Snapshot-Datei ist nicht mehr verfuegbar.";
    return err.message || fallback;
  }
  return fallback;
}

export function SnapshotPanel() {
  const [snapshots, setSnapshots] = useState<Snapshot[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [label, setLabel] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [rowError, setRowError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoadError(null);
    try {
      const data = await apiFetch<Snapshot[]>("/api/mappe/snapshots");
      setSnapshots(data);
    } catch (err) {
      setLoadError(friendly(err, "Snapshots konnten nicht geladen werden."));
      setSnapshots([]);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleCreate(): Promise<void> {
    setCreating(true);
    setCreateError(null);
    try {
      const trimmed = label.trim();
      const snap = await apiFetch<Snapshot>("/api/mappe/snapshot", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ label: trimmed || null }),
      });
      setSnapshots((prev) => (prev ? [snap, ...prev] : [snap]));
      setLabel("");
      setModalOpen(false);
    } catch (err) {
      setCreateError(friendly(err, "Snapshot konnte nicht erstellt werden."));
    } finally {
      setCreating(false);
    }
  }

  async function handleDownload(snap: Snapshot): Promise<void> {
    setBusyId(snap.id);
    setRowError(null);
    try {
      const { blob, filename } = await apiBlob(
        `/api/mappe/snapshots/${snap.id}/download`,
      );
      const url = URL.createObjectURL(blob);
      const a = window.document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setRowError(friendly(err, "Download fehlgeschlagen."));
    } finally {
      setBusyId(null);
    }
  }

  async function handleDelete(snap: Snapshot): Promise<void> {
    const ok = window.confirm(
      `Snapshot vom ${formatDate(snap.created_at)} wirklich loeschen?`,
    );
    if (!ok) return;
    setBusyId(snap.id);
    setRowError(null);
    try {
      await apiFetch<void>(`/api/mappe/snapshots/${snap.id}`, {
        method: "DELETE",
      });
      setSnapshots((prev) => (prev ?? []).filter((s) => s.id !== snap.id));
    } catch (err) {
      setRowError(friendly(err, "Loeschen fehlgeschlagen."));
    } finally {
      setBusyId(null);
    }
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between gap-4">
          <CardTitle>Mappen-Snapshots</CardTitle>
          <Button
            variant="primary"
            size="sm"
            onClick={() => {
              setLabel("");
              setCreateError(null);
              setModalOpen(true);
            }}
          >
            Snapshot erstellen
          </Button>
        </div>
      </CardHeader>
      <CardBody>
        <p className="text-sm text-gray-600 mb-3">
          Friert den aktuellen Stand der Pruefungsmappe als ZIP ein (PDFs +
          manifest.json). Max. 10 Snapshots pro Organisation — der aelteste wird
          automatisch geloescht.
        </p>

        {loadError && (
          <Alert tone="error" className="mb-3">
            {loadError}
          </Alert>
        )}
        {rowError && (
          <Alert tone="error" className="mb-3">
            {rowError}
          </Alert>
        )}

        {snapshots === null ? (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <Spinner /> Lade Snapshots ...
          </div>
        ) : snapshots.length === 0 ? (
          <EmptyState
            title="Noch keine Snapshots"
            description="Erstellen Sie den ersten Snapshot, um den aktuellen Mappen-Stand revisionsfest abzulegen."
          />
        ) : (
          <ul className="divide-y divide-gray-200">
            {snapshots.map((snap) => (
              <li
                key={snap.id}
                className="py-3 flex items-center justify-between gap-4"
              >
                <div className="min-w-0">
                  <div className="text-sm font-medium text-gray-900 truncate">
                    {snap.label || `Snapshot #${snap.id}`}
                  </div>
                  <div className="text-xs text-gray-500">
                    {formatDate(snap.created_at)} - {snap.item_count} Dokumente
                    - {formatBytes(snap.size_bytes)}
                  </div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => void handleDownload(snap)}
                    disabled={busyId === snap.id}
                  >
                    Download
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => void handleDelete(snap)}
                    disabled={busyId === snap.id}
                  >
                    Loeschen
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </CardBody>

      {modalOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="snapshot-modal-title"
          className="fixed inset-0 z-40 flex items-center justify-center bg-black/40 p-4"
          onClick={(e) => {
            if (e.target === e.currentTarget) setModalOpen(false);
          }}
        >
          <div className="bg-white rounded-md shadow-lg w-full max-w-md p-5">
            <h2
              id="snapshot-modal-title"
              className="text-lg font-semibold text-gray-900 mb-2"
            >
              Snapshot erstellen
            </h2>
            <p className="text-sm text-gray-600 mb-4">
              Optional: Vergeben Sie ein Label (z.B. <em>Vor MD-Pruefung 2026</em>),
              um den Snapshot spaeter wiederzufinden.
            </p>
            <Field label="Label (optional)" htmlFor="snapshot-label">
              <Input
                id="snapshot-label"
                type="text"
                value={label}
                onChange={(e) => setLabel(e.target.value)}
                maxLength={120}
                disabled={creating}
                placeholder="z.B. Vor MD-Pruefung 2026"
              />
            </Field>

            {createError && (
              <Alert tone="error" className="mt-3">
                {createError}
              </Alert>
            )}

            <div className="flex justify-end gap-2 mt-5">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setModalOpen(false)}
                disabled={creating}
              >
                Abbrechen
              </Button>
              <Button
                variant="primary"
                size="sm"
                onClick={() => void handleCreate()}
                disabled={creating}
              >
                {creating ? "Erstelle ..." : "Snapshot erstellen"}
              </Button>
            </div>
          </div>
        </div>
      )}
    </Card>
  );
}

export default SnapshotPanel;
