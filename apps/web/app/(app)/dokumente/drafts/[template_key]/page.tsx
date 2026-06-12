"use client";

/**
 * /dokumente/drafts/[template_key] — Document-Editor (Issue #298 Phase B).
 *
 * Split-View:
 *   - links (60%): TiptapEditor mit Slash-Variablen-Selector + Slot-Sub-Editor-Modal
 *   - rechts (40%): LivePdfPreview (debounce 2 s)
 *
 * Top-Bar: Template-Titel + Save-Status + Version-Counter + Versionsverlauf-Button.
 *
 * Tenant-Isolation: org_id wird NIE im Pfad/Body mitgeschickt — Backend leitet
 * sie aus dem Auth-Cookie ab. ctx fuer den Resolver kommt aus /api/org.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";

import { apiFetch, ApiRequestError } from "@/lib/api";
import { friendlyError } from "@/lib/errors";
import { useAuth } from "@/lib/auth-context";
import type { Org } from "@/lib/types";

import { TiptapEditor } from "@/components/document-editor/TiptapEditor";
import { VersionHistoryDrawer } from "@/components/document-editor/VersionHistoryDrawer";
import { SlotSubEditor } from "@/components/document-editor/SlotSubEditor";
import { LivePdfPreview } from "@/components/documents/LivePdfPreview";
import { Alert, Button, Spinner } from "@/components/ui";
import type { ResolveContext } from "@/lib/document-variables";

interface DraftRead {
  // Backend liefert i.d.R. id mit (defensiv: optional) — wird fuer den
  // Versions-Drawer benoetigt.
  id?: number;
  template_key: string;
  content_html: string;
  updated_at: string;
  updated_by: number | null;
}

type SaveStatus = "idle" | "dirty" | "saving" | "saved" | "error";

const DEBOUNCE_MS = 1500;

function buildResolveContext(org: Org | null, userEmail?: string | null): ResolveContext {
  const adresseParts = [
    org?.street ?? "",
    [org?.postal_code ?? "", org?.city ?? ""].filter(Boolean).join(" "),
  ]
    .map((p) => p.trim())
    .filter(Boolean);
  return {
    org_id: org ? String(org.id) : "",
    org: {
      name: org?.name ?? "",
      adresse: adresseParts.join(", "),
      ik_nummer: org?.ik_number ?? "",
    },
    qmb: {
      name: org?.qmb_name ?? "",
      email: userEmail ?? "",
    },
  };
}

export default function DocumentDraftEditorPage() {
  const params = useParams<{ template_key: string }>();
  const templateKey = decodeURIComponent(params.template_key ?? "");
  const { user } = useAuth();

  const [draft, setDraft] = useState<DraftRead | null>(null);
  const [html, setHtml] = useState<string>("");
  const [org, setOrg] = useState<Org | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [initialLoaded, setInitialLoaded] = useState(false);

  const [saveStatus, setSaveStatus] = useState<SaveStatus>("idle");
  const [saveError, setSaveError] = useState<string | null>(null);
  const [versionCount, setVersionCount] = useState<number | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);

  // Sub-Editor-Modal fuer Slot-Marker (vom Tiptap-Node geoeffnet).
  const [openSlotKey, setOpenSlotKey] = useState<string | null>(null);

  // ── Initial-Load: Draft + Org parallel ──────────────────────────────────
  useEffect(() => {
    if (!templateKey) return;
    let cancelled = false;
    setLoadError(null);
    setInitialLoaded(false);

    void (async () => {
      try {
        const [d, o] = await Promise.all([
          apiFetch<DraftRead>(
            `/api/cockpit/document-drafts/${encodeURIComponent(templateKey)}`,
          ),
          apiFetch<Org>("/api/org").catch(() => null),
        ]);
        if (cancelled) return;

        // Neuer Draft (leer) → mit der befüllten Vorlage starten statt mit
        // einem leeren Editor (R17). Erst eine echte Nutzeränderung legt den
        // Draft per Auto-Save an.
        let effective = d;
        if (!d.content_html || d.content_html.trim() === "") {
          try {
            const start = await apiFetch<{ content_html: string }>(
              `/api/cockpit/document-drafts/${encodeURIComponent(templateKey)}/start-html`,
            );
            if (start.content_html) {
              effective = { ...d, content_html: start.content_html };
            }
          } catch {
            // Start-Inhalt ist Komfort — leerer Editor bleibt der Fallback.
          }
        }
        if (cancelled) return;
        setDraft(effective);
        setHtml(effective.content_html ?? "");
        setOrg(o);
        setInitialLoaded(true);
      } catch (err) {
        if (cancelled) return;
        setLoadError(friendlyError(err));
        setInitialLoaded(true);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [templateKey]);

  // ── Versions-Counter (best effort, nicht blockierend) ────────────────────
  const loadVersionCount = useCallback(async () => {
    if (!draft?.id) return;
    try {
      const list = await apiFetch<unknown[]>(
        `/api/cockpit/document-drafts/${draft.id}/versions`,
      );
      setVersionCount(Array.isArray(list) ? list.length : null);
    } catch {
      setVersionCount(null);
    }
  }, [draft?.id]);

  useEffect(() => {
    void loadVersionCount();
  }, [loadVersionCount]);

  // ── Auto-Save: 1500 ms Debounce, dedupliziert via lastSent ──────────────
  useEffect(() => {
    if (!initialLoaded) return;
    if (!draft) return;
    if (html === draft.content_html) {
      // Nichts zu speichern — vermeidet PUT direkt nach Mount.
      return;
    }
    setSaveStatus("dirty");
    setSaveError(null);
    const id = setTimeout(async () => {
      setSaveStatus("saving");
      try {
        const next = await apiFetch<DraftRead>(
          `/api/cockpit/document-drafts/${encodeURIComponent(templateKey)}`,
          {
            method: "PUT",
            body: JSON.stringify({ content_html: html }),
          },
        );
        setDraft(next);
        setSaveStatus("saved");
        // Versions-Counter aktualisieren — jede PUT-Operation legt eine
        // neue Version an.
        void loadVersionCount();
      } catch (err) {
        setSaveStatus("error");
        setSaveError(friendlyError(err));
      }
    }, DEBOUNCE_MS);
    return () => clearTimeout(id);
  }, [html, draft, initialLoaded, templateKey, loadVersionCount]);

  // ── Resolver-Context fuer Variablen-Chips ────────────────────────────────
  const ctx = useMemo(
    () => buildResolveContext(org, user?.email ?? null),
    [org, user?.email],
  );

  const statusLabel = useMemo(() => {
    switch (saveStatus) {
      case "saving":
        return "speichert …";
      case "saved":
        return "gespeichert";
      case "dirty":
        return "ungespeicherte Änderungen";
      case "error":
        return `fehler${saveError ? `: ${saveError}` : ""}`;
      default:
        return "bereit";
    }
  }, [saveStatus, saveError]);

  const statusColor =
    saveStatus === "error"
      ? "text-red-600"
      : saveStatus === "saved"
        ? "text-green-700"
        : saveStatus === "saving" || saveStatus === "dirty"
          ? "text-amber-700"
          : "text-slate-500";

  // ── Render ───────────────────────────────────────────────────────────────
  if (loadError) {
    return (
      <div className="max-w-3xl mx-auto p-6">
        <Alert tone="error" title="Draft konnte nicht geladen werden">
          <div className="flex flex-wrap items-center gap-3">
            <span className="flex-1">{loadError}</span>
            <Link
              href="/dokumente"
              className="inline-flex items-center justify-center rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              Zurück zu Dokumente
            </Link>
          </div>
        </Alert>
      </div>
    );
  }

  if (!initialLoaded || !draft) {
    return (
      <div className="flex items-center justify-center h-[60vh] text-cta">
        <Spinner size={32} />
      </div>
    );
  }

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)]">
      {/* ── Top-Bar ─────────────────────────────────────────────────────── */}
      <header className="flex flex-wrap items-center gap-3 border-b border-slate-200 bg-white px-4 py-3">
        <Link
          href="/dokumente"
          className="text-sm text-slate-500 hover:text-slate-900"
        >
          ← Dokumente
        </Link>
        <div className="min-w-0 flex-1">
          <h1 className="truncate text-base font-semibold text-petrol-800">
            {templateKey}
          </h1>
          <p className="text-xs text-gray-500">
            Document-Editor · Auto-Save aktiv
          </p>
        </div>
        <div
          className={`text-xs ${statusColor}`}
          role="status"
          aria-live="polite"
          data-testid="draft-save-status"
        >
          {statusLabel}
        </div>
        <div className="text-xs text-slate-500" data-testid="version-counter">
          {versionCount !== null
            ? `v${versionCount}`
            : draft.id
              ? "v…"
              : "v–"}
        </div>
        <Button
          size="sm"
          variant="secondary"
          onClick={() => setDrawerOpen(true)}
          disabled={!draft.id}
          title={
            draft.id
              ? "Versionsverlauf öffnen"
              : "Versionsverlauf erst nach erstem Speichern verfügbar"
          }
        >
          Versionsverlauf
        </Button>
      </header>

      {/* ── Split-View ──────────────────────────────────────────────────── */}
      <div className="flex flex-1 min-h-0">
        {/* Editor (60%) */}
        <section
          className="basis-[60%] min-w-0 overflow-y-auto border-r border-slate-200 bg-white p-4"
          aria-label="Editor"
        >
          <TiptapEditor
            value={html}
            onChange={setHtml}
            ctx={ctx}
            placeholder="Text eingeben — '/' für Variablen, [[slot:key]] für eigene Absätze"
          />
          <p className="mt-3 text-xs text-slate-500">
            Der Inhalt liegt hier als Quelltext vor — wie das fertige Dokument
            aussieht, zeigt die PDF-Vorschau rechts. Tipp: <code>/</code>{" "}
            öffnet den Variablen-Selector,{" "}
            <code>[[slot:KEY]]</code> markiert einen bearbeitbaren Slot
            (Schaltflächen unten öffnen den Slot-Editor).
          </p>
          {/* Quick-Open fuer Slot-Sub-Editor (Demo-UX bis Tiptap-Custom-Node
              live ist — der Tiptap-Editor-Wrapper verwaltet die Eintrittspunkte
              noch nicht selbst). */}
          <SlotSlashHelper html={html} onOpen={(k) => setOpenSlotKey(k)} />
        </section>

        {/* Preview (40%) */}
        <section
          className="basis-[40%] min-w-0 bg-slate-50 p-4"
          aria-label="Live-PDF-Vorschau"
        >
          <LivePdfPreview
            templateKey={templateKey}
            contentHtml={html}
            className="flex h-full w-full flex-col rounded border border-slate-200 bg-white"
          />
        </section>
      </div>

      {/* ── Versions-Drawer (rechts) ───────────────────────────────────── */}
      {drawerOpen && draft.id !== undefined && (
        <VersionHistoryDrawer
          draftId={draft.id}
          currentContentHtml={html}
          onClose={() => setDrawerOpen(false)}
          onRestored={(newHtml) => {
            setHtml(newHtml);
            void loadVersionCount();
          }}
        />
      )}

      {/* ── Slot-Sub-Editor-Modal ───────────────────────────────────────── */}
      {openSlotKey && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Slot bearbeiten"
          className="fixed inset-0 z-[60] flex items-center justify-center bg-black/40"
        >
          <div className="w-full max-w-xl rounded-lg bg-white p-5 shadow-xl">
            <SlotSubEditor
              templateKey={templateKey}
              slotKey={openSlotKey}
              onSaved={() => setOpenSlotKey(null)}
              onClose={() => setOpenSlotKey(null)}
            />
          </div>
        </div>
      )}
    </div>
  );
}

