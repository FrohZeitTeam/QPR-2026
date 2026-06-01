"use client";

/**
 * ResearchQuestionList — Karten-Liste aller Research-Fragen.
 *
 * UX-Design:
 * - GANZER Card-Header ist klickbar (cursor-pointer, onClick + Tastatur Enter/Space).
 * - Chevron-Icon rechts rotiert beim Aufklappen, damit der Zustand visuell klar ist.
 * - Hover-State (Border + Schatten) signalisiert: "diese Karte ist interaktiv".
 * - Status-Dropdown im Header stoppt Propagation, damit das Aufklappen nicht
 *   versehentlich getriggert wird.
 *
 * Expanded-State zeigt:
 * - Volle Frage (whitespace-pre-wrap, mit einfachem Markdown-Header-Detection).
 * - Erwartete Quellen + Akzeptanzkriterien als hervorgehobene Bloecke.
 * - Atlas-Pflicht-IDs als Badges.
 * - Prominenter Upload-Bereich (gross, Petrol-CTA) DIREKT gefolgt von der Upload-Liste.
 *
 * Detail-Daten werden lazy geladen (erst bei Expand).
 */

import { useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Badge, Card, CardBody, CardFooter, CardHeader } from "@/components/ui";
import type { BadgeTone } from "@/components/ui";
import { ResearchUploadButton } from "./ResearchUploadButton";
import { ResearchUploadList } from "./ResearchUploadList";
import type {
  ResearchQuestionDetail,
  ResearchQuestionListItem,
  ResearchStatus,
  ResearchUpload,
} from "@/lib/types";

const STATUS_OPTIONS: ResearchStatus[] = ["offen", "in-research", "abgeschlossen"];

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

function prioTone(p: string): BadgeTone {
  if (p === "p0") return "red";
  if (p === "p1") return "orange";
  if (p === "p2") return "gray";
  return "gray";
}

function prioLabel(p: string): string {
  if (p === "p0") return "P0 — kritisch";
  if (p === "p1") return "P1 — hoch";
  if (p === "p2") return "P2 — normal";
  return p.toUpperCase();
}

function formatDate(iso: string): string {
  try {
    return new Date(iso).toLocaleDateString("de-DE", {
      day: "numeric",
      month: "numeric",
      year: "numeric",
    });
  } catch {
    return iso;
  }
}

