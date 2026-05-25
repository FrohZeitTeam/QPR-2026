"use client";

import { useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import { Button, Input, Alert } from "@/components/ui";
import { AuthSplitLayout } from "@/components/auth/AuthSplitLayout";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      await apiFetch("/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
    } catch {
      // Fehler absichtlich ignoriert — generische Antwort (keine E-Mail-Enumeration).
    } finally {
      setLoading(false);
      setSubmitted(true);
    }
  }

  return (
    <AuthSplitLayout
      headline="Kein Problem."
      subline="Wir bringen Sie sicher zurück in Ihr Konto — in wenigen Schritten."
    >
      <div className="mb-7 text-center">
        <h1 className="text-2xl font-extrabold tracking-tight text-petrol-700">
          QPR<span className="text-cta">-2026</span>
        </h1>
        <p className="mt-1 text-sm text-gray-500">Qualitätsprüfungs-Vorbereitung</p>
      </div>

      <h2 className="mb-2 text-lg font-bold text-gray-700">Passwort zurücksetzen</h2>

      {!submitted ? (
        <>
          <p className="mb-6 text-sm text-gray-500">
            Geben Sie Ihre E-Mail-Adresse ein. Falls ein Konto existiert, senden wir Ihnen
            einen Zurücksetzen-Link zu.
          </p>

          {error && (
            <Alert tone="error" className="mb-5">
              {error}
            </Alert>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <Input
              id="email"
              label="E-Mail-Adresse"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              placeholder="ihre@email.de"
            />
            <Button type="submit" fullWidth loading={loading}>
              {loading ? "Wird verarbeitet …" : "Link anfordern"}
            </Button>
          </form>
        </>
      ) : (
        <div className="space-y-3">
          <Alert tone="success" title="Anfrage eingegangen.">
            Falls ein Konto mit dieser E-Mail-Adresse existiert, wurde ein Zurücksetzen-Link
            per E-Mail versendet.
          </Alert>
          <p className="text-xs text-gray-500">
            Hinweis: Aus Sicherheitsgründen wird diese Meldung auch dann angezeigt, wenn die
            E-Mail-Adresse nicht bekannt ist.
          </p>
        </div>
      )}

      <p className="mt-6 text-center text-sm text-gray-500">
        <Link href="/login" className="font-medium text-petrol-700 hover:underline">
          ← Zurück zur Anmeldung
        </Link>
      </p>
    </AuthSplitLayout>
  );
}
