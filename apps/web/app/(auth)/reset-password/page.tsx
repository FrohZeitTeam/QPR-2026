"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { apiFetch, ApiRequestError } from "@/lib/api";

export default function ResetPasswordPage() {
  const router = useRouter();

  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (newPassword.length < 10) {
      setError("Das neue Passwort muss mindestens 10 Zeichen haben.");
      return;
    }
    setError(null);
    setLoading(true);
    try {
      await apiFetch("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token, new_password: newPassword }),
      });
      setSuccess(true);
      // Nach 2 Sekunden zur Login-Seite weiterleiten
      setTimeout(() => {
        router.replace("/login");
      }, 2500);
    } catch (e) {
      let msg = "Passwort-Reset fehlgeschlagen.";
      if (e instanceof ApiRequestError) {
        if (e.status === 400 || e.status === 422) {
          msg = "Der Token ist ungültig oder abgelaufen. Bitte fordern Sie einen neuen Link an.";
        } else {
          msg = e.detail;
        }
      } else if (e instanceof Error) {
        msg = e.message;
      }
      setError(msg);
    } finally {
      setLoading(false);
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

        <h2 className="text-lg font-semibold text-gray-800 mb-2">Neues Passwort setzen</h2>

        {!success ? (
          <>
            <p className="text-sm text-gray-500 mb-6">
              Geben Sie den von Ihrem Administrator oder Support bereitgestellten Token sowie
              Ihr neues Passwort ein.
            </p>

            {error && (
              <div
                className="mb-4 bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-700"
                role="alert"
              >
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-5">
              <div>
                <label
                  htmlFor="token"
                  className="block text-sm font-medium text-gray-700 mb-1.5"
                >
                  Reset-Token
                </label>
                <input
                  id="token"
                  type="text"
                  autoComplete="off"
                  value={token}
                  onChange={(e) => setToken(e.target.value.trim())}
                  required
                  className="w-full border border-gray-300 rounded-lg px-3.5 py-2.5 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent transition"
                  placeholder="Von Administrator/Support bereitgestellt"
                />
                <p className="text-xs text-gray-400 mt-1">
                  Den Token erhalten Sie von Ihrem Administrator oder dem QPR-2026-Support —
                  kein automatischer Mailversand.
                </p>
              </div>

              <div>
                <label
                  htmlFor="new-password"
                  className="block text-sm font-medium text-gray-700 mb-1.5"
                >
                  Neues Passwort{" "}
                  <span className="font-normal text-gray-400 text-xs">(mind. 10 Zeichen)</span>
                </label>
                <input
                  id="new-password"
                  type="password"
                  autoComplete="new-password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  required
                  minLength={10}
                  className="w-full border border-gray-300 rounded-lg px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent transition"
                  placeholder="Mindestens 10 Zeichen"
                />
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full bg-[#2E86C1] hover:bg-[#236898] text-white font-semibold py-2.5 px-4 rounded-lg text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? "Wird gesetzt …" : "Passwort setzen"}
              </button>
            </form>
          </>
        ) : (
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
              <span className="font-semibold">Passwort erfolgreich gesetzt.</span>{" "}
              Sie werden in Kürze zur Anmeldung weitergeleitet …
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
