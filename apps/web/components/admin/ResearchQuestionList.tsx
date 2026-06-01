"use client";

/**
 * ResearchQuestionList — Karten-Liste aller Research-Fragen.
 *
 * - Pro Frage: Header (Titel + Status- & Prio-Badge + Status-Toggle).
 * - Expandable Body: ausfuehrliche Frage, erwartete Quellen, Akzeptanz-
 *   kriterien, Atlas-Pflicht-IDs, Upload-Komponenten.
 * - Footer: Upload-Counter („3 PDFs hochgeladen, letzter am 28.5.2026 von
 *   Daniel R.“) — wird aus den Detail-Daten gespeist, sobald die Karte einmal
 *   expandiert wurde; vorher zeigen wir den count aus dem List-View.
 *
 * Detail-Daten werden lazy geladen (erst bei Expand), damit die Liste mit
 * vielen Fragen schnell bleibt.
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

  // Upload-Counter aus den frischesten verfuegbaren Daten ableiten.
  const uploads = detail?.uploads ?? [];
  const uploadCount = detail ? uploads.length : item.upload_count;
  const latestUpload = uploads.length > 0
    ? uploads.reduce((a, b) =>
        new Date(a.uploaded_at).getTime() > new Date(b.uploaded_at).getTime() ? a : b,
      )
    : null;

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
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
          </div>
          <div className="flex items-center gap-2 shrink-0">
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
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              className="text-xs font-medium text-petrol-700 underline-offset-2 hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-cta rounded px-1"
              aria-expanded={expanded}
            >
              {expanded ? "Einklappen" : "Details"}
            </button>
          </div>
        </div>
      </CardHeader>

      {expanded && (
        <CardBody className="space-y-4">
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
                <h4 className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                  Frage
                </h4>
                <div className="mt-1 text-sm text-gray-800 whitespace-pre-wrap leading-relaxed">
                  {detail.frage}
                </div>
              </section>

              {detail.erwartete_quellen && (
                <section>
                  <h4 className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                    Erwartete Quellen
                  </h4>
                  <div className="mt-1 text-sm text-gray-800 whitespace-pre-wrap leading-relaxed">
                    {detail.erwartete_quellen}
                  </div>
                </section>
              )}

              {detail.akzeptanzkriterien && (
                <section>
                  <h4 className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                    Akzeptanzkriterien
                  </h4>
                  <div className="mt-1 text-sm text-gray-800 whitespace-pre-wrap leading-relaxed">
                    {detail.akzeptanzkriterien}
                  </div>
                </section>
              )}

              {detail.atlas_pflicht_ids.length > 0 && (
                <section>
                  <h4 className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                    Atlas-Pflicht-IDs
                  </h4>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    {detail.atlas_pflicht_ids.map((pid) => (
                      <Badge key={pid} tone="petrol" className="font-mono">
                        {pid}
                      </Badge>
                    ))}
                  </div>
                </section>
              )}

              <section className="border-t border-gray-100 pt-4">
                <h4 className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-2">
                  Quelle hochladen
                </h4>
                <ResearchUploadButton
                  questionId={item.id}
                  onUploaded={addUploadOptimistic}
                />
              </section>

              <section className="border-t border-gray-100 pt-4">
                <h4 className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-2">
                  Hochgeladene Quellen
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
