"use client";

/**
 * GoogleButton — „Mit Google anmelden/fortfahren" (Google Identity Services).
 *
 * Lädt das GIS-Script, holt die öffentliche OAuth-Client-ID aus /api/config und
 * rendert Googles offiziellen Button. Beim Klick liefert GIS ein ID-Token
 * (credential), das wir über onCredential an den aufrufenden Flow geben
 * (Login bzw. Google-Onboarding).
 *
 * Drei explizite Zustände für /api/config (statt früherem catch→null, das jeden
 * Fehler stillschweigend als „Feature aus" interpretiert hat — siehe Vorfall vom
 * 2026-05-30: Backend war 7h in Restart-Loop, /api/config gab 502, der Button
 * UND der Trenner verschwanden, sodass auch der E-Mail-Login-Pfad nicht mehr als
 * Alternative wahrgenommen wurde):
 *
 *   1. READY    — Config geladen, Feature an, Client-ID da  → Google-Button rendern.
 *   2. DISABLED — Config geladen, Feature aus oder keine ID → nichts rendern
 *                 (intendiertes Verhalten via Feature-Flag).
 *   3. ERROR    — /api/config schlug fehl (5xx/4xx/Network/Parse)
 *                 → dezente Inline-Notiz im Button-Slot anzeigen, damit der
 *                 Nutzer weiß, dass Google-Login gerade nicht geht und der
 *                 E-Mail-Login der richtige Weg ist. Kein Layout-Shift, da der
 *                 Slot dieselbe Mindesthöhe wie der echte Button behält.
 */

import { useEffect, useRef, useState } from "react";
import { apiFetch } from "@/lib/api";

interface GoogleCredentialResponse {
  credential?: string;
}

declare global {
  interface Window {
    google?: {
      accounts: {
        id: {
          initialize: (config: {
            client_id: string;
            callback: (resp: GoogleCredentialResponse) => void;
            auto_select?: boolean;
            cancel_on_tap_outside?: boolean;
          }) => void;
          renderButton: (parent: HTMLElement, options: Record<string, unknown>) => void;
        };
      };
    };
  }
}

const GIS_SRC = "https://accounts.google.com/gsi/client";

let scriptPromise: Promise<void> | null = null;
function loadGisScript(): Promise<void> {
  if (typeof window === "undefined") return Promise.resolve();
  if (window.google?.accounts?.id) return Promise.resolve();
  if (scriptPromise) return scriptPromise;
  scriptPromise = new Promise<void>((resolve, reject) => {
    const existing = document.querySelector<HTMLScriptElement>(`script[src="${GIS_SRC}"]`);
    if (existing) {
      existing.addEventListener("load", () => resolve());
      existing.addEventListener("error", () => reject(new Error("GIS load failed")));
      return;
    }
    const s = document.createElement("script");
    s.src = GIS_SRC;
    s.async = true;
    s.defer = true;
    s.onload = () => resolve();
    s.onerror = () => reject(new Error("GIS load failed"));
    document.head.appendChild(s);
  });
  return scriptPromise;
}

// Diskriminierte Union: erzwingt im UI-Code eine bewusste Verzweigung statt
// „truthy/falsy auf clientId".
export type ConfigState =
  | { kind: "loading" }
  | { kind: "ready"; clientId: string }
  | { kind: "disabled" }
  | { kind: "error"; message: string };

// Config einmal cachen (über mehrere Buttons / Renders hinweg). Auch Fehler
// werden gecached — sonst würde jeder Re-Mount erneut gegen ein kaputtes
// Backend laufen. Bei Bedarf kann ein Reload der Seite den Cache leeren.
let configPromise: Promise<ConfigState> | null = null;

const ERROR_MESSAGE =
  "Anmeldedienst vorübergehend nicht erreichbar. Bitte E-Mail-Login verwenden oder später erneut versuchen.";

function fetchConfigState(): Promise<ConfigState> {
  if (configPromise) return configPromise;
  configPromise = apiFetch<{ google_oauth_client_id?: string; google_oauth_enabled?: boolean }>(
    "/api/config"
  )
    .then<ConfigState>((c) => {
      if (c.google_oauth_enabled && c.google_oauth_client_id) {
        return { kind: "ready", clientId: c.google_oauth_client_id };
      }
      return { kind: "disabled" };
    })
    .catch<ConfigState>(() => ({ kind: "error", message: ERROR_MESSAGE }));
  return configPromise;
}

interface GoogleButtonProps {
  /** Beschriftung: "signin_with" | "signup_with" | "continue_with" */
  text?: "signin_with" | "signup_with" | "continue_with";
  onCredential: (credential: string) => void;
  onError?: (message: string) => void;
  /** Trenner-Position relativ zum Button. Default "top" ("oder"). */
  dividerPosition?: "top" | "bottom" | "none";
  /** Trenner-Text. Default "oder". */
  dividerLabel?: string;
}

export function GoogleButton({
  text = "continue_with",
  onCredential,
  onError,
  dividerPosition = "top",
  dividerLabel = "oder",
}: GoogleButtonProps) {
  const ref = useRef<HTMLDivElement>(null);
  const [state, setState] = useState<ConfigState>({ kind: "loading" });
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetchConfigState().then((s) => {
      if (!cancelled) setState(s);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (state.kind !== "ready" || !ref.current) return;
    const clientId = state.clientId;
    let cancelled = false;
    loadGisScript()
      .then(() => {
        if (cancelled || !ref.current || !window.google) return;
        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: (resp) => {
            if (resp.credential) onCredential(resp.credential);
            else onError?.("Google-Anmeldung abgebrochen.");
          },
          cancel_on_tap_outside: true,
        });
        ref.current.innerHTML = "";
        window.google.accounts.id.renderButton(ref.current, {
          type: "standard",
          theme: "outline",
          size: "large",
          text,
          shape: "rectangular",
          logo_alignment: "left",
          width: 320,
          locale: "de",
        });
        setReady(true);
      })
      .catch(() => onError?.("Google-Login konnte nicht geladen werden."));
    return () => {
      cancelled = true;
    };
  }, [state, text, onCredential, onError]);

  // (2) DISABLED — Feature-Flag aus oder keine Client-ID konfiguriert.
  //     Button und Trenner ausblenden (Original-Verhalten).
  if (state.kind === "disabled") return null;

  // (1) Trenner wird sowohl im READY- als auch im ERROR- und LOADING-Fall
  //     gezeigt, damit der Nutzer den Slot als „alternativer Login" erkennt.
  const divider = dividerPosition !== "none" && (
    <div className="flex w-full items-center gap-3 text-xs text-gray-400">
      <span className="h-px flex-1 bg-gray-200" />
      {dividerLabel}
      <span className="h-px flex-1 bg-gray-200" />
    </div>
  );

  return (
    <div className="flex flex-col items-center gap-3">
      {dividerPosition === "top" && divider}
      {state.kind === "error" ? (
        // (3) ERROR — Slot behält Mindesthöhe (kein Layout-Shift) und erklärt
        //     dem Nutzer, dass er auf E-Mail-Login ausweichen soll.
        <div
          role="status"
          className="flex min-h-[44px] w-full items-center justify-center rounded border border-amber-300 bg-amber-50 px-3 text-center text-xs text-amber-900"
        >
          {state.message}
        </div>
      ) : (
        // (1) READY (oder LOADING — GIS rendert in diesen Container, sobald
        //     state auf ready wechselt).
        <div ref={ref} className="flex min-h-[44px] w-full justify-center" aria-busy={!ready} />
      )}
      {dividerPosition === "bottom" && divider}
    </div>
  );
}
