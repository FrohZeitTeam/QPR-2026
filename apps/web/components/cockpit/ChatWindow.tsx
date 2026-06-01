"use client";

/**
 * ChatWindow — Hauptbereich des QM-Chats (Issue #255 + UI-Refresh Phase B).
 *
 * Layout (Mockup-Vorlage: apps/marketing/.../cockpit-chat.astro):
 *   [Sidebar 240px] [Chat-Stream flex-1]
 *      - History     - Disclaimer-Banner (optional)
 *      - + Neu       - Messages (User + Assistant + ToolCallPill + InlineCard)
 *                    - SuggestedPrompts
 *                    - ChatInput
 *
 * Strukturierte Antworten
 * ------------------------
 * Backend liefert `tool_calls: ToolCall[]` und `response: string`.
 * - Tool-Calls werden ALS EIGENE Stream-Elemente (ToolCallPill) VOR der
 *   Assistant-Bubble gerendert, NICHT mehr unten in der Bubble — das matcht
 *   den Mockup-Flow.
 * - Wir scannen den Assistant-Text auf Atlas-Pflicht-IDs (Regex unten) und
 *   rendern fuer jeden Treffer eine InlinePflichtCard unter der Bubble.
 *   Detail wird lazy via /api/cockpit/atlas/pflicht/{id} geladen + gecached.
 *
 * Drawer
 * ------
 * Klick auf "Details ansehen" in einer InlinePflichtCard oeffnet den
 * vorhandenen PflichtDetail-Drawer. Wir haben dafuer die Pflicht (als
 * PflichtMitStatus-Shape) — die ableiten wir aus dem geladenen Detail.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Alert, EmptyState, PageHeader, Spinner } from "@/components/ui";
import type {
  PflichtDetail as PflichtDetailType,
  PflichtMitStatus,
  PflichtStatus,
  StatusHistoryEntry,
} from "@/hooks/useAtlasPflichten";
import { ApiRequestError, apiFetch } from "@/lib/api";
import { ChatInput } from "./ChatInput";
import { ChatHistorySidebar, type HistoryItem } from "./ChatHistorySidebar";
import { DisclaimerBanner } from "./DisclaimerBanner";
import { InlinePflichtCard, isReviewOrEntwurf } from "./InlinePflichtCard";
import { PflichtDetail } from "./PflichtDetail";
import { SuggestedPrompts } from "./SuggestedPrompts";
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

interface ChatTurnResponse {
  response: string;
  tool_calls: ToolCall[];
  conversation_id: number;
}

// ─── Pflicht-ID-Erkennung im Assistant-Text ────────────────────────────────
//
// Atlas-IDs treten in zwei Formen auf:
//   1. SHORT-FORM in Caps:  "P-051", "QM-13"  → \b[A-Z]{1,5}-\d+\b
//   2. SLUG-FORM:           "asr-a22-brandschutzhelfer", "dguv-v1-22"
//      → \b[a-z]+(?:-[a-z0-9]+){1,5}\b mit mind. 2 Bindestrichen ODER bekanntem
//        Praefix. Wir bleiben pragmatisch: 2+ Segmente alpha-num, kein Leerzeichen.
//
// Mehrfach-Erwaehnungen derselben ID werden dedupliziert (Set).
//
// FALSE-POSITIVES sind tolerabel: die loadDetail-Call schlaegt mit 404 fehl,
// die InlinePflichtCard zeigt dann den Fehler-State — kein Crash.
const SHORT_ID_RE = /\b[A-Z]{1,5}-\d{1,6}\b/g;
const SLUG_ID_RE = /\b[a-z]{2,}(?:-[a-z0-9]+){2,}\b/g;

function extractPflichtIds(text: string): string[] {
  const found = new Set<string>();
  for (const m of text.matchAll(SHORT_ID_RE)) found.add(m[0]);
  for (const m of text.matchAll(SLUG_ID_RE)) found.add(m[0]);
  return Array.from(found);
}

// ─── Default-Suggestions (Mockup-Set) ─────────────────────────────────────
const DEFAULT_SUGGESTIONS = [
  "Welche Pflichten gelten ab 10 Mitarbeitern?",
  "Brauche ich einen Datenschutzbeauftragten?",
  "Wie oft muss die Brandschutzunterweisung wiederholt werden?",
  "Welche Aushaenge sind Pflicht?",
];

// ─── Helpers ──────────────────────────────────────────────────────────────

/**
 * Erzeugt einen PflichtMitStatus-Shape aus einem geladenen Detail.
 * Wird gebraucht, damit der bestehende PflichtDetail-Drawer geoeffnet werden
 * kann, ohne dass wir die ganze Cockpit-Liste laden muessen.
 */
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

