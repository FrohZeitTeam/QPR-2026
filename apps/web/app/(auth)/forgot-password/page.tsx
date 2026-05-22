"use client";

import { useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";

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
      <div className="bg-white rounded-2xl shadow-xl p-8">
        {/* Header */}
        <div className="mb-8 text-center">
          <h1 className="text-2xl font-bold text-[#1A5276]">QPR-2026</h1>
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

              <button
                type="submit"
                disabled={loading}
                className="w-full bg-[#2E86C1] hover:bg-[#236898] text-white font-semibold py-2.5 px-4 rounded-lg text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? "Wird verarbeitet …" : "Link anfordern"}
              </button>
            </form>
          </>
        ) : (
          <div className="space-y-4">
            <div
              className="flex items-start gap-3 rounded-lg border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-800"
              role="status"
            >
              <svg
                aria-hidden="true"
                className="mt-0.5 h-5 w-5 shrink-0 text-green-500"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
              >
                <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
              </svg>
              <p>
                <span className="font-semibold">Anfrage eingegangen.</span>{" "}
                Falls ein Konto mit dieser E-Mail-Adresse existiert, wurde ein
                Zurücksetzen-Link erzeugt. Der Link wird Ihnen durch Ihren Administrator
                oder den QPR-2026-Support bereitgestellt.
              </p>
            </div>
            <p className="text-xs text-gray-500">
              Hinweis: Aus Sicherheitsgründen wird diese Meldung auch dann angezeigt,
              wenn die E-Mail-Adresse nicht bekannt ist.
            </p>
          </div>
        )}

        <p className="mt-6 text-center text-sm text-gray-500">
          <Link
            href="/login"
            className="text-[#2E86C1] hover:underline font-medium"
          >
            ← Zurück zur Anmeldung
          </Link>
        </p>
      </div>
    </div>
  );
}
