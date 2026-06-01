"use client";

/**
 * MappenSnapshotsPanel — UI fuer Mappen-Snapshots (Issue #272).
 *
 * Funktionsumfang
 * ---------------
 *   - Liste aller Snapshots der aktiven Org (neueste zuerst).
 *   - Inline-Form "Snapshot erstellen" mit optionalem Label (max. 120 Zeichen).
 *   - Download-Button pro Snapshot (oeffnet `/api/mappe/snapshots/{id}/download`
 *     im neuen Tab — Browser uebernimmt den ZIP-Download direkt).
 *   - Loesch-Button mit Bestaetigungs-Dialog.
 *
 * Backend
 * -------
 *   - GET    /api/mappe/snapshots                  — Liste
 *   - POST   /api/mappe/snapshot                   — neuen Snapshot erzeugen
 *   - GET    /api/mappe/snapshots/{id}/download    — ZIP-Download
 *   - DELETE /api/mappe/snapshots/{id}             — Loeschen
 *
 * Tenant-Isolation laeuft am Backend ueber `ctx.org_id`.
 */

import { useCallback, useEffect, useState } from "react";

import { apiFetch, apiUrl, ApiRequestError } from "@/lib/api";
import { Alert, Button, Card, Input, Spinner } from "@/components/ui";

// ─── Typen ──────────────────────────────────────────────────────────────────

interface SnapshotResponse {
  id: number;
  created_at: string;
  created_by: number | null;
  label: string | null;
  size_bytes: number;
  item_count: number;
}

// ─── Helpers ────────────────────────────────────────────────────────────────

function friendlyError(err: unknown): string {
  if (err instanceof ApiRequestError) {
    return err.message || `Fehler ${err.status}`;
  }
  return err instanceof Error ? err.message : "Unbekannter Fehler";
}

function formatDate(iso: string): string {
  try {
    const d = new Date(iso);
    return d.toLocaleString("de-DE", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

// ─── Komponente ─────────────────────────────────────────────────────────────

export function MappenSnapshotsPanel() {
  const [snaps, setSnaps] = useState<SnapshotResponse[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [label, setLabel] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [rowError, setRowError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoadError(null);
    try {
      const list = await apiFetch<SnapshotResponse[]>("/api/mappe/snapshots");
      setSnaps(list);
    } catch (err) {
      setLoadError(friendlyError(err));
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  const submitCreate = useCallback(async () => {
    setCreating(true);
    setCreateError(null);
    try {
      const trimmed = label.trim();
      const body = trimmed ? { label: trimmed } : {};
      const created = await apiFetch<SnapshotResponse>("/api/mappe/snapshot", {
        method: "POST",
        body: JSON.stringify(body),
      });
      setSnaps((prev) => (prev ? [created, ...prev] : [created]));
      setLabel("");
      setCreateOpen(false);
    } catch (err) {
      setCreateError(friendlyError(err));
    } finally {
      setCreating(false);
    }
  }, [label]);

  const remove = useCallback(async (id: number) => {
    if (!window.confirm("Diesen Snapshot wirklich loeschen?")) return;
    setBusyId(id);
    setRowError(null);
    try {
      await apiFetch(`/api/mappe/snapshots/${id}`, { method: "DELETE" });
      setSnaps((prev) => (prev ? prev.filter((s) => s.id !== id) : prev));
    } catch (err) {
      setRowError(friendlyError(err));
    } finally {
      setBusyId(null);
    }
  }, []);

  const downloadUrl = (id: number): string =>
    apiUrl(`/api/mappe/snapshots/${id}/download`);

  if (snaps === null && !loadError) {
    return <Spinner />;
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <h2 style={{ margin: 0, fontSize: "1rem", fontWeight: 600 }}>
          Snapshots
        </h2>
        {!createOpen && (
          <Button variant="primary" size="sm" onClick={() => setCreateOpen(true)}>
            + Snapshot erstellen
          </Button>
        )}
      </div>

      {loadError && <Alert tone="error">{loadError}</Alert>}
      {rowError && <Alert tone="error">{rowError}</Alert>}

      {createOpen && (
        <Card>
          <div style={{ padding: "0.75rem" }}>
            <Input
              label="Label (optional)"
              value={label}
              onChange={(e) => setLabel(e.target.value)}
              maxLength={120}
              placeholder="z.B. Vor Pruefung Mai 2026"
              disabled={creating}
              autoFocus
            />
            {createError && <Alert tone="error">{createError}</Alert>}
            <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.5rem" }}>
              <Button variant="primary" onClick={submitCreate} disabled={creating}>
                {creating ? "Erzeuge…" : "Erstellen"}
              </Button>
              <Button
                variant="secondary"
                onClick={() => {
                  setCreateOpen(false);
                  setLabel("");
                  setCreateError(null);
                }}
                disabled={creating}
              >
                Abbrechen
              </Button>
            </div>
          </div>
        </Card>
      )}

      {snaps && snaps.length === 0 && !loadError && (
        <p style={{ color: "var(--muted, #666)", fontSize: "0.9rem", margin: 0 }}>
          Noch keine Snapshots vorhanden.
        </p>
      )}

      {snaps && snaps.length > 0 && (
        <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "flex", flexDirection: "column", gap: "0.5rem" }}>
          {snaps.map((s) => (
            <li key={s.id}>
              <Card>
                <div
                  style={{
                    padding: "0.6rem 0.75rem",
                    display: "flex",
                    alignItems: "center",
                    gap: "0.5rem",
                    justifyContent: "space-between",
                  }}
                >
                  <div style={{ minWidth: 0, flex: 1 }}>
                    <div
                      style={{
                        fontWeight: 600,
                        fontSize: "0.9rem",
                        whiteSpace: "nowrap",
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                      }}
                    >
                      {s.label || `Snapshot #${s.id}`}
                    </div>
                    <div style={{ fontSize: "0.78rem", color: "#666" }}>
                      {formatDate(s.created_at)} · {s.item_count} Items · {formatSize(s.size_bytes)}
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: "0.5rem" }}>
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => window.open(downloadUrl(s.id), "_blank")}
                      disabled={busyId === s.id}
                    >
                      Download
                    </Button>
                    <Button
                      variant="danger"
                      size="sm"
                      onClick={() => void remove(s.id)}
                      disabled={busyId === s.id}
                    >
                      {busyId === s.id ? "Loesche…" : "Loeschen"}
                    </Button>
                  </div>
                </div>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
