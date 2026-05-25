"use client";

/**
 * EmailVerifyBanner — sanftes Gate für unbestätigte E-Mail (#E-Mail-Verifikation).
 *
 * Zugang & Testphase laufen weiter; nur der Upload echter Patientendaten ist
 * gesperrt, bis die Adresse bestätigt ist. Zeigt sich nur, wenn verified === false.
 */

import { useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";

interface EmailVerifyBannerProps {
  verified: boolean;
  email?: string;
}

export function EmailVerifyBanner({ verified, email }: EmailVerifyBannerProps) {
  const [state, setState] = useState<"idle" | "sending" | "sent" | "error">("idle");

  if (verified) return null;

  async function resend() {
    setState("sending");
    try {
      await apiFetch("/api/me/resend-verification", { method: "POST" });
      setState("sent");
    } catch (e) {
      setState(e instanceof ApiRequestError && e.status === 429 ? "error" : "error");
    }
  }

  return (
    <div
      role="alert"
      aria-live="polite"
      className="flex items-start gap-3 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900"
    >
      <svg
        aria-hidden="true"
        className="mt-0.5 h-5 w-5 shrink-0 text-amber-500"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
        strokeWidth={2}
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
        />
      </svg>

      <p className="leading-relaxed">
        <span className="font-semibold">Bitte bestätigen Sie Ihre E-Mail-Adresse{email ? ` (${email})` : ""}.&nbsp;</span>
        Wir haben Ihnen einen Bestätigungslink geschickt. Ihr Zugang inkl. Testphase funktioniert
        weiter — erst zum <span className="font-medium">Hochladen echter Daten von
        Pflegebedürftigen</span> ist die Bestätigung nötig.{" "}
        {state === "sent" ? (
          <span className="font-medium text-green-700">Neue Mail gesendet ✓ — bitte auch den Spam-Ordner prüfen.</span>
        ) : state === "error" ? (
          <span className="font-medium text-red-700">Senden gerade nicht möglich — bitte später erneut versuchen.</span>
        ) : (
          <button
            type="button"
            onClick={resend}
            disabled={state === "sending"}
            className="font-medium underline underline-offset-2 hover:text-amber-700 transition-colors disabled:opacity-60"
          >
            {state === "sending" ? "Wird gesendet …" : "Bestätigungs-Mail erneut senden →"}
          </button>
        )}
      </p>
    </div>
  );
}
