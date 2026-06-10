"use client";

/**
 * ChatWindow — Hauptbereich des QM-Chats (Issue #255 + UI-Refresh Phase B+).
 *
 * Layout (Mockup-Vorlage: apps/marketing/.../cockpit-chat.astro):
 *   [Sidebar 240px] [Chat-Stream flex-1]
 *      - History     - Disclaimer-Banner (optional)
 *      - + Neu       - Messages (User + Assistant + ToolCallPill + InlineCard)
 *                    - SuggestedPrompts (kontextuell)
 *                    - ChatInput (sticky bottom)
 *
 * SSE-Streaming (Phase C)
 * -----------------------
 * Statt eines einzelnen blockierenden POSTs auf `/api/chat/message` rufen wir
 * jetzt den Streaming-Endpoint `/api/chat/message/stream` via dem SSE-Helper
 * `lib/chat-stream.ts`. Events:
 *
 *   - conversation_started → setConversationId
 *   - tool_call_started    → streamingTools.set(call_id, loading=true)
 *   - tool_call_finished   → streamingTools.set(call_id, loading=false, summary)
 *   - text_delta           → streamingText += delta (Live-Token-Effekt)
 *   - done                 → Assistant-Message in messages[] mergen,
 *                            streamingText="", streamingTools.clear()
 *   - error                → sendError + Cleanup
 *
 * Stop-Button: AbortController.abort() bricht den Stream sauber ab. Der
 * bereits angekommene Text wird **nicht** verworfen — er wird in eine
 * (partial) Assistant-Message uebernommen, damit der User sieht, was schon
 * da war (Backend persistiert ebenfalls best-effort).
 *
 * Markdown
 * --------
 * Sowohl der Live-Stream-Text als auch finalisierte Assistant-Messages werden
 * durch `AssistantMarkdown` gerendert — Listen, Tabellen, fett, kursiv, Code.
 *
 * Pflicht-Card-Detection
 * ----------------------
 * Atlas-Pflicht-IDs im Assistant-Text werden weiterhin via Regex extrahiert
 * und unter der Bubble als `InlinePflichtCard` gerendert (Phase A).
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Alert, EmptyState } from "@/components/ui";
import type {
  PflichtDetail as PflichtDetailType,
  PflichtMitStatus,
  PflichtStatus,
  StatusHistoryEntry,
} from "@/hooks/useAtlasPflichten";
import { ApiRequestError, apiFetch } from "@/lib/api";
import {
  StreamHttpError,
  streamChatMessage,
  type ToolCallRecord,
} from "@/lib/chat-stream";
import { cn } from "@/lib/cn";
import { AssistantMarkdown } from "./AssistantMarkdown";
import { ChatInput } from "./ChatInput";
import { ChatHistorySidebar, type HistoryItem } from "./ChatHistorySidebar";
import { DisclaimerBanner } from "./DisclaimerBanner";
import { InlinePflichtCard, isReviewOrEntwurf } from "./InlinePflichtCard";
import { PflichtDetail } from "./PflichtDetail";
import { DEFAULT_PROMPTS, SuggestedPrompts } from "./SuggestedPrompts";
import { ToolCallPill } from "./ToolCallPill";

// ─── Typen (spiegeln das Backend-Schema) ──────────────────────────────────

interface ToolCall {
  tool: string;
  input: Record<string, unknown>;
  summary: string;
}

interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  tool_calls: ToolCall[];
  created_at: string;
}

interface ConversationListItem {
  id: number;
  titel: string;
  created_at: string;
  updated_at: string;
}

interface ConversationDetail extends ConversationListItem {
  messages: ChatMessage[];
}

/**
 * Stream-State: live-aktualisierte Tool-Calls (key = call_id) und
 * Token-buffer fuer den Live-Markdown-Render.
 */
interface StreamingTool {
  tool_name: string;
  input: Record<string, unknown>;
  status: "loading" | "done";
  summary: string;
}

// ─── Pflicht-ID-Erkennung im Assistant-Text ────────────────────────────────
const SHORT_ID_RE = /\b[A-Z]{1,5}-\d{1,6}\b/g;
const SLUG_ID_RE = /\b[a-z]{2,}(?:-[a-z0-9]+){2,}\b/g;

