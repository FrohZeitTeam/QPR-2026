"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { Card, CardBody, Button, Input, Alert } from "@/components/ui";
import { GoogleButton } from "@/components/auth/GoogleButton";

export default function LoginPage() {
  const { login, loginWithGoogle } = useAuth();
  const router = useRouter();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleGoogle(credential: string) {
    setError(null);
    setLoading(true);
    try {
      const needsOnboarding = await loginWithGoogle(credential);
      if (needsOnboarding) {
        // Kein Konto → mit Google zur Registrierung wechseln (Identität + Token
        // werden für das Onboarding-Formular zwischengespeichert).
        sessionStorage.setItem(
          "qpr_google_onboard",
          JSON.stringify({ credential, ...needsOnboarding })
        );
        router.push("/onboarding?google=1");
        return;
      }
      router.replace("/dashboard");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Google-Anmeldung fehlgeschlagen.");
      setLoading(false);
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await login(email, password);
      router.replace("/dashboard");
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Anmeldung fehlgeschlagen. Bitte prüfen Sie Ihre Zugangsdaten."
      );
    } finally {
      setLoading(false);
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

          <h2 className="text-lg font-semibold text-gray-800 mb-6">Anmelden</h2>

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

            <Input
              id="password"
              label="Passwort"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              placeholder="Ihr Passwort"
            />

            <Button type="submit" fullWidth loading={loading}>
              {loading ? "Wird angemeldet …" : "Anmelden"}
            </Button>
          </form>

          <div className="mt-6">
            <GoogleButton
              text="signin_with"
              onCredential={handleGoogle}
              onError={(m) => setError(m)}
            />
          </div>

          <div className="mt-6 flex flex-col items-center gap-2 text-sm text-gray-500">
            <Link href="/forgot-password" className="text-petrol-700 hover:underline">
              Passwort vergessen?
            </Link>
            <span>
              Noch kein Konto?{" "}
              <Link href="/onboarding" className="text-petrol-700 hover:underline font-medium">
                Jetzt registrieren
              </Link>
            </span>
          </div>

          {/* Rechtliche Transparenz (Anbieterkennzeichnung, DSGVO Art. 13) */}
          <div className="mt-4 pt-4 border-t border-gray-100 flex flex-wrap justify-center gap-x-4 gap-y-1 text-xs text-gray-500">
            <a href="/impressum" target="_blank" rel="noopener" className="hover:text-petrol-700 hover:underline">Impressum</a>
            <a href="/datenschutz" target="_blank" rel="noopener" className="hover:text-petrol-700 hover:underline">Datenschutz</a>
            <a href="/agb" target="_blank" rel="noopener" className="hover:text-petrol-700 hover:underline">AGB</a>
            <span className="text-gray-400">Anbieter: Fröhlich Dienste</span>
          </div>
        </CardBody>
      </Card>
    </div>
  );
}
