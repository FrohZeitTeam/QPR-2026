"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Card, CardBody, Alert, Spinner } from "@/components/ui";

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
    <div className="w-full max-w-md">
      <Card className="shadow-xl">
        <CardBody className="p-8">
          <div className="mb-8 text-center">
            <h1 className="text-2xl font-bold text-petrol-700">QPR-2026</h1>
            <p className="text-gray-500 text-sm mt-1">E-Mail-Bestätigung</p>
          </div>

          {state === "loading" && (
            <div className="flex flex-col items-center gap-3 py-4 text-petrol-600">
              <Spinner size={28} />
              <p className="text-sm text-gray-500">E-Mail wird bestätigt …</p>
            </div>
          )}

          {state === "success" && (
            <Alert tone="success" title="E-Mail bestätigt ✓">
              Vielen Dank! Sie können jetzt echte Daten von Pflegebedürftigen hochladen.
            </Alert>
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
            <Link href="/dashboard" className="text-petrol-700 hover:underline font-medium">
              Zum Dashboard →
            </Link>
          </p>
        </CardBody>
      </Card>
    </div>
  );
}