function extractPflichtIds(text: string): string[] {
  const found = new Set<string>();
  for (const m of text.matchAll(SHORT_ID_RE)) found.add(m[0]);
  for (const m of text.matchAll(SLUG_ID_RE)) found.add(m[0]);
  return Array.from(found);
}

// ─── Status-Hints fuer den Thinking-Loader ────────────────────────────────
const THINKING_HINTS = [
  "Atlas wird durchsucht…",
  "Pruefe relevante Pflichten…",
  "Formuliere Antwort…",
];

// ─── Helpers ──────────────────────────────────────────────────────────────

function detailToPflicht(detail: PflichtDetailType): PflichtMitStatus {
  return {
    id: detail.id,
    titel: detail.titel,
    kategorie: detail.kategorie,
    status: detail.status,
    status_quelle: (detail.status_quelle as PflichtMitStatus["status_quelle"]) ?? null,
    naechste_pruefung: detail.naechste_pruefung,
    profil_unvollstaendig: false,
    tier: detail.tier,
    inferenz_begruendung: detail.inferenz_begruendung,
    verantwortlich: detail.pflicht?.verantwortlich ?? [],
  };
}

// ─── Thinking-Card ────────────────────────────────────────────────────────

/**
 * "KI denkt nach…"-Card mit 3 pulsierenden Petrol-Dots + rotierendem Hint.
 * Wird im Streaming-Modus nur angezeigt, **solange noch nichts angekommen
 * ist** (kein Text, keine Tool-Calls).
 */
