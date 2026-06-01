"use client";

/**
 * ResearchCard — Eine Karte fuer eine Research-Frage.
 *
 * Zustaende:
 *   * collapsed: Prio-Badge | Titel | Kategorie | Chevron + Snippet + Footer.
 *   * expanded:  spannt 2 Spalten (im Grid-Eltern via ``col-span-2``-Klasse) —
 *                Volltext, Akzeptanzkriterien (Checklist), erwartete Quellen,
 *                Atlas-Pflicht-IDs, prominente Drop-Zone, Upload-Liste,
 *                Status-Toggle.
 *
 * Animation: grid-rows-Trick ``[grid-template-rows:0fr]`` -> ``1fr`` fuer
 * smooth Auf-/Zuklappen ohne fixierte Hoehe. Funktioniert auch wenn der Body
 * lazy-geladen wird, weil das innere div einfach mitwaechst.
 *
 * Wichtig: Diese Komponente ist UI-only fuer die EXPANDED-Strukturen.
 * Daten-Fetching (Detail, Upload, Status-PUT) macht der Eltern-Container, der
 * Callbacks reinreicht.
 */

import { useEffect, useState } from "react";
import { apiFetch, ApiRequestError, apiUpload, apiUrl } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Badge, Button, Card, Textarea } from "@/components/ui";
import type { BadgeTone } from "@/components/ui";
import { cn } from "@/lib/cn";
import { AcceptanceChecklist } from "./AcceptanceChecklist";
import { AtlasPflichtPills, QuellenPills } from "./QuellenPills";
import { UploadDropzone } from "./UploadDropzone";
import type {
  ResearchQuestionDetail,
  ResearchQuestionListItem,
  ResearchStatus,
  ResearchUpload,
  ResearchUploadResponse,
} from "@/lib/types";

const STATUS_OPTIONS: { value: ResearchStatus; label: string }[] = [
  { value: "offen", label: "Offen" },
  { value: "in-research", label: "In Research" },
  { value: "abgeschlossen", label: "Abgeschlossen" },
];

function statusTone(s: string): BadgeTone {
  if (s === "offen") return "yellow";
  if (s === "in-research") return "petrol";
  if (s === "abgeschlossen") return "green";
  return "gray";
}

function statusLabel(s: string): string {
  if (s === "offen") return "Offen";
  if (s === "in-research") return "In Research";
  if (s === "abgeschlossen") return "Abgeschlossen";
  return s;
}

function prioBadgeClasses(p: string): string {
  if (p === "p0") return "border-red-500 bg-red-50 text-red-700";
  if (p === "p1") return "border-amber-500 bg-amber-50 text-amber-800";
  if (p === "p2") return "border-gray-400 bg-gray-100 text-gray-700";
  return "border-gray-300 bg-gray-50 text-gray-600";
}

function formatBytes(size: number): string {
  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
  return `${(size / 1024 / 1024).toFixed(2)} MB`;
}

