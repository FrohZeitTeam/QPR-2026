"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { setPendingGoogleOnboard } from "@/lib/google-onboard-handoff";
import { Button, Input, Alert } from "@/components/ui";
import { AuthSplitLayout } from "@/components/auth/AuthSplitLayout";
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
        // Issue fe-sec: credential NICHT mehr in sessionStorage ablegen, sondern
        // nur in-memory (Modul-Scope) für die folgende Client-Navigation halten.
        setPendingGoogleOnboard({ credential, ...needsOnboarding });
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
    <AuthSplitLayout
      headline="Willkommen zurück."
      subline="Ihre Vorbereitung auf die MD-Qualitätsprüfung wartet — Schritt für Schritt, in Ihrem Tempo."
    >
      <div className="mb-7 text-center">
        <h1 className="text-2xl font-extrabold tracking-tight text-petrol-700">
          QM-<span className="text-cta">Cockpit</span>
        </h1>
        <p className="mt-1 text-sm text-gray-500">Qualitätsprüfungs-Vorbereitung</p>
      </div>

      <h2 className="mb-5 text-lg font-bold text-gray-700">Anmelden</h2>

      {error && (
        <Alert tone="error" className="mb-5">
          {error}
        </Alert>
      )}

      <GoogleButton
        text="signin_with"
        onCredential={handleGoogle}
        onError={(m) => setError(m)}
        dividerPosition="bottom"
        dividerLabel="oder mit E-Mail"
      />

      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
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

      <div className="mt-6 flex flex-col items-center gap-2 text-sm text-gray-500">
        <Link href="/forgot-password" className="text-petrol-700 hover:underline">
          Passwort vergessen?
        </Link>
        <span>
          Noch kein Konto?{" "}
          <Link href="/onboarding" className="font-medium text-petrol-700 hover:underline">
            Jetzt registrieren
          </Link>
        </span>
      </div>

      <div className="mt-4 flex flex-wrap justify-center gap-x-4 gap-y-1 border-t border-gray-100 pt-4 text-xs text-gray-500">
        <a href="/impressum" target="_blank" rel="noopener" className="hover:text-petrol-700 hover:underline">Impressum</a>
        <a href="/datenschutz" target="_blank" rel="noopener" className="hover:text-petrol-700 hover:underline">Datenschutz</a>
        <a href="/agb" target="_blank" rel="noopener" className="hover:text-petrol-700 hover:underline">AGB</a>
        <span className="text-gray-400">Anbieter: Fröhlich Dienste</span>
      </div>
    </AuthSplitLayout>
  );
}