function ThinkingCard({ onStop }: { onStop?: () => void }) {
  const [hintIdx, setHintIdx] = useState(0);
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    const t = setInterval(() => {
      setHintIdx((i) => (i + 1) % THINKING_HINTS.length);
    }, 8000);
    return () => clearInterval(t);
  }, []);
  useEffect(() => {
    const t = setInterval(() => setElapsed((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="flex items-start gap-2">
      <div
        role="status"
        aria-live="polite"
        title="Tool-Use kann 30–60 Sek dauern bei komplexen Fragen"
        className={cn(
          "flex w-fit max-w-md items-center gap-3 rounded-xl",
          "border border-petrol-200 border-l-4 border-l-petrol-600",
          "bg-petrol-50/80 px-4 py-3 shadow-sm",
        )}
      >
        <div className="flex items-end gap-1" aria-hidden>
          <span
            className="inline-block h-2 w-2 animate-bounce rounded-full bg-petrol-600"
            style={{ animationDelay: "0ms", animationDuration: "1.2s" }}
          />
          <span
            className="inline-block h-2 w-2 animate-bounce rounded-full bg-petrol-500"
            style={{ animationDelay: "180ms", animationDuration: "1.2s" }}
          />
          <span
            className="inline-block h-2 w-2 animate-bounce rounded-full bg-petrol-400"
            style={{ animationDelay: "360ms", animationDuration: "1.2s" }}
          />
        </div>
        <div className="flex-1">
          <div className="text-sm font-semibold text-petrol-900">
            {THINKING_HINTS[hintIdx]}
          </div>
          <div className="text-[11px] text-gray-500">
            KI greift auf den Atlas zu — kann 30–60 Sek dauern.
          </div>
        </div>
        {elapsed > 5 && (
          <div
            className="shrink-0 rounded-full bg-white px-2 py-0.5 font-mono text-[10px] text-gray-500 border border-petrol-100"
            aria-label={`${elapsed} Sekunden vergangen`}
          >
            {elapsed}s
          </div>
        )}
      </div>
      {onStop && <StopButton onStop={onStop} />}
    </div>
  );
}

// ─── Stop-Button ──────────────────────────────────────────────────────────

function StopButton({ onStop }: { onStop: () => void }) {
  return (
    <button
      type="button"
      onClick={onStop}
      title="Antwort abbrechen"
      aria-label="Antwort abbrechen"
      className={cn(
        "inline-flex shrink-0 items-center gap-1.5 self-start rounded-full",
        "border border-petrol-300 bg-white px-3 py-1.5 text-xs font-semibold text-petrol-700",
        "transition-colors hover:border-petrol-500 hover:bg-petrol-50 hover:text-petrol-900",
      )}
    >
      <svg
        width="10"
        height="10"
        viewBox="0 0 10 10"
        fill="currentColor"
        aria-hidden
      >
        <rect width="10" height="10" rx="1.5" />
      </svg>
      Stop
    </button>
  );
}

// ─── Komponente ───────────────────────────────────────────────────────────

export function ChatWindow() {
  const [conversations, setConversations] = useState<ConversationListItem[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [sendError, setSendError] = useState<string | null>(null);

  // ─── Streaming-State (SSE) ──────────────────────────────────────────
  const [streamingText, setStreamingText] = useState("");
  // Reihenfolge-Erhalt: Map (call_id → StreamingTool). React rendert
  // Map in Insertion-Order, was unserer Anzeige-Order entspricht.
  const [streamingTools, setStreamingTools] = useState<
    Map<string, StreamingTool>
  >(new Map());
  const streamControllerRef = useRef<AbortController | null>(null);

  // Detail-Cache: pflicht_id → state.
  type DetailState = {
    detail: PflichtDetailType | null;
    loading: boolean;
    error: string | null;
  };
  const [detailCache, setDetailCache] = useState<Record<string, DetailState>>({});

  // Drawer-State
  const [drawerId, setDrawerId] = useState<string | null>(null);

  // Scroll-to-bottom-Steuerung
  const streamRef = useRef<HTMLDivElement | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const [showScrollDown, setShowScrollDown] = useState(false);

  // ─── Pre-Fill aus URL ───────────────────────────────────────────────
  const searchParams = useSearchParams();
  const prefillApplied = useRef(false);
  useEffect(() => {
    if (prefillApplied.current) return;
    const p = searchParams?.get("prompt");
    if (p && p.trim()) {
      setInput(p);
      prefillApplied.current = true;
    }
  }, [searchParams]);

  // ─── Cleanup: laufenden Stream beim Unmount abbrechen ───────────────
  useEffect(() => {
    return () => {
      streamControllerRef.current?.abort();
    };
  }, []);

  // ─── API-Calls ───────────────────────────────────────────────────────

  const loadConversations = useCallback(async () => {
    try {
      const data = await apiFetch<ConversationListItem[]>(
        "/api/chat/conversations",
      );
      setConversations(data);
    } catch (err) {
      if (err instanceof ApiRequestError) setLoadError(err.detail);
    }
  }, []);

  useEffect(() => {
    void loadConversations();
  }, [loadConversations]);

  const loadConversation = useCallback(async (id: number) => {
    setLoadError(null);
    try {
      const data = await apiFetch<ConversationDetail>(
        `/api/chat/conversations/${id}`,
      );
      setActiveId(data.id);
      setMessages(data.messages);
    } catch (err) {
      if (err instanceof ApiRequestError) setLoadError(err.detail);
    }
  }, []);

  const startNewChat = useCallback(() => {
    streamControllerRef.current?.abort();
    setActiveId(null);
    setMessages([]);
    setSendError(null);
    setStreamingText("");
    setStreamingTools(new Map());
  }, []);

  const loadDetail = useCallback(
    async (pflichtId: string): Promise<PflichtDetailType> => {
      const cached = detailCache[pflichtId]?.detail;
      if (cached) return cached;
      const path = `/api/cockpit/atlas/pflicht/${encodeURIComponent(pflichtId)}`;
      const data = await apiFetch<PflichtDetailType>(path);
      setDetailCache((prev) => ({
        ...prev,
        [pflichtId]: { detail: data, loading: false, error: null },
      }));
      return data;
    },
    [detailCache],
  );

  // Trigger: ergaenze fuer alle IDs in neuen Assistant-Messages den Cache.
  useEffect(() => {
    const allIds = new Set<string>();
    for (const m of messages) {
      if (m.role !== "assistant") continue;
      for (const id of extractPflichtIds(m.content)) allIds.add(id);
    }
    if (allIds.size === 0) return;

    const toLoad: string[] = [];
    setDetailCache((prev) => {
      const next = { ...prev };
      for (const id of allIds) {
        if (!next[id]) {
          next[id] = { detail: null, loading: true, error: null };
          toLoad.push(id);
        }
      }
      return next;
    });

    for (const id of toLoad) {
      const path = `/api/cockpit/atlas/pflicht/${encodeURIComponent(id)}`;
      apiFetch<PflichtDetailType>(path)
        .then((d) => {
          setDetailCache((prev) => ({
            ...prev,
            [id]: { detail: d, loading: false, error: null },
          }));
        })
        .catch((e: unknown) => {
          const msg =
            e instanceof ApiRequestError
              ? e.detail
              : e instanceof Error
                ? e.message
                : "Pflicht-Detail konnte nicht geladen werden.";
          setDetailCache((prev) => ({
            ...prev,
            [id]: { detail: null, loading: false, error: msg },
          }));
        });
    }
  }, [messages]);

  const loadHistory = useCallback(
    async (pflichtId: string): Promise<StatusHistoryEntry[]> => {
      const path = `/api/cockpit/atlas/status/${encodeURIComponent(pflichtId)}/history`;
      return apiFetch<StatusHistoryEntry[]>(path);
    },
    [],
  );

  const handleOverride = useCallback(
    async (
      pflichtId: string,
      status: PflichtStatus,
      grund: string,
    ): Promise<void> => {
      await apiFetch<PflichtMitStatus>("/api/cockpit/atlas/status", {
        method: "POST",
        body: JSON.stringify({
          pflicht_id: pflichtId,
          status,
          grund: grund || null,
        }),
      });
      setDetailCache((prev) => {
        const next = { ...prev };
        delete next[pflichtId];
        return next;
      });
    },
    [],
  );

  // ─── Senden (SSE-Stream) ─────────────────────────────────────────────

  /**
   * Setzt die Streaming-Buffers zurueck und entfernt den AbortController.
   * Wird gerufen in `done`, `error`, finally und beim manuellen Stop.
   */
  const cleanupStream = useCallback(() => {
    streamControllerRef.current = null;
    setSending(false);
    setStreamingText("");
    setStreamingTools(new Map());
  }, []);

  const stopStream = useCallback(() => {
    streamControllerRef.current?.abort();
  }, []);

  const sendMessage = useCallback(
    async (text: string) => {
      if (!text.trim() || sending) return;
      setSending(true);
      setSendError(null);
      setStreamingText("");
      setStreamingTools(new Map());

      const tempId = -Date.now();
      const optimistic: ChatMessage = {
        id: tempId,
        role: "user",
        content: text,
        tool_calls: [],
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, optimistic]);
      setInput("");

      const ctrl = new AbortController();
      streamControllerRef.current = ctrl;

      // Lokaler Buffer fuer total_text → wir koennen darauf zurueckfallen,
      // wenn `done` keinen `total_text` liefert (defensive).
      let localText = "";

      try {
        for await (const ev of streamChatMessage({
          message: text,
          conversation_id: activeId ?? undefined,
          signal: ctrl.signal,
        })) {
          if (ev.type === "conversation_started") {
            if (ev.conversation_id !== activeId) {
              setActiveId(ev.conversation_id);
            }
            continue;
          }

          if (ev.type === "tool_call_started") {
            setStreamingTools((prev) => {
              const next = new Map(prev);
              const existing = next.get(ev.call_id);
              next.set(ev.call_id, {
                tool_name: ev.tool_name,
                input:
                  ev.tool_input && Object.keys(ev.tool_input).length
                    ? ev.tool_input
                    : (existing?.input ?? {}),
                status: "loading",
                summary: existing?.summary ?? "",
              });
              return next;
            });
            continue;
          }

          if (ev.type === "tool_call_finished") {
            setStreamingTools((prev) => {
              const next = new Map(prev);
              const existing = next.get(ev.call_id);
              if (existing) {
                next.set(ev.call_id, {
                  ...existing,
                  status: "done",
                  summary: ev.result_summary,
                });
              }
              return next;
            });
            continue;
          }

          if (ev.type === "text_delta") {
            localText += ev.delta;
            setStreamingText(localText);
            continue;
          }

          if (ev.type === "done") {
            const finalText = (ev.total_text ?? localText).trim();
            const finalToolCalls: ToolCall[] = (ev.tool_calls ?? []).map(
              (tc: ToolCallRecord) => ({
                tool: tc.tool,
                input: tc.input,
                summary: tc.summary,
              }),
            );
            setMessages((prev) => [
              ...prev,
              {
                id: ev.assistant_message_id ?? Date.now(),
                role: "assistant",
                content: finalText,
                tool_calls: finalToolCalls,
                created_at: new Date().toISOString(),
              },
            ]);
            // Conversation-Liste evtl. um neuen Titel-Eintrag aktualisieren
            void loadConversations();
            cleanupStream();
            return;
          }

          if (ev.type === "error") {
            // Optimistic User-Message bleibt stehen, der Fehler-Banner
            // erklaert dem User, was schiefging.
            setSendError(ev.detail || "Stream-Fehler.");
            cleanupStream();
            return;
          }
        }

        // Stream lief regulaer aus, ohne `done` zu schicken (z.B. weil der
        // User abgebrochen hat ueber AbortController). Den bisher
        // angekommenen Text als (partiellen) Assistant-Eintrag persistieren,
        // damit nichts verschwindet.
        if (localText.trim()) {
          setMessages((prev) => [
            ...prev,
            {
              id: Date.now(),
              role: "assistant",
              content: localText.trim(),
              tool_calls: [],
              created_at: new Date().toISOString(),
            },
          ]);
        }
        cleanupStream();
      } catch (err) {
        // AbortError → Stop-Button: still abbrechen, partiellen Text
        // ggf. bewahren.
        if ((err as { name?: string } | null)?.name === "AbortError") {
          if (localText.trim()) {
            setMessages((prev) => [
              ...prev,
              {
                id: Date.now(),
                role: "assistant",
                content: localText.trim(),
                tool_calls: [],
                created_at: new Date().toISOString(),
              },
            ]);
          }
          cleanupStream();
          return;
        }

        // Optimistic User-Message bei harten Errors zurueckrollen
        setMessages((prev) => prev.filter((m) => m.id !== tempId));

        if (err instanceof StreamHttpError) {
          if (err.status === 503) {
            setSendError(
              "Der QM-Chat ist gerade nicht verfügbar (KI-Service nicht konfiguriert). "
              + "Bitte spaeter erneut versuchen.",
            );
          } else if (err.status === 429) {
            setSendError(
              "Du hast das Stunden-Limit erreicht. "
              + "Bitte versuche es in einer Stunde erneut.",
            );
          } else if (err.status === 403) {
            setSendError("Diese Funktion ist nur für Inhaber:innen und QMB verfügbar.");
          } else {
            setSendError(err.detail);
          }
        } else if (err instanceof Error) {
          setSendError(err.message);
        } else {
          setSendError("Unerwarteter Fehler beim Senden.");
        }
        cleanupStream();
      }
    },
    [activeId, cleanupStream, loadConversations, sending],
  );

  const handleSend = useCallback(() => {
    void sendMessage(input);
  }, [input, sendMessage]);

  const pickSuggestion = useCallback(
    (p: string) => {
      setInput(p);
      void sendMessage(p);
    },
    [sendMessage],
  );

  // ─── Auto-Scroll: bei neuen Messages oder sending → bottom, ausser User
  //     ist absichtlich hochgescrolled (showScrollDown=true). ────────────
  useEffect(() => {
    if (showScrollDown) return; // User hat selbst hochgescrolled, nicht stoeren
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, sending, streamingText, streamingTools, showScrollDown]);

  function handleScroll() {
    const el = streamRef.current;
    if (!el) return;
    const distance = el.scrollHeight - el.scrollTop - el.clientHeight;
    setShowScrollDown(distance > 120);
  }

  function scrollToBottom() {
    setShowScrollDown(false);
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }

  // ─── Disclaimer-Trigger ─────────────────────────────────────────────
  const disclaimer = useMemo(() => {
    const lastAssistant = [...messages].reverse().find((m) => m.role === "assistant");
    if (!lastAssistant) return { visible: false, count: 0 };
    const ids = extractPflichtIds(lastAssistant.content);
    let count = 0;
    for (const id of ids) {
      const d = detailCache[id]?.detail;
      if (d && isReviewOrEntwurf(d)) count += 1;
    }
    return { visible: count > 0, count };
  }, [messages, detailCache]);

  // ─── History-Items fuer Sidebar ─────────────────────────────────────
  const historyItems: HistoryItem[] = useMemo(
    () =>
      conversations.map((c) => ({
        id: c.id,
        titel: c.titel,
        updated_at: c.updated_at,
      })),
    [conversations],
  );

  // ─── Drawer-Detail ──────────────────────────────────────────────────
  const drawerDetail = drawerId ? detailCache[drawerId]?.detail ?? null : null;
  const drawerPflicht = drawerDetail ? detailToPflicht(drawerDetail) : null;

  // Letzte Assistant-Message → Trigger fuer kompakte Folgefrage-Chips
  const lastIsAssistant =
    messages.length > 0 && messages[messages.length - 1].role === "assistant";

  // Live-Bubble sichtbar wenn schon Text oder Tool-Calls eintrudeln
  const hasLiveContent = streamingText.length > 0 || streamingTools.size > 0;

  // ─── Render ──────────────────────────────────────────────────────────
  return (
    <div className="flex flex-col gap-4">
      {loadError && (
        <Alert tone="warning" title="Verlauf konnte nicht geladen werden">
          {loadError}
        </Alert>
      )}

      <DisclaimerBanner
        visible={disclaimer.visible}
        count={disclaimer.count}
      />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-[240px_1fr]">
        {/* ── Sidebar ─────────────────────────────────────────── */}
        <ChatHistorySidebar
          items={historyItems}
          activeId={activeId}
          onSelect={loadConversation}
          onNew={startNewChat}
        />

        {/* ── Chat-Pane ──────────────────────────────────────── */}
        <section
          className="relative flex flex-col rounded-xl border border-gray-200 bg-gradient-to-b from-white to-petrol-50/40 shadow-sm"
          role="log"
          aria-live="polite"
          aria-label="Chat-Verlauf"
        >
          <div
            ref={streamRef}
            onScroll={handleScroll}
            className="flex-1 space-y-4 overflow-y-auto px-4 pt-4 pb-2"
            style={{ minHeight: "55vh", maxHeight: "70vh" }}
          >
            {messages.length === 0 && !sending ? (
              <div className="flex h-full flex-col items-center justify-center gap-6 py-8">
                <EmptyState
                  title="Stell deine Frage"
                  description='Frag was zu deinen Pflichten. Beispiele unten — oder schreib selbst.'
                />
                <div className="w-full max-w-2xl">
                  <SuggestedPrompts
                    prompts={DEFAULT_PROMPTS}
                    onPick={pickSuggestion}
                    disabled={sending}
                    variant="hero"
                    label="Schnellstart"
                  />
                </div>
              </div>
            ) : (
              <>
                {messages.map((m) => (
                  <MessageElement
                    key={m.id}
                    message={m}
                    detailCache={detailCache}
                    onOpenDrawer={(id) => setDrawerId(id)}
                  />
                ))}

                {/* Live-Bubble: Tool-Pills + Markdown-Token-Stream */}
                {sending && hasLiveContent && (
                  <LiveAssistantBubble
                    streamingText={streamingText}
                    streamingTools={streamingTools}
                    onStop={stopStream}
                  />
                )}

                {/* Verbinde-Indikator: solange noch nichts vom Server kam */}
                {sending && !hasLiveContent && (
                  <ThinkingCard onStop={stopStream} />
                )}

                {!sending && lastIsAssistant && (
                  <SuggestedPrompts
                    prompts={DEFAULT_PROMPTS}
                    onPick={pickSuggestion}
                    disabled={sending}
                    variant="compact"
                  />
                )}
              </>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Scroll-to-bottom-Floating-Button */}
          {showScrollDown && (
            <button
              type="button"
              onClick={scrollToBottom}
              aria-label="Zum Ende scrollen"
              title="Zum Ende scrollen"
              className="absolute bottom-28 right-6 z-10 grid h-9 w-9 place-items-center rounded-full border border-gray-200 bg-white text-petrol-700 shadow-md transition-all hover:bg-petrol-50 hover:shadow-lg"
            >
              <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2.5"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden
              >
                <polyline points="6 9 12 15 18 9" />
              </svg>
            </button>
          )}

          {sendError && (
            <div className="px-4 pb-2">
              <Alert tone="warning" title="Senden fehlgeschlagen">
                {sendError}
              </Alert>
            </div>
          )}

          {/* Sticky Input-Container (sticky bottom innerhalb der Section) */}
          <div className="sticky bottom-0 rounded-b-xl bg-white px-3 pb-2">
            <ChatInput
              value={input}
              onChange={setInput}
              onSend={handleSend}
              loading={sending}
              disabled={sending}
            />
          </div>
        </section>
      </div>

      {drawerPflicht && (
        <PflichtDetail
          pflicht={drawerPflicht}
          onClose={() => setDrawerId(null)}
          onOverride={handleOverride}
          loadHistory={loadHistory}
          loadDetail={loadDetail}
        />
      )}
    </div>
  );
}

// ─── Live-Assistant-Bubble waehrend Streaming ─────────────────────────────

interface LiveAssistantBubbleProps {
  streamingText: string;
  streamingTools: Map<string, StreamingTool>;
  onStop: () => void;
}

function LiveAssistantBubble({
  streamingText,
  streamingTools,
  onStop,
}: LiveAssistantBubbleProps) {
  const tools = Array.from(streamingTools.entries());
  return (
    <div className="flex items-start gap-2.5">
      <AssistantAvatar />
      <div className="min-w-0 flex-1 space-y-2.5">
        {tools.map(([callId, t]) => (
          <ToolCallPill
            key={`live-tc-${callId}`}
            tool={t.tool_name}
            input={t.input}
            summary={t.summary}
            loading={t.status === "loading"}
          />
        ))}

        {streamingText && (
          <div className="max-w-[95%] rounded-2xl rounded-tl-sm border border-gray-200 border-l-4 border-l-petrol-600 bg-white px-4 py-3 shadow-sm">
            <AssistantMarkdown text={streamingText} />
            <span
              className="ml-0.5 inline-block h-3.5 w-1.5 translate-y-0.5 animate-pulse rounded-sm bg-petrol-500 align-middle"
              aria-hidden
            />
          </div>
        )}
      </div>
      <StopButton onStop={onStop} />
    </div>
  );
}

// ─── Stream-Element: User-Bubble | Assistant-Bubble + ToolCalls + InlineCards ─

interface MessageElementProps {
  message: ChatMessage;
  detailCache: Record<
    string,
    { detail: PflichtDetailType | null; loading: boolean; error: string | null }
  >;
  onOpenDrawer: (pflichtId: string) => void;
}

/**
 * KI-Avatar (klein, petrol-Kreis mit Sparkle-Glyph). Bewusst kein extra
 * Asset — pures SVG inline, damit kein Network-Roundtrip.
 */
function AssistantAvatar() {
  return (
    <div
      aria-hidden
      className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-petrol-600 text-white shadow-sm"
    >
      <svg
        width="14"
        height="14"
        viewBox="0 0 24 24"
        fill="currentColor"
        aria-hidden
      >
        <path d="M12 2L13.5 8.5L20 10L13.5 11.5L12 18L10.5 11.5L4 10L10.5 8.5L12 2Z" />
      </svg>
    </div>
  );
}

function MessageElement({
  message,
  detailCache,
  onOpenDrawer,
}: MessageElementProps) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[80%] whitespace-pre-wrap break-words rounded-2xl rounded-br-sm bg-petrol-700 px-4 py-2.5 text-sm text-white shadow-sm">
          {message.content}
        </div>
      </div>
    );
  }

  // Assistant-Block: Avatar + Inhalt (Tool-Pills, Bubble, InlineCards).
  const ids = extractPflichtIds(message.content);

  return (
    <div className="flex items-start gap-2.5">
      <AssistantAvatar />
      <div className="min-w-0 flex-1 space-y-2.5">
        {message.tool_calls?.map((tc, i) => (
          <ToolCallPill
            key={`${message.id}-tc-${i}`}
            tool={tc.tool}
            input={tc.input}
            summary={tc.summary}
            loading={false}
          />
        ))}

        <div className="max-w-[95%] rounded-2xl rounded-tl-sm border border-gray-200 border-l-4 border-l-petrol-600 bg-white px-4 py-3 shadow-sm">
          <AssistantMarkdown text={message.content} />

          {ids.length > 0 && (
            <div className="mt-3 space-y-2">
              {ids.map((id) => {
                const state = detailCache[id];
                return (
                  <InlinePflichtCard
                    key={`${message.id}-pf-${id}`}
                    pflichtId={id}
                    detail={state?.detail ?? null}
                    loading={state?.loading ?? true}
                    error={state?.error ?? null}
                    onOpen={onOpenDrawer}
                  />
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