// ─── Komponente ───────────────────────────────────────────────────────────

export function ChatWindow() {
  const [conversations, setConversations] = useState<ConversationListItem[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [sendError, setSendError] = useState<string | null>(null);

  // Detail-Cache: pflicht_id → state. Wird ueber Assistant-Bubbles geteilt,
  // damit dieselbe ID nicht mehrfach geladen wird.
  type DetailState = {
    detail: PflichtDetailType | null;
    loading: boolean;
    error: string | null;
  };
  const [detailCache, setDetailCache] = useState<Record<string, DetailState>>({});

  // Drawer-State: aktive Pflicht-ID + ihr Detail.
  const [drawerId, setDrawerId] = useState<string | null>(null);

  // ─── Pre-Fill aus URL (Cross-Link Readiness → Chat, Phase A) ─────────
  // ``/cockpit/chat?prompt=…`` aus dem "Frag KI"-Button im Readiness-
  // Wizard. Wir uebernehmen den Wert genau EINMAL in das Input-Feld;
  // weitere Toggles der URL aendern den Input nicht (sonst wuerde der
  // Nutzer beim Tippen überschrieben).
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
    setActiveId(null);
    setMessages([]);
    setSendError(null);
  }, []);

  // Detail lazy laden + cachen. Wird sowohl von InlinePflichtCard als auch
  // vom PflichtDetail-Drawer benutzt (Drawer-Signatur: liefert Promise zurueck).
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
  // useEffect statt useMemo, damit setState im Effect erlaubt ist.
  useEffect(() => {
    const allIds = new Set<string>();
    for (const m of messages) {
      if (m.role !== "assistant") continue;
      for (const id of extractPflichtIds(m.content)) allIds.add(id);
    }
    if (allIds.size === 0) return;

    // Liste der IDs, die noch nicht im Cache sind.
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

    // Parallele Fetches. Fehler werden pro-ID geloggt — kein globaler Crash.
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

  // History-Loader (an PflichtDetail-Drawer durchgereicht).
  const loadHistory = useCallback(
    async (pflichtId: string): Promise<StatusHistoryEntry[]> => {
      const path = `/api/cockpit/atlas/status/${encodeURIComponent(pflichtId)}/history`;
      return apiFetch<StatusHistoryEntry[]>(path);
    },
    [],
  );

  // Override-Handler (an PflichtDetail-Drawer durchgereicht).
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
      // Detail-Cache invalidieren, damit das Drawer-Refresh frische Felder bekommt.
      setDetailCache((prev) => {
        const next = { ...prev };
        delete next[pflichtId];
        return next;
      });
    },
    [],
  );

  // ─── Senden ──────────────────────────────────────────────────────────

  const sendMessage = useCallback(
    async (text: string) => {
      if (!text.trim() || sending) return;
      setSending(true);
      setSendError(null);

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

      try {
        const resp = await apiFetch<ChatTurnResponse>("/api/chat/message", {
          method: "POST",
          body: JSON.stringify({
            message: text,
            conversation_id: activeId ?? undefined,
          }),
        });
        setMessages((prev) => [
          ...prev,
          {
            id: Date.now(),
            role: "assistant",
            content: resp.response,
            tool_calls: resp.tool_calls,
            created_at: new Date().toISOString(),
          },
        ]);
        if (resp.conversation_id !== activeId) {
          setActiveId(resp.conversation_id);
          void loadConversations();
        }
      } catch (err) {
        setMessages((prev) => prev.filter((m) => m.id !== tempId));
        if (err instanceof ApiRequestError) {
          if (err.status === 503) {
            setSendError(
              "Der QM-Chat ist gerade nicht verfuegbar (KI-Service nicht konfiguriert). "
              + "Bitte spaeter erneut versuchen.",
            );
          } else if (err.status === 429) {
            setSendError(
              "Du hast das Stunden-Limit erreicht. "
              + "Bitte versuche es in einer Stunde erneut.",
            );
          } else if (err.status === 403) {
            setSendError("Diese Funktion ist nur fuer Inhaber/QMB verfuegbar.");
          } else {
            setSendError(err.detail);
          }
        } else {
          setSendError("Unerwarteter Fehler beim Senden.");
        }
      } finally {
        setSending(false);
      }
    },
    [activeId, loadConversations, sending],
  );

  const handleSend = useCallback(() => {
    void sendMessage(input);
  }, [input, sendMessage]);

  const pickSuggestion = useCallback(
    (p: string) => {
      setInput(p);
      // Direkt senden — entspricht dem Mockup-Verhalten (Chip = One-Click-Frage).
      void sendMessage(p);
    },
    [sendMessage],
  );

  // ─── Disclaimer-Trigger ─────────────────────────────────────────────
  // Banner erscheint, wenn die LETZTE Assistant-Message Atlas-Pflichten
  // zitiert, die im Review-/Entwurfs-Status sind.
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

  // ─── Render ──────────────────────────────────────────────────────────
  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title="QM-Chat"
        description="Frag den Atlas — KI antwortet mit echten Pflichten und Quellen."
      />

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
          className="flex flex-col gap-4 rounded-xl border border-gray-200 bg-white p-4"
          role="log"
          aria-live="polite"
          aria-label="Chat-Verlauf"
        >
          <div className="flex-1 space-y-4 overflow-y-auto" style={{ minHeight: "55vh" }}>
            {messages.length === 0 && !sending ? (
              <EmptyState
                title="Stell deine Frage"
                description={
                  'Beispiele: "Was muss ich fuer Brandschutz tun?", '
                  + '"Welche Pflichten habe ich beim Hygieneplan?", '
                  + '"Was ist mein aktueller Compliance-Status?".'
                }
              />
            ) : (
              messages.map((m) => (
                <MessageElement
                  key={m.id}
                  message={m}
                  detailCache={detailCache}
                  onOpenDrawer={(id) => setDrawerId(id)}
                />
              ))
            )}
            {sending && (
              <div className="flex items-center gap-2 text-sm text-gray-500">
                <Spinner size={14} />
                <span>KI denkt nach…</span>
              </div>
            )}
          </div>

          {sendError && (
            <Alert tone="warning" title="Senden fehlgeschlagen">
              {sendError}
            </Alert>
          )}

          <SuggestedPrompts
            prompts={DEFAULT_SUGGESTIONS}
            onPick={pickSuggestion}
            disabled={sending}
          />

          <ChatInput
            value={input}
            onChange={setInput}
            onSend={handleSend}
            loading={sending}
            disabled={sending}
          />
        </section>
      </div>

      {/* Drawer wird ueber InlinePflichtCard.Details-Link geoeffnet. Wir
          rendern ihn nur, wenn das Detail bereits im Cache ist — sonst kommt
          beim Klick auf "Details" gar nichts und wir zeigen einen Spinner
          (das uebernimmt der Effect oben, der das Detail bereits beim
          Stream-Render geladen hat — Klick passiert also IMMER nach Load). */}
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