// ── Helper: Slot-Marker im HTML detektieren + Quick-Open-Buttons rendern ──
//
// Bis der TiptapEditor den SlotMarkerNode echt rendert, bieten wir eine
// Liste unter dem Editor: jeder erkannte ``{{slot:KEY}}``- oder
// ``[[slot:KEY]]``-Marker wird klickbar.
function SlotSlashHelper({
  html,
  onOpen,
}: {
  html: string;
  onOpen: (slotKey: string) => void;
}) {
  const slots = useMemo(() => {
    const found = new Set<string>();
    const re = /(?:\[\[|\{\{)\s*slot:([a-z0-9-]{1,40})\s*(?:\]\]|\}\})/gi;
    let m: RegExpExecArray | null;
    while ((m = re.exec(html)) !== null) {
      found.add(m[1].toLowerCase());
    }
    return Array.from(found);
  }, [html]);

  if (slots.length === 0) return null;
  return (
    <div className="mt-4 rounded-md border border-slate-200 bg-slate-50 p-3">
      <p className="mb-2 text-xs font-medium text-slate-600">
        Eigene Absätze im Text:
      </p>
      <div className="flex flex-wrap gap-2">
        {slots.map((k) => (
          <button
            key={k}
            type="button"
            onClick={() => onOpen(k)}
            className="rounded border border-slate-300 bg-white px-2 py-1 text-xs text-slate-700 hover:bg-slate-100"
          >
            slot:{k} bearbeiten
          </button>
        ))}
      </div>
    </div>
  );
}
