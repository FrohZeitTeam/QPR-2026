/**
 * chat-stream.ts — SSE-Client fuer den /api/chat/message/stream-Endpoint.
 *
 * Backend liefert Server-Sent-Events im Frame-Format
 *
 *     event: <type>\n
 *     data: <json>\n
 *     \n
 *
 * mit folgenden Eventtypen (siehe `apps/backend/app/services/cockpit_chat.py`):
 *
 *  - conversation_started  { conversation_id, user_message_id }
 *  - tool_call_started     { tool_name, tool_input, call_id }
 *  - tool_call_finished    { call_id, result_summary }
 *  - text_delta            { delta }
 *  - done                  { assistant_message_id, total_text, tool_calls }
 *  - error                 { detail }
 *
 * Diese Datei kapselt:
 *   - fetch(...) + ReadableStream + TextDecoder + Zeilen-Parser
 *   - typsicheres async-Generator-Interface fuer Verwendung im React-Layer
 *   - Abort-Support fuer den Stop-Button (AbortSignal)
 *
 * Hinweis: wir verwenden bewusst fetch + ReadableStream statt EventSource,
 * weil EventSource keinen POST-Body unterstuetzt und kein Header-Tuning
 * (Cookies-via-credentials ist mit fetch trivial via `credentials: "include"`).
 */

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// ─── Aktive Org-Header (siehe lib/api.ts) ─────────────────────────────────
const ACTIVE_ORG_KEY = "qpr_active_org";

function getActiveOrgId(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(ACTIVE_ORG_KEY);
}

// ─── Event-Typen ──────────────────────────────────────────────────────────

export interface ConversationStartedEvent {
  type: "conversation_started";
  conversation_id: number;
  user_message_id: number;
}

export interface ToolCallStartedEvent {
  type: "tool_call_started";
  tool_name: string;
  tool_input: Record<string, unknown>;
  call_id: string;
}

export interface ToolCallFinishedEvent {
  type: "tool_call_finished";
  call_id: string;
  result_summary: string;
}

export interface TextDeltaEvent {
  type: "text_delta";
  delta: string;
}

export interface ToolCallRecord {
  tool: string;
  input: Record<string, unknown>;
  summary: string;
}

export interface DoneEvent {
  type: "done";
  assistant_message_id: number;
  total_text: string;
  tool_calls: ToolCallRecord[];
}

export interface ErrorEvent {
  type: "error";
  detail: string;
}

export type StreamEvent =
  | ConversationStartedEvent
  | ToolCallStartedEvent
  | ToolCallFinishedEvent
  | TextDeltaEvent
  | DoneEvent
  | ErrorEvent;

// ─── Frame-Parser ─────────────────────────────────────────────────────────

interface RawFrame {
  event: string;
  data: string;
}

/**
 * Parst einen einzelnen SSE-Frame (zwei Zeilen, getrennt durch \n) in ein
 * RawFrame-Objekt. Unbekannte Felder werden ignoriert (siehe SSE-Spec).
 */
function parseFrame(block: string): RawFrame | null {
  let evt = "message";
  const dataLines: string[] = [];
  for (const rawLine of block.split("\n")) {
    const line = rawLine.replace(/\r$/, "");
    if (!line || line.startsWith(":")) continue;
    const idx = line.indexOf(":");
    if (idx < 0) continue;
    const field = line.slice(0, idx);
    // Spec: nach dem ":" optional ein Space, der ignoriert wird
    const value = line.slice(idx + 1).replace(/^ /, "");
    if (field === "event") {
      evt = value;
    } else if (field === "data") {
      dataLines.push(value);
    }
    // id, retry: aktuell uninteressant
  }
  if (dataLines.length === 0) return null;
  return { event: evt, data: dataLines.join("\n") };
}