function formatDateTime(iso: string): string {
  try {
    return new Date(iso).toLocaleString("de-DE", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

function RichText({ text }: { text: string }) {
  const lines = text.split("\n");
  const blocks: Array<{ type: "h" | "p"; content: string }> = [];
  let buffer: string[] = [];

  function flush() {
    if (buffer.length > 0) {
      blocks.push({ type: "p", content: buffer.join("\n") });
      buffer = [];
    }
  }

  for (const line of lines) {
    const m = /^(#{1,3})\s+(.+)$/.exec(line);
    if (m) {
      flush();
      blocks.push({ type: "h", content: m[2] });
    } else {
      buffer.push(line);
    }
  }
  flush();

  return (
    <div className="text-sm leading-relaxed text-gray-800">
      {blocks.map((b, i) =>
        b.type === "h" ? (
          <h5
            key={i}
            className="mt-3 mb-1 font-mono text-sm font-semibold text-petrol-700 first:mt-0"
          >
            ## {b.content}
          </h5>
        ) : (
          <p key={i} className="whitespace-pre-wrap">
            {b.content}
          </p>
        ),
      )}
    </div>
  );
}

interface Props {
  item: ResearchQuestionListItem;
  /** Eltern-State-Update: Status-Wechsel propagieren (fuer Counter). */
  onStatusChange: (id: string, newStatus: string) => void;
  userLookup?: Record<number, string>;
  /** Erlaubt forciertes Aufklappen — sonst lokaler State. */
  defaultExpanded?: boolean;
}

export function ResearchCard({
  item,
  onStatusChange,
  userLookup,
  defaultExpanded = false,
}: Props) {
  const { user } = useAuth();
  const [expanded, setExpanded] = useState(defaultExpanded);
  const [detail, setDetail] = useState<ResearchQuestionDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusBusy, setStatusBusy] = useState(false);
  const [statusDraft, setStatusDraft] = useState<string>(item.status);

  // Upload-State
  const [pendingFile, setPendingFile] = useState<File | null>(null);
  const [uploadNotiz, setUploadNotiz] = useState("");
  const [uploadBusy, setUploadBusy] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  // Lazy-load detail on first expand.
  useEffect(() => {
    if (!expanded || detail !== null || loading) return;
    setLoading(true);
    setError(null);
    apiFetch<ResearchQuestionDetail>(
      `/api/admin/research/questions/${encodeURIComponent(item.id)}`,
    )
      .then((d) => {
        setDetail(d);
        setStatusDraft(d.status);
      })
      .catch((e) => {
        if (e instanceof ApiRequestError) {
          setError(`Detail konnte nicht geladen werden (${e.status}): ${e.detail}`);
        } else {
          setError("Detail konnte nicht geladen werden — Netzwerkfehler.");
        }
      })
      .finally(() => setLoading(false));
  }, [expanded, detail, loading, item.id]);

  // Aussen-Status updates spiegeln, wenn die Karte zugeklappt ist.
  useEffect(() => {
    setStatusDraft(item.status);
  }, [item.status]);

  function toggle() {
    setExpanded((v) => !v);
  }

  function handleHeaderKeyDown(e: React.KeyboardEvent<HTMLDivElement>) {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      toggle();
    }
  }

  function stopProp(e: React.MouseEvent | React.KeyboardEvent) {
    e.stopPropagation();
  }

  async function handleSaveStatus() {
    if (statusDraft === item.status) return;
    setStatusBusy(true);
    setError(null);
    try {
      const updated = await apiFetch<ResearchQuestionDetail>(
        `/api/admin/research/questions/${encodeURIComponent(item.id)}/status`,
        {
          method: "PUT",
          body: JSON.stringify({ status: statusDraft }),
          headers: { "Content-Type": "application/json" },
        },
      );
      setDetail(updated);
      onStatusChange(item.id, updated.status);
    } catch (err) {
      if (err instanceof ApiRequestError) {
        setError(`Status-Update fehlgeschlagen (${err.status}): ${err.detail}`);
      } else {
        setError("Status-Update fehlgeschlagen — Netzwerkfehler.");
      }
    } finally {
      setStatusBusy(false);
    }
  }

  async function handleUpload() {
    if (!pendingFile) return;
    setUploadBusy(true);
    setUploadError(null);
    const form = new FormData();
    form.append("file", pendingFile);
    if (uploadNotiz.trim().length > 0) {
      form.append("notiz", uploadNotiz.trim());
    }
    try {
      const res = await apiUpload<ResearchUploadResponse>(
        `/api/admin/research/questions/${encodeURIComponent(item.id)}/upload`,
        form,
      );
      const localUpload: ResearchUpload = {
        id: res.upload_id,
        question_id: res.question_id,
        filename: res.filename,
        size_bytes: res.size_bytes,
        content_type: pendingFile.type || "application/octet-stream",
        uploaded_by_user_id: user?.id ?? null,
        uploaded_at: new Date().toISOString(),
        notiz: uploadNotiz.trim().length > 0 ? uploadNotiz.trim() : null,
      };
      setDetail((prev) =>
        prev === null ? prev : { ...prev, uploads: [localUpload, ...prev.uploads] },
      );
      setPendingFile(null);
      setUploadNotiz("");
    } catch (e) {
      if (e instanceof ApiRequestError) {
        if (e.status === 415) {
          setUploadError(
            `Dateiformat nicht erlaubt: ${e.detail}. Nur echte PDF- oder DOCX-Dateien werden akzeptiert.`,
          );
        } else if (e.status === 413) {
          setUploadError(`Datei zu gross: ${e.detail}`);
        } else if (e.status === 403) {
          setUploadError("Sie haben keine Berechtigung fuer R&D-Uploads (nur Inhaber/QMB).");
        } else {
          setUploadError(`Upload fehlgeschlagen (${e.status}): ${e.detail}`);
        }
      } else {
        setUploadError("Upload fehlgeschlagen — Netzwerkfehler.");
      }
    } finally {
      setUploadBusy(false);
    }
  }

  async function handleDeleteUpload(uploadId: number) {
    if (!window.confirm("Diesen Upload wirklich loeschen?")) return;
    try {
      await apiFetch<void>(
        `/api/admin/research/questions/${encodeURIComponent(item.id)}/uploads/${uploadId}`,
        { method: "DELETE" },
      );
      setDetail((prev) =>
        prev === null
          ? prev
          : { ...prev, uploads: prev.uploads.filter((u) => u.id !== uploadId) },
      );
    } catch (e) {
      if (e instanceof ApiRequestError) {
        setError(`Loeschen fehlgeschlagen (${e.status}): ${e.detail}`);
      } else {
        setError("Loeschen fehlgeschlagen — Netzwerkfehler.");
      }
    }
  }

  function handleDownload(uploadId: number) {
    const path = `/api/admin/research/questions/${encodeURIComponent(item.id)}/uploads/${uploadId}/download`;
    window.open(apiUrl(path), "_blank", "noopener,noreferrer");
  }

  const uploads = detail?.uploads ?? [];
  const uploadCount = detail ? uploads.length : item.upload_count;
  const headerId = `research-card-${item.id}-header`;
  const bodyId = `research-card-${item.id}-body`;

  // Snippet fuer collapsed state — bevor detail geladen wurde, zeigen wir den
  // Titel als sekundaere Info; sobald detail geladen ist, koennen wir auch
  // ohne Aufklappen den Frage-Anfang vorbloecken. Hier sicherheitshalber den
  // Titel-Bereich nutzen, damit das Layout stabil bleibt.
  const collapsedSnippet = detail?.frage
    ? detail.frage.split("\n").find((l) => l.trim() && !l.startsWith("#"))?.slice(0, 240)
    : null;

  return (
    <Card
      className={cn(
        "transition-all duration-200",
        expanded
          ? "col-span-1 border-petrol-400 shadow-md md:col-span-2"
          : "hover:border-petrol-300 hover:shadow-md",
      )}
    >
      {/* HEADER — komplett klickbar */}
      <div
        id={headerId}
        role="button"
        tabIndex={0}
        aria-expanded={expanded}
        aria-controls={bodyId}
        onClick={toggle}
        onKeyDown={handleHeaderKeyDown}
        className="flex cursor-pointer select-none flex-col gap-2 rounded-t-xl border-b border-gray-100 px-5 py-4 focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-inset"
      >
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={cn(
              "inline-flex h-6 min-w-[36px] items-center justify-center rounded-md border-[1.5px] px-2 text-[11px] font-extrabold tracking-wider",
              prioBadgeClasses(item.prioritaet),
            )}
          >
            {item.prioritaet.toUpperCase()}
          </span>
          <h3 className="flex-1 text-base font-semibold leading-snug text-petrol-800">
            {item.titel}
          </h3>
          <Badge tone="petrol" className="capitalize">
            {item.kategorie}
          </Badge>
          <Badge tone={statusTone(item.status)} dot>
            {statusLabel(item.status)}
          </Badge>
          <ChevronIcon expanded={expanded} />
        </div>
        {!expanded && (
          <>
            {collapsedSnippet ? (
              <p className="line-clamp-3 text-sm leading-snug text-gray-700">
                {collapsedSnippet}
              </p>
            ) : (
              <p className="text-xs text-gray-500">
                Klicken zum Aufklappen — Frage, Akzeptanzkriterien und Upload anzeigen.
              </p>
            )}
            <div className="border-t border-gray-100 pt-2 text-[11px] text-gray-500">
              {uploadCount} {uploadCount === 1 ? "Upload" : "Uploads"} · ID{" "}
              <span className="font-mono">{item.id}</span>
            </div>
          </>
        )}
      </div>

      {/* BODY — animated reveal */}
      <div
        id={bodyId}
        aria-hidden={!expanded}
        className={cn(
          "grid transition-[grid-template-rows] duration-300 ease-out",
          expanded ? "grid-rows-[1fr]" : "grid-rows-[0fr]",
        )}
      >
        <div className="overflow-hidden">
          {expanded && (
            <div className="space-y-5 px-5 py-5" onClick={stopProp}>
              {error && (
                <p
                  className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
                  role="alert"
                >
                  {error}
                </p>
              )}
              {loading && !detail && (
                <p className="text-sm text-gray-500">Detail wird geladen …</p>
              )}

              {detail && (
                <>
                  {/* Forschungsfrage */}
                  <section>
                    <BlockHeading>Forschungsfrage</BlockHeading>
                    <div className="rounded-md border border-gray-100 bg-gray-50 p-3">
                      <RichText text={detail.frage} />
                    </div>
                  </section>

                  {/* Akzeptanzkriterien */}
                  <section>
                    <BlockHeading>Akzeptanzkriterien</BlockHeading>
                    <AcceptanceChecklist text={detail.akzeptanzkriterien} />
                  </section>

                  {/* Quellen + Atlas-Pflichten als 2-Spalter */}
                  <section className="grid grid-cols-1 gap-5 md:grid-cols-2">
                    <div>
                      <BlockHeading>Erwartete Quellen</BlockHeading>
                      <QuellenPills text={detail.erwartete_quellen} />
                    </div>
                    <div>
                      <BlockHeading>Atlas-Pflicht-IDs</BlockHeading>
                      <AtlasPflichtPills ids={detail.atlas_pflicht_ids} />
                    </div>
                  </section>

                  {/* Drop-Zone */}
                  <section>
                    <BlockHeading>Recherche-Report hochladen</BlockHeading>
                    <UploadDropzone
                      onFile={(f) => {
                        setPendingFile(f);
                        setUploadError(null);
                      }}
                      disabled={uploadBusy}
                    />
                    {pendingFile && (
                      <div className="mt-2 flex flex-wrap items-center gap-2 rounded-md border border-petrol-200 bg-petrol-50 px-3 py-2 text-xs text-petrol-800">
                        <span className="font-medium">{pendingFile.name}</span>
                        <span className="text-gray-600">
                          ({formatBytes(pendingFile.size)})
                        </span>
                        <button
                          type="button"
                          onClick={() => setPendingFile(null)}
                          className="ml-auto text-xs text-petrol-700 underline-offset-2 hover:underline"
                        >
                          Entfernen
                        </button>
                      </div>
                    )}
                    <div className="mt-3">
                      <Textarea
                        label="Optionale Notiz zum Upload"
                        placeholder="z. B. 'DNQP 2020 + AWMF konsolidiert, MD-Pruefblick ergaenzt'"
                        value={uploadNotiz}
                        onChange={(e) => setUploadNotiz(e.target.value)}
                        rows={2}
                        disabled={uploadBusy}
                        maxLength={500}
                      />
                    </div>
                    <div className="mt-3 flex items-center gap-2">
                      <Button
                        type="button"
                        variant="primary"
                        size="md"
                        onClick={handleUpload}
                        loading={uploadBusy}
                        disabled={uploadBusy || !pendingFile}
                      >
                        {uploadBusy ? "Wird hochgeladen …" : "PDF/DOCX hochladen"}
                      </Button>
                    </div>
                    {uploadError && (
                      <p
                        className="mt-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
                        role="alert"
                      >
                        {uploadError}
                      </p>
                    )}
                  </section>

                  {/* Uploads-Liste */}
                  <section>
                    <BlockHeading>Bisherige Uploads ({uploads.length})</BlockHeading>
                    {uploads.length === 0 ? (
                      <p className="text-sm italic text-gray-500">
                        Noch keine Uploads. Erste PDF/DOCX oben ablegen.
                      </p>
                    ) : (
                      <ul className="m-0 flex list-none flex-col gap-2 p-0">
                        {uploads.map((up) => {
                          const own =
                            user != null &&
                            up.uploaded_by_user_id != null &&
                            up.uploaded_by_user_id === user.id;
                          const uploaderLabel =
                            up.uploaded_by_user_id != null
                              ? (userLookup?.[up.uploaded_by_user_id] ??
                                `User #${up.uploaded_by_user_id}`)
                              : "—";
                          return (
                            <li
                              key={up.id}
                              className="flex flex-wrap items-start gap-3 rounded-lg border border-gray-200 bg-[#F8FBFC] p-3"
                            >
                              <span className="text-xl" aria-hidden="true">📄</span>
                              <div className="min-w-0 flex-1">
                                <div className="break-all text-sm font-semibold text-petrol-800">
                                  {up.filename}
                                </div>
                                <div className="text-xs text-gray-500">
                                  {formatDateTime(up.uploaded_at)} · {uploaderLabel} ·{" "}
                                  {formatBytes(up.size_bytes)}
                                </div>
                                {up.notiz && (
                                  <div className="mt-1 text-xs italic text-gray-700">
                                    „{up.notiz}"
                                  </div>
                                )}
                              </div>
                              <div className="flex shrink-0 flex-col gap-1.5">
                                <button
                                  type="button"
                                  onClick={() => handleDownload(up.id)}
                                  className="rounded-md border border-petrol-600 bg-white px-3 py-1 text-xs font-semibold text-petrol-700 hover:bg-petrol-50"
                                >
                                  Download
                                </button>
                                {own && (
                                  <button
                                    type="button"
                                    onClick={() => handleDeleteUpload(up.id)}
                                    className="rounded-md border border-red-500 bg-white px-3 py-1 text-xs font-semibold text-red-700 hover:bg-red-50"
                                  >
                                    Loeschen
                                  </button>
                                )}
                              </div>
                            </li>
                          );
                        })}
                      </ul>
                    )}
                  </section>

                  {/* Status-Toggle */}
                  <section className="flex flex-wrap items-center gap-3 border-t border-gray-100 pt-4">
                    <label
                      htmlFor={`status-${item.id}`}
                      className="text-[11px] font-semibold uppercase tracking-wider text-gray-500"
                    >
                      Status
                    </label>
                    <select
                      id={`status-${item.id}`}
                      value={statusDraft}
                      onChange={(e) => setStatusDraft(e.target.value)}
                      disabled={statusBusy}
                      className="rounded-md border border-gray-300 bg-white px-3 py-1.5 text-sm focus:border-cta focus:outline-none"
                    >
                      {STATUS_OPTIONS.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                    <Button
                      type="button"
                      variant="primary"
                      size="md"
                      onClick={handleSaveStatus}
                      loading={statusBusy}
                      disabled={statusBusy || statusDraft === item.status}
                      className="ml-auto"
                    >
                      Status speichern
                    </Button>
                  </section>
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </Card>
  );
}

function BlockHeading({ children }: { children: React.ReactNode }) {
  return (
    <h4 className="mb-2 text-[11px] font-bold uppercase tracking-wider text-petrol-600">
      {children}
    </h4>
  );
}

function ChevronIcon({ expanded }: { expanded: boolean }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 20 20"
      className={cn(
        "h-5 w-5 shrink-0 text-petrol-700 transition-transform duration-200",
        expanded ? "rotate-180" : "rotate-0",
      )}
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <polyline points="5 7 10 13 15 7" />
    </svg>
  );
}

