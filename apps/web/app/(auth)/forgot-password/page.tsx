"use client";

import { useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import { Card, CardBody, Button, Input, Alert } from "@/components/ui";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await apiFetch("/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
    } catch {
      // Fehler absichtlich ignoriert — wir geben immer eine generische Antwort zurück,
      // um keine Information über existierende E-Mail-Adressen preiszugeben.
    } finally {
      setLoading(false);
      setSubmitted(true);
    }
  }

  return (
    <div className="w-full max-w-md">
      <Card className="shadow-xl">
        <CardBody className="p-8">
          {/* Marke */}
          <div className="mb-8 text-center">
            <h1 className="text-2xl font-bold text-petrol-700">QPR-2026</h1>
            <p className="text-gray-500 text-sm mt-1">Qualitätsprüfungs-Vorbereitung</p>
          </div>

          <h2 className="text-lg font-semibold text-gray-800 mb-2">Passwort zurücksetzen</h2>

          {!submitted ? (
            <>
              <p className="text-sm text-gray-500 mb-6">
                Geben Sie Ihre E-Mail-Adresse ein. Falls ein Konto existiert, wird ein
                Zurücksetzen-Link erzeugt, den Ihnen Ihr Administrator oder der Support
                bereitstellt.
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
                Falls ein Konto mit dieser E-Mail-Adresse existiert, wurde ein
                Zurücksetzen-Link erzeugt. Der Link wird Ihnen durch Ihren Administrator
                oder den QPR-2026-Support bereitgestellt.
              </Alert>
              <p className="text-xs text-gray-500">
                Hinweis: Aus Sicherheitsgründen wird diese Meldung auch dann angezeigt,
                wenn die E-Mail-Adresse nicht bekannt ist.
              </p>
            </div>
          )}

          <p className="mt-6 text-center text-sm text-gray-500">
            <Link href="/login" className="text-petrol-700 hover:underline font-medium">
              ← Zurück zur Anmeldung
            </Link>
          </p>
        </CardBody>
      </Card>
    </div>
  );
}