// ─── Stream-Element: User-Bubble | Assistant-Bubble + ToolCalls + InlineCards ─

interface MessageElementProps {
  message: ChatMessage;
  detailCache: Record<
    string,
    { detail: PflichtDetailType | null; loading: boolean; error: string | null }
  >;
  onOpenDrawer: (pflichtId: string) => void;
}

function MessageElement({
  message,
  detailCache,
  onOpenDrawer,
}: MessageElementProps) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[80%] whitespace-pre-wrap break-words rounded-2xl rounded-br-sm bg-petrol-700 px-4 py-3 text-sm text-white">
          {message.content}
        </div>
      </div>
    );
  }

  // Assistant-Block: zuerst Tool-Call-Pills (sequentiell), dann Bubble,
  // dann InlinePflichtCards fuer jede zitierte Atlas-ID.
  const ids = extractPflichtIds(message.content);

  return (
    <div className="space-y-3">
      {message.tool_calls?.map((tc, i) => (
        <ToolCallPill
          key={`${message.id}-tc-${i}`}
          tool={tc.tool}
          input={tc.input}
          summary={tc.summary}
        />
      ))}

      <div className="flex justify-start">
        <div className="max-w-[90%] rounded-2xl rounded-bl-sm border border-petrol-100 bg-petrol-50 px-4 py-3 text-sm text-gray-900">
          <div className="whitespace-pre-wrap break-words leading-relaxed">
            {message.content}
          </div>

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