function frameToStreamEvent(frame: RawFrame): StreamEvent | null {
  let parsed: unknown;
  try {
    parsed = JSON.parse(frame.data);
  } catch {
    return null;
  }
  if (!parsed || typeof parsed !== "object") return null;
  const obj = parsed as Record<string, unknown>;
  const t = (obj.type as string) ?? frame.event;
  switch (t) {
    case "conversation_started":
    case "tool_call_started":
    case "tool_call_finished":
    case "text_delta":
    case "done":
    case "error":
      return { ...obj, type: t } as StreamEvent;
    default:
      return null;
  }
}

// ─── Options ──────────────────────────────────────────────────────────────

export interface StreamChatMessageOpts {
  message: string;
  conversation_id?: number | null;
  signal?: AbortSignal;
}

export class StreamHttpError extends Error {
  constructor(
    public readonly status: number,
    public readonly detail: string,
  ) {
    super(`Stream HTTP ${status}: ${detail}`);
    this.name = "StreamHttpError";
  }
}

/**
 * Async-Generator: yieldet strukturierte StreamEvents bis der Server `done`
 * oder `error` schickt oder die Verbindung schliesst.
 *
 * Verwendung:
 *
 *   const ctrl = new AbortController();
 *   for await (const ev of streamChatMessage({ message: "Hi", signal: ctrl.signal })) {
 *     switch (ev.type) { ... }
 *   }
 *   // Stop-Button: ctrl.abort()
 *
 * Wenn der AbortSignal feuert, beendet sich der Generator durch eine
 * DOMException("AbortError"), die der Aufrufer NICHT als Fehler behandeln
 * muss — wir fangen sie hier und yielden still nichts mehr.
 */
export async function* streamChatMessage(
  opts: StreamChatMessageOpts,
): AsyncGenerator<StreamEvent, void, void> {
  const url = `${BASE_URL}/api/chat/message/stream`;
  const headers = new Headers({
    "Content-Type": "application/json",
    Accept: "text/event-stream",
  });
  const orgId = getActiveOrgId();
  if (orgId) headers.set("X-Org-Id", orgId);

  let res: Response;
  try {
    res = await fetch(url, {
      method: "POST",
      headers,
      credentials: "include",
      body: JSON.stringify({
        message: opts.message,
        conversation_id: opts.conversation_id ?? undefined,
      }),
      signal: opts.signal,
    });
  } catch (err) {
    if ((err as { name?: string } | null)?.name === "AbortError") return;
    throw err;
  }

  if (!res.ok) {
    let detail = res.statusText || "Unbekannter Fehler";
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
      else detail = JSON.stringify(body);
    } catch {
      // Body ist evtl. kein JSON — Detail bleibt statusText
    }
    throw new StreamHttpError(res.status, detail);
  }

  if (!res.body) {
    throw new StreamHttpError(0, "Kein Response-Body fuer Stream.");
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  try {
    while (true) {
      let chunk: ReadableStreamReadResult<Uint8Array>;
      try {
        chunk = await reader.read();
      } catch (err) {
        if ((err as { name?: string } | null)?.name === "AbortError") return;
        throw err;
      }
      if (chunk.done) {
        // Eventuell verbliebenen Buffer noch parsen (Server hat ggf. kein
        // finales \n\n geschickt).
        if (buffer.trim()) {
          const frame = parseFrame(buffer);
          if (frame) {
            const ev = frameToStreamEvent(frame);
            if (ev) yield ev;
          }
        }
        return;
      }
      buffer += decoder.decode(chunk.value, { stream: true });

      // SSE-Frames sind durch eine Leerzeile (\n\n) getrennt
      let sep: number;
      while ((sep = buffer.indexOf("\n\n")) !== -1) {
        const block = buffer.slice(0, sep);
        buffer = buffer.slice(sep + 2);
        const frame = parseFrame(block);
        if (!frame) continue;
        const ev = frameToStreamEvent(frame);
        if (ev) yield ev;
      }
    }
  } finally {
    try {
      reader.releaseLock();
    } catch {
      // Lock ist evtl. schon weg, egal
    }
  }
}
