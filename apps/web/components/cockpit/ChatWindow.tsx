"use client";

/**
 * ChatWindow — Hauptbereich des QM-Chats (Issue #255).
 *
 * Funktionsumfang
 * ----------------
 * - Conversation-Sidebar links: bisherige Threads, Klick laedt Verlauf.
 * - Message-Liste mit User-/Assistant-Bubbles.
 * - Tool-Call-Anzeige unter Assistant-Bubbles: kompakte Zeile
 *   "KI prueft: get_pflicht_detail(P-051)".
 * - Input unten, Send-Button.
 * - Bei 503 (kein API-Key/Atlas) bzw. 429 (Rate-Limit) → freundlicher
 *   Hinweis statt roter Fehler-Alarm.
 *
 * Single-Page-State (kein Routing): Conversation-ID lebt im React-State.
 * Wir koennten sie in den URL-Query packen — fuer den ersten Wurf reicht
 * uns die innere Sidebar-Auswahl.
 */
import { useCallback, useEffect, useState } from "react";
import { Alert, Button, Card, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { ApiRequestError, apiFetch } from "@/lib/api";
import { ChatInput } from "./ChatInput";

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

// ─── Komponente ───────────────────────────────────────────────────────────

export function ChatWindow() {
  const [conversations, setConversations] = useState<ConversationListItem[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [sendError, setSendError] = useState<string | null>(null);

  const loadConversations = useCallback(async () => {
    try {
      const data = await apiFetch<ConversationListItem[]>(
        "/api/chat/conversations",
      );
      setConversations(data);
    } catch (err) {
      // Liste fehlt zu duerfen ist nicht schlimm — Chat funktioniert trotzdem.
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

  const handleSend = useCallback(async () => {
    const text = input.trim();
    if (!text || sending) return;
    setSending(true);
    setSendError(null);

    // Optimistic-Update: User-Bubble sofort einblenden.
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
      // Optimistic-User-Bubble bleibt; Assistant-Bubble nachschieben.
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
        // Liste neu laden — neue Conversation einblenden.
        void loadConversations();
      }
    } catch (err) {
      // Optimistic-User-Bubble entfernen, da Backend die Frage NICHT
      // persistiert hat (bzw. wir wissen es nicht — sicherer rauszunehmen).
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
  }, [activeId, input, loadConversations, sending]);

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

      <div className="grid grid-cols-12 gap-4">
        {/* ── Sidebar: Verlauf ───────────────────────────────── */}
        <aside className="col-span-12 md:col-span-3">
          <Card>
            <div className="px-3 py-2 flex items-center justify-between border-b border-gray-200">
              <span className="text-sm font-medium text-gray-700">Verlauf</span>
              <Button
                size="sm"
                variant="ghost"
                onClick={startNewChat}
                aria-label="Neue Frage"
              >
                Neu
              </Button>
            </div>
            {conversations.length === 0 ? (
              <div className="px-3 py-4 text-xs text-gray-500">
                Noch keine Conversations.
              </div>
            ) : (
              <ul className="divide-y divide-gray-100">
                {conversations.map((c) => (
                  <li key={c.id}>
                    <button
                      onClick={() => loadConversation(c.id)}
                      className={
                        "w-full text-left px-3 py-2 text-sm hover:bg-gray-50 "
                        + (activeId === c.id ? "bg-petrol-50 font-medium" : "")
                      }
                    >
                      <div className="truncate">{c.titel}</div>
                      <div className="text-xs text-gray-500">
                        {new Date(c.updated_at).toLocaleDateString("de-DE")}
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </aside>

        {/* ── Chat-Pane ──────────────────────────────────────── */}
        <section className="col-span-12 md:col-span-9">
          <Card>
            <div
              className="flex flex-col h-[60vh]"
              role="log"
              aria-live="polite"
              aria-label="Chat-Verlauf"
            >
              <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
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
                  messages.map((m) => <MessageBubble key={m.id} message={m} />)
                )}
                {sending && (
                  <div className="flex items-center gap-2 text-sm text-gray-500">
                    <Spinner size={14} />
                    <span>KI denkt nach…</span>
                  </div>
                )}
              </div>

              {sendError && (
                <div className="px-4 pb-2">
                  <Alert tone="warning" title="Senden fehlgeschlagen">
                    {sendError}
                  </Alert>
                </div>
              )}

              <ChatInput
                value={input}
                onChange={setInput}
                onSend={handleSend}
                loading={sending}
                disabled={sending}
              />
            </div>
          </Card>
        </section>
      </div>
    </div>
  );
}

// ─── Bubbles ───────────────────────────────────────────────────────────────

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";
  return (
    <div className={"flex " + (isUser ? "justify-end" : "justify-start")}>
      <div
        className={
          "max-w-[80%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap break-words "
          + (isUser
            ? "bg-cta text-white rounded-br-sm"
            : "bg-gray-100 text-gray-900 rounded-bl-sm")
        }
      >
        {message.content}
        {message.tool_calls && message.tool_calls.length > 0 && (
          <div className="mt-2 pt-2 border-t border-gray-300/40 space-y-1">
            {message.tool_calls.map((tc, i) => (
              <div
                key={i}
                className="text-xs text-gray-600 font-mono"
                title={JSON.stringify(tc.input)}
              >
                <span className="text-petrol-600 font-medium">KI prueft:</span>{" "}
                {tc.summary}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
