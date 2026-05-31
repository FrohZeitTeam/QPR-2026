"use client";

/**
 * VoiceRecorder (Issue #274) — Browser-Aufnahme + Whisper-Transkript.
 *
 * Ablauf:
 *  1. User klickt "Aufnahme starten" -> getUserMedia({ audio: true })
 *  2. MediaRecorder sammelt Chunks im Speicher (audio/webm bevorzugt).
 *  3. User stoppt -> Vorschau (audio-Tag) + Re-Record + Transcribe-Buttons.
 *  4. Transcribe -> POST /api/voice-memo/transcribe (multipart) -> Transkript.
 *  5. User kann Transkript editieren und mit "Anhaengen" als Pflicht-Notiz
 *     speichern -> POST /api/voice-memo/attach.
 *
 * Browser-Kompatibilitaet:
 *  - getUserMedia + MediaRecorder sind in allen Evergreen-Browsern verfuegbar.
 *  - Falls die MIME-Praeferenz audio/webm vom Browser abgelehnt wird, fallen
 *    wir auf audio/ogg zurueck (Firefox-Fallback) — beides Allowlist-MIMEs.
 *  - Fehlt MediaRecorder komplett (Safari < 14.1), zeigen wir einen Hinweis.
 *
 * Sicherheit:
 *  - Cookie-Auth + X-Org-Id werden ueber apiUpload/apiFetch automatisch
 *    gesetzt.
 *  - Microphone-Stream-Tracks werden in jedem Pfad sauber gestoppt
 *    (stop/cancel/unmount) — kein „rotes Mic-Icon liegen lassen".
 */

import { useCallback, useEffect, useRef, useState } from "react";

import { Alert, Button, Spinner, Textarea } from "@/components/ui";
import { apiFetch, apiUpload, ApiRequestError } from "@/lib/api";

interface VoiceRecorderProps {
  /** Atlas-Pflicht-ID, an die die Notiz angehaengt werden soll. */
  pflichtId: string;
  /** Optional: Callback nach erfolgreichem Anhaengen (z. B. Drawer schliessen). */
  onAttached?: () => void;
}

type RecorderState = "idle" | "recording" | "stopped" | "transcribing" | "saving";

interface TranscribeResponse {
  transcript: string;
  engine: string;
}

interface AttachResponse {
  id: number;
  pflicht_id: string;
  transcript: string;
}

// MediaRecorder akzeptiert nur explizit unterstuetzte MIME-Typen — wir
// probieren in dieser Reihenfolge und fallen sonst auf den Browser-Default.
const PREFERRED_MIMES: ReadonlyArray<string> = [
  "audio/webm;codecs=opus",
  "audio/webm",
  "audio/ogg;codecs=opus",
  "audio/ogg",
];

function pickSupportedMime(): string | undefined {
  if (typeof window === "undefined" || typeof MediaRecorder === "undefined") {
    return undefined;
  }
  for (const mime of PREFERRED_MIMES) {
    try {
      if (MediaRecorder.isTypeSupported(mime)) return mime;
    } catch {
      // Some browsers throw on unknown MIMEs — einfach weitersuchen.
    }
  }
  return undefined;
}

function isRecorderAvailable(): boolean {
  return (
    typeof window !== "undefined" &&
    typeof MediaRecorder !== "undefined" &&
    typeof navigator !== "undefined" &&
    !!navigator.mediaDevices &&
    typeof navigator.mediaDevices.getUserMedia === "function"
  );
}

