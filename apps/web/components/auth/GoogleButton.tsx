"use client";

/**
 * GoogleButton — „Mit Google anmelden/fortfahren" (Google Identity Services).
 *
 * Lädt das GIS-Script, holt die öffentliche OAuth-Client-ID aus /api/config und
 * rendert Googles offiziellen Button. Beim Klick liefert GIS ein ID-Token
 * (credential), das wir über onCredential an den aufrufenden Flow geben
 * (Login bzw. Google-Onboarding). Ist keine Client-ID konfiguriert, rendert
 * die Komponente nichts (Feature-Flag über das Vorhandensein der ID).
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

// Client-ID einmal cachen (über mehrere Buttons / Renders hinweg).
let configPromise: Promise<string | null> | null = null;
function fetchClientId(): Promise<string | null> {
  if (configPromise) return configPromise;
  configPromise = apiFetch<{ google_oauth_client_id?: string; google_oauth_enabled?: boolean }>(
    "/api/config"
  )
    .then((c) => (c.google_oauth_enabled && c.google_oauth_client_id ? c.google_oauth_client_id : null))
    .catch(() => null);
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
  const [clientId, setClientId] = useState<string | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetchClientId().then((id) => {
      if (!cancelled) setClientId(id);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!clientId || !ref.current) return;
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
  }, [clientId, text, onCredential, onError]);

  // Kein Client-ID konfiguriert → Button (und Trenner) ausblenden.
  if (clientId === null) return null;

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
      <div ref={ref} className="flex min-h-[44px] w-full justify-center" aria-busy={!ready} />
      {dividerPosition === "bottom" && divider}
    </div>
  );
}