/**
 * Minimaler Markdown-Renderer: erkennt nur Sektions-Header (## bzw. # am
 * Zeilenanfang) und gibt sie als <h5> aus. Der Rest bleibt whitespace-pre-wrap.
 * Wir bauen bewusst KEINE volle Markdown-Lib — die Seed-Daten enthalten kein
 * komplexes Markdown, und wir wollen die Bundle-Size klein halten.
 */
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
    <div className="text-sm text-gray-800 leading-relaxed">
      {blocks.map((b, i) =>
        b.type === "h" ? (
          <h5
            key={i}
            className="mt-3 mb-1 text-sm font-semibold text-petrol-800 first:mt-0"
          >
            {b.content}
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

function ChevronIcon({ expanded }: { expanded: boolean }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 20 20"
      className={`h-5 w-5 shrink-0 text-petrol-700 transition-transform duration-200 ${
        expanded ? "rotate-180" : "rotate-0"
      }`}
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

interface CardProps {
  item: ResearchQuestionListItem;
  userLookup?: Record<number, string>;
  onStatusChange: (id: string, newStatus: string) => void;
}

function QuestionCard({ item, userLookup, onStatusChange }: CardProps) {
  const [expanded, setExpanded] = useState(false);
  const [detail, setDetail] = useState<ResearchQuestionDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusBusy, setStatusBusy] = useState(false);

  // Lazy-load Detail beim ersten Aufklappen — danach nur noch lokal mutieren.
  useEffect(() => {
    if (!expanded || detail !== null || loading) return;
    setLoading(true);
    setError(null);
    apiFetch<ResearchQuestionDetail>(
      `/api/admin/research/questions/${encodeURIComponent(item.id)}`,
    )
      .then((d) => setDetail(d))
      .catch((e) => {
        if (e instanceof ApiRequestError) {
          setError(`Detail konnte nicht geladen werden (${e.status}): ${e.detail}`);
        } else {
          setError("Detail konnte nicht geladen werden — Netzwerkfehler.");
        }
      })
      .finally(() => setLoading(false));
  }, [expanded, detail, loading, item.id]);

  async function handleStatusChange(e: React.ChangeEvent<HTMLSelectElement>) {
    const newStatus = e.target.value;
    if (newStatus === item.status) return;
    setStatusBusy(true);
    setError(null);
    try {
      const updated = await apiFetch<ResearchQuestionDetail>(
        `/api/admin/research/questions/${encodeURIComponent(item.id)}/status`,
        {
          method: "PUT",
          body: JSON.stringify({ status: newStatus }),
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

  function addUploadOptimistic(upload: ResearchUpload) {
    setDetail((prev) =>
      prev === null
        ? prev
        : { ...prev, uploads: [upload, ...prev.uploads] },
    );
  }

  function removeUpload(uploadId: number) {
    setDetail((prev) =>
      prev === null
        ? prev
        : { ...prev, uploads: prev.uploads.filter((u) => u.id !== uploadId) },
    );
  }

  function toggleExpand() {
    setExpanded((v) => !v);
  }

  function handleHeaderKeyDown(e: React.KeyboardEvent<HTMLDivElement>) {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      toggleExpand();
    }
  }

  // Klicks auf interaktive Inner-Controls (Status-Select etc.) NICHT propagieren.
  function stopHeaderClickPropagation(e: React.MouseEvent | React.KeyboardEvent) {
    e.stopPropagation();
  }

  // Upload-Counter aus den frischesten verfuegbaren Daten ableiten.
  const uploads = detail?.uploads ?? [];
  const uploadCount = detail ? uploads.length : item.upload_count;
  const latestUpload = uploads.length > 0
    ? uploads.reduce((a, b) =>
        new Date(a.uploaded_at).getTime() > new Date(b.uploaded_at).getTime() ? a : b,
      )
    : null;

  const headerId = `research-card-header-${item.id}`;
  const bodyId = `research-card-body-${item.id}`;

  return (
    <Card
      className={`transition-all duration-150 hover:border-petrol-300 hover:shadow-md ${
        expanded ? "border-petrol-400 shadow-md" : ""
      }`}
    >
      <CardHeader
        id={headerId}
        role="button"
        tabIndex={0}
        aria-expanded={expanded}
        aria-controls={bodyId}
        onClick={toggleExpand}
        onKeyDown={handleHeaderKeyDown}
        className="cursor-pointer select-none focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-inset"
      >
        <div className="flex items-start gap-3">
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="text-base font-semibold text-petrol-800">
                {item.titel}
              </h3>
              <Badge tone={statusTone(item.status)} dot>
                {statusLabel(item.status)}
              </Badge>
              <Badge tone={prioTone(item.prioritaet)}>
                {prioLabel(item.prioritaet)}
              </Badge>
              <Badge tone="gray">{item.kategorie}</Badge>
            </div>
            <p className="mt-1 text-xs text-gray-500 font-mono">{item.id}</p>
            {!expanded && (
              <p className="mt-2 text-xs text-petrol-700">
                Klicken zum Aufklappen — Frage, Akzeptanzkriterien und Upload
                anzeigen.
              </p>
            )}
          </div>
          <div
            className="flex items-center gap-3 shrink-0"
            onClick={stopHeaderClickPropagation}
            onKeyDown={stopHeaderClickPropagation}
          >
            <label className="text-xs text-gray-600">
              Status:
              <select
                value={item.status}
                onChange={handleStatusChange}
                disabled={statusBusy}
                className="ml-2 rounded-md border border-gray-300 bg-white px-2 py-1 text-sm focus:outline-none focus:border-cta"
                aria-label={`Status fuer ${item.titel}`}
              >
                {STATUS_OPTIONS.map((s) => (
                  <option key={s} value={s}>
                    {statusLabel(s)}
                  </option>
                ))}
              </select>
            </label>
            <ChevronIcon expanded={expanded} />
          </div>
        </div>
      </CardHeader>

      {expanded && (
        <CardBody id={bodyId} className="space-y-5">
          {error && (
            <p className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700" role="alert">
              {error}
            </p>
          )}
          {loading && !detail && (
            <p className="text-sm text-gray-500">Wird geladen …</p>
          )}
          {detail && (
            <>
              <section>
                <h4 className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-1">
                  Frage
                </h4>
                <div className="rounded-md border border-gray-100 bg-gray-50 p-3">
                  <RichText text={detail.frage} />
                </div>
              </section>

              {detail.erwartete_quellen && (
                <section>
                  <h4 className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-1">
                    Erwartete Quellen
                  </h4>
                  <div className="rounded-md border-l-4 border-petrol-300 bg-petrol-50/60 p-3">
                    <RichText text={detail.erwartete_quellen} />
                  </div>
                </section>
              )}

              {detail.akzeptanzkriterien && (
                <section>
                  <h4 className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-1">
                    Akzeptanzkriterien
                  </h4>
                  <div className="rounded-md border-l-4 border-amber-300 bg-amber-50/60 p-3">
                    <RichText text={detail.akzeptanzkriterien} />
                  </div>
                </section>
              )}

              {detail.atlas_pflicht_ids.length > 0 && (
                <section>
                  <h4 className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-1">
                    Atlas-Pflicht-IDs
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {detail.atlas_pflicht_ids.map((pid) => (
                      <Badge key={pid} tone="petrol" className="font-mono">
                        {pid}
                      </Badge>
                    ))}
                  </div>
                </section>
              )}

              <section className="rounded-lg border-2 border-petrol-200 bg-petrol-50/40 p-4">
                <h4 className="text-sm font-semibold text-petrol-800 mb-3 flex items-center gap-2">
                  <svg
                    aria-hidden="true"
                    viewBox="0 0 24 24"
                    className="h-5 w-5"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  >
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                    <polyline points="17 8 12 3 7 8" />
                    <line x1="12" y1="3" x2="12" y2="15" />
                  </svg>
                  Quelle hochladen (PDF / DOCX)
                </h4>
                <ResearchUploadButton
                  questionId={item.id}
                  onUploaded={addUploadOptimistic}
                />
              </section>

              <section>
                <h4 className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-2">
                  Hochgeladene Quellen ({detail.uploads.length})
                </h4>
                <ResearchUploadList
                  questionId={item.id}
                  uploads={detail.uploads}
                  userLookup={userLookup}
                  onDeleted={removeUpload}
                />
              </section>
            </>
          )}
        </CardBody>
      )}

      <CardFooter>
        {uploadCount === 0 ? (
          <span className="text-xs text-gray-500">Noch keine Uploads.</span>
        ) : (
          <span className="text-xs text-gray-600">
            {uploadCount} {uploadCount === 1 ? "PDF/DOCX hochgeladen" : "PDFs/DOCX hochgeladen"}
            {latestUpload && (
              <>
                , letzter am {formatDate(latestUpload.uploaded_at)}
                {latestUpload.uploaded_by_user_id != null && userLookup?.[latestUpload.uploaded_by_user_id] && (
                  <> von {userLookup[latestUpload.uploaded_by_user_id]}</>
                )}
              </>
            )}
            .
          </span>
        )}
      </CardFooter>
    </Card>
  );
}

interface ListProps {
  items: ResearchQuestionListItem[];
  userLookup?: Record<number, string>;
  onStatusChange: (id: string, newStatus: string) => void;
}

export function ResearchQuestionList({ items, userLookup, onStatusChange }: ListProps) {
  if (items.length === 0) {
    return (
      <Card>
        <CardBody>
          <p className="text-sm text-gray-500">
            Keine Research-Fragen — moeglicherweise filtern Sie zu eng. Filter zuruecksetzen, um alle zu sehen.
          </p>
        </CardBody>
      </Card>
    );
  }
  return (
    <div className="space-y-3">
      {items.map((item) => (
        <QuestionCard
          key={item.id}
          item={item}
          userLookup={userLookup}
          onStatusChange={onStatusChange}
        />
      ))}
    </div>
  );
}
