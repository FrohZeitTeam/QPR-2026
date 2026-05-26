"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Alert, Spinner } from "@/components/ui";
import { AuthSplitLayout } from "@/components/auth/AuthSplitLayout";

type State = "loading" | "success" | "error" | "notoken";

export default function VerifyEmailPage() {
  const [state, setState] = useState<State>("loading");

  useEffect(() => {
    const token = new URLSearchParams(window.location.search).get("token");
    if (!token) {
      setState("notoken");
      return;
    }
    apiFetch("/auth/verify-email", {
      method: "POST",
      body: JSON.stringify({ token: token.trim() }),
    })
      .then(() => setState("success"))
      .catch((e) => {
        setState(e instanceof ApiRequestError ? "error" : "error");
      });
  }, []);

  return (
    <AuthSplitLayout
      headline="Nur noch ein Klick."
      subline="Wir bestätigen Ihre E-Mail-Adresse — danach steht Ihrem geschützten Arbeiten nichts mehr im Weg."
    >
      <div className="mb-7 text-center">
        <h1 className="text-2xl font-extrabold tracking-tight text-petrol-700">
          QPR<span className="text-cta">-2026</span>
        </h1>
        <p className="mt-1 text-sm text-gray-500">E-Mail-Bestätigung</p>
      </div>

      {state === "loading" && (
        <div className="flex flex-col items-center gap-3 py-4 text-petrol-600">
          <Spinner size={28} />
          <p className="text-sm text-gray-500">E-Mail wird bestätigt …</p>
        </div>
      )}

      {state === "success" && (
        <div className="rounded-2xl border border-green-200 bg-green-50 px-6 py-8 text-center">
          {/* Animiertes Häkchen (Pop + Ripple) — Design-Refresh #125. */}
          <div className="relative mx-auto mb-5 flex h-[88px] w-[88px] items-center justify-center rounded-full bg-ampel-gruen shadow-[0_10px_28px_rgba(30,132,73,0.32)] qpr-pop">
            <span
              className="absolute rounded-full border-2 border-green-200 qpr-ripple"
              style={{ inset: "-8px" }}
              aria-hidden="true"
            />
            <svg
              className="h-11 w-11"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#fff"
              strokeWidth={2.6}
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M20 6 9 17l-5-5" />
            </svg>
          </div>
          <h3 className="mb-2 text-xl font-extrabold text-green-800">E-Mail bestätigt!</h3>
          <p className="text-sm leading-relaxed text-green-700">
            Vielen Dank! Sie können jetzt echte Daten von Pflegebedürftigen hochladen.
          </p>
        </div>
      )}

      {state === "error" && (
        <Alert tone="error" title="Bestätigung fehlgeschlagen">
          Der Link ist ungültig, abgelaufen oder wurde bereits verwendet. Melden Sie sich an
          und fordern Sie über den Hinweis-Banner eine neue Bestätigungs-Mail an.
        </Alert>
      )}

      {state === "notoken" && (
        <Alert tone="warning" title="Kein Token gefunden">
          Bitte öffnen Sie den vollständigen Link aus Ihrer Bestätigungs-E-Mail.
        </Alert>
      )}

      <p className="mt-6 text-center text-sm text-gray-500">
        <Link href="/dashboard" className="font-medium text-petrol-700 hover:underline">
          Zum Dashboard →
        </Link>
      </p>
    </AuthSplitLayout>
  );
}
