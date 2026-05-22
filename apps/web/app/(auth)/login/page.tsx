"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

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
      {/* Card */}
      <div className="bg-white rounded-2xl shadow-xl p-8">
        {/* Header */}
        <div className="mb-8 text-center">
          <h1 className="text-2xl font-bold text-[#1A5276]">QPR-2026</h1>
          <p className="text-gray-500 text-sm mt-1">Qualitätsprüfungs-Vorbereitung</p>
        </div>

        <h2 className="text-lg font-semibold text-gray-800 mb-6">Anmelden</h2>

        {error && (
          <div className="mb-4 bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label
              htmlFor="email"
              className="block text-sm font-medium text-gray-700 mb-1.5"
            >
              E-Mail-Adresse
            </label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-full border border-gray-300 rounded-lg px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent transition"
              placeholder="ihre@email.de"
            />
          </div>

          <div>
            <label
              htmlFor="password"
              className="block text-sm font-medium text-gray-700 mb-1.5"
            >
              Passwort
            </label>
            <input
              id="password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="w-full border border-gray-300 rounded-lg px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent transition"
              placeholder="Ihr Passwort"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-[#2E86C1] hover:bg-[#236898] text-white font-semibold py-2.5 px-4 rounded-lg text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? "Wird angemeldet …" : "Anmelden"}
          </button>
        </form>

        <div className="mt-5 flex flex-col items-center gap-2 text-sm text-gray-500">
          <Link
            href="/forgot-password"
            className="text-[#2E86C1] hover:underline"
          >
            Passwort vergessen?
          </Link>
          <span>
            Noch kein Konto?{" "}
            <Link
              href="/onboarding"
              className="text-[#2E86C1] hover:underline font-medium"
            >
              Jetzt registrieren
            </Link>
          </span>
        </div>
      </div>
    </div>
  );
}