export function VoiceRecorder({ pflichtId, onAttached }: VoiceRecorderProps) {
  const [state, setState] = useState<RecorderState>("idle");
  const [error, setError] = useState<string | null>(null);
  const [transcript, setTranscript] = useState<string>("");
  const [engine, setEngine] = useState<string | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [supported] = useState<boolean>(() => isRecorderAvailable());

  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const audioBlobRef = useRef<Blob | null>(null);
  const audioMimeRef = useRef<string>("audio/webm");

  // Mic-Stream + ObjectURL bei Unmount aufraeumen
  useEffect(() => {
    return () => {
      stopStreamTracks();
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const stopStreamTracks = useCallback(() => {
    const stream = streamRef.current;
    if (stream) {
      for (const track of stream.getTracks()) track.stop();
    }
    streamRef.current = null;
  }, []);

  async function startRecording() {
    setError(null);
    setTranscript("");
    setEngine(null);
    if (audioUrl) {
      URL.revokeObjectURL(audioUrl);
      setAudioUrl(null);
    }
    audioBlobRef.current = null;
    chunksRef.current = [];

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mime = pickSupportedMime();
      audioMimeRef.current = mime ?? "audio/webm";

      const recorder = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
      recorder.ondataavailable = (ev: BlobEvent) => {
        if (ev.data && ev.data.size > 0) {
          chunksRef.current.push(ev.data);
        }
      };
      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, {
          type: audioMimeRef.current,
        });
        audioBlobRef.current = blob;
        const url = URL.createObjectURL(blob);
        setAudioUrl(url);
        setState("stopped");
        stopStreamTracks();
      };
      recorder.onerror = () => {
        setError("Aufnahme fehlgeschlagen.");
        stopStreamTracks();
        setState("idle");
      };
      recorderRef.current = recorder;
      recorder.start();
      setState("recording");
    } catch (e) {
      stopStreamTracks();
      const msg =
        e instanceof Error
          ? e.message
          : "Mikrofon-Zugriff verweigert oder nicht verfuegbar.";
      setError(msg);
      setState("idle");
    }
  }

  function stopRecording() {
    const rec = recorderRef.current;
    if (rec && rec.state !== "inactive") {
      rec.stop();
    }
  }

  function discardRecording() {
    audioBlobRef.current = null;
    chunksRef.current = [];
    if (audioUrl) {
      URL.revokeObjectURL(audioUrl);
      setAudioUrl(null);
    }
    setTranscript("");
    setEngine(null);
    setError(null);
    setState("idle");
  }

  async function transcribe() {
    const blob = audioBlobRef.current;
    if (!blob) {
      setError("Keine Aufnahme vorhanden.");
      return;
    }
    setError(null);
    setState("transcribing");
    try {
      const form = new FormData();
      // Backend prueft Content-Type strikt (audio/webm | audio/ogg).
      const filename =
        audioMimeRef.current.includes("ogg") ? "memo.ogg" : "memo.webm";
      form.append("audio", blob, filename);
      const data = await apiUpload<TranscribeResponse>(
        "/api/voice-memo/transcribe",
        form,
      );
      setTranscript(data.transcript);
      setEngine(data.engine);
      setState("stopped");
    } catch (e) {
      const detail =
        e instanceof ApiRequestError
          ? e.detail
          : e instanceof Error
            ? e.message
            : "Transkription fehlgeschlagen.";
      setError(detail);
      setState("stopped");
    }
  }

  async function attach() {
    const text = transcript.trim();
    if (!text) {
      setError("Transkript ist leer.");
      return;
    }
    setError(null);
    setState("saving");
    try {
      await apiFetch<AttachResponse>("/api/voice-memo/attach", {
        method: "POST",
        body: {
          pflicht_id: pflichtId,
          transcript_text: text,
        } as unknown as BodyInit,
      });
      discardRecording();
      onAttached?.();
    } catch (e) {
      const detail =
        e instanceof ApiRequestError
          ? e.detail
          : e instanceof Error
            ? e.message
            : "Anhaengen fehlgeschlagen.";
      setError(detail);
      setState("stopped");
    }
  }

  if (!supported) {
    return (
      <Alert tone="warning">
        Dein Browser unterstuetzt keine Audio-Aufnahme. Bitte einen aktuellen
        Browser nutzen (Chrome, Edge, Firefox, Safari 14.1+).
      </Alert>
    );
  }

  return (
    <div className="space-y-3">
      {error && <Alert tone="error">{error}</Alert>}

      {state === "idle" && (
        <Button size="sm" onClick={startRecording} type="button">
          Aufnahme starten
        </Button>
      )}

      {state === "recording" && (
        <div className="flex items-center gap-3">
          <span
            aria-hidden
            className="inline-block h-3 w-3 animate-pulse rounded-full bg-red-500"
          />
          <span className="text-sm text-gray-700">Aufnahme laeuft …</span>
          <Button size="sm" variant="secondary" onClick={stopRecording} type="button">
            Stoppen
          </Button>
        </div>
      )}

      {state !== "idle" && state !== "recording" && audioUrl && (
        <div className="space-y-2">
          <audio src={audioUrl} controls className="w-full" />
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              onClick={transcribe}
              type="button"
              disabled={state === "transcribing" || state === "saving"}
              loading={state === "transcribing"}
            >
              Transkribieren
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onClick={discardRecording}
              type="button"
              disabled={state === "transcribing" || state === "saving"}
            >
              Verwerfen
            </Button>
          </div>
        </div>
      )}

      {state === "transcribing" && (
        <div className="flex items-center gap-2 text-sm text-gray-500">
          <Spinner size={14} /> Whisper transkribiert …
        </div>
      )}

      {(transcript || state === "saving") && (
        <div className="space-y-2">
          <label className="block text-xs font-medium text-gray-700">
            Transkript {engine ? <span className="text-gray-400">({engine})</span> : null}
          </label>
          <Textarea
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            rows={4}
            disabled={state === "saving"}
            placeholder="Transkript hier editieren bevor es als Notiz angehaengt wird …"
          />
          <Button
            size="sm"
            onClick={attach}
            type="button"
            disabled={!transcript.trim() || state === "saving"}
            loading={state === "saving"}
          >
            Als Notiz anhaengen
          </Button>
        </div>
      )}
    </div>
  );
}
