"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import type { Pruefteil } from "@/lib/types";

const PRUEFTEIL_OPTIONS: {
  value: Pruefteil;
  title: string;
  description: string;
}[] = [
  {
    value: "1a",
    title: "Prüfteil 1a",
    description:
      "Einbeziehung von Bewohnern/Pflegebedürftigen: Befragung und Beobachtung bei der Pflege (Standard, für die meisten ambulanten Dienste).",
  },
  {
    value: "1b",
    title: "Prüfteil 1b",
    description:
      "Nur Aktenbegutachtung ohne direkte Befragung (z. B. bei ausschließlich nachtbetreuenden Diensten oder auf Antrag).",
  },
];

export default function OnboardingPage() {
  const { onboard } = useAuth();
  const router = useRouter();

  const [step, setStep] = useState<1 | 2>(1);

  // Step 1: Org
  const [orgName, setOrgName] = useState("");
  const [pruefteil, setPruefteil] = useState<Pruefteil>("1a");

  // Step 2: User
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [phone, setPhone] = useState("");

  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function handleNextStep(e: React.FormEvent) {
    e.preventDefault();
    setStep(2);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await onboard({
        org_name: orgName,
        pruefteil,
        email,
        password,
        first_name: firstName,
        last_name: lastName,
        phone: phone || null,
      });
      router.replace("/dashboard");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Registrierung fehlgeschlagen.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="w-full max-w-lg">
      <div className="bg-white rounded-2xl shadow-xl p-8">
        {/* Header */}
        <div className="mb-6 text-center">
          <h1 className="text-2xl font-bold text-[#1A5276]">QPR-2026</h1>
          <p className="text-gray-500 text-sm mt-1">Neuen Pflegedienst registrieren</p>
        </div>

        {/* Step indicator */}
        <div className="flex items-center gap-2 mb-8">
          {[1, 2].map((s) => (
            <div key={s} className="flex items-center gap-2 flex-1">
              <div
                className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0 transition-colors ${
                  s <= step
                    ? "bg-[#2E86C1] text-white"
                    : "bg-gray-200 text-gray-500"
                }`}
              >
                {s}
              </div>
              <span
                className={`text-xs font-medium ${
                  s <= step ? "text-[#1A5276]" : "text-gray-400"
                }`}
              >
                {s === 1 ? "Organisation" : "Ihr Konto"}
              </span>
              {s < 2 && <div className="flex-1 h-px bg-gray-200 mx-2" />}
            </div>
          ))}
        </div>

        {error && (
          <div className="mb-4 bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {/* Step 1: Org */}
        {step === 1 && (
          <form onSubmit={handleNextStep} className="space-y-5">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">
                Name des Pflegedienstes
              </label>
              <input
                type="text"
                value={orgName}
                onChange={(e) => setOrgName(e.target.value)}
                required
                maxLength={200}
                className="w-full border border-gray-300 rounded-lg px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
                placeholder="z. B. Pflegedienst Müller GmbH"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Prüfteil auswählen
              </label>
              <div className="space-y-3">
                {PRUEFTEIL_OPTIONS.map((opt) => (
                  <label
                    key={opt.value}
                    className={`flex items-start gap-3 p-4 rounded-lg border-2 cursor-pointer transition-colors ${
                      pruefteil === opt.value
                        ? "border-[#2E86C1] bg-[#eaf0f6]"
                        : "border-gray-200 hover:border-gray-300"
                    }`}
                  >
                    <input
                      type="radio"
                      name="pruefteil"
                      value={opt.value}
                      checked={pruefteil === opt.value}
                      onChange={() => setPruefteil(opt.value)}
                      className="mt-0.5 accent-[#2E86C1]"
                    />
                    <div>
                      <p className="font-medium text-sm text-gray-800">{opt.title}</p>
                      <p className="text-xs text-gray-500 mt-0.5 leading-relaxed">
                        {opt.description}
                      </p>
                    </div>
                  </label>
                ))}
              </div>
            </div>

            <button
              type="submit"
              className="w-full bg-[#2E86C1] hover:bg-[#236898] text-white font-semibold py-2.5 px-4 rounded-lg text-sm transition-colors"
            >
              Weiter
            </button>
          </form>
        )}

        {/* Step 2: User */}
        {step === 2 && (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">
                  Vorname
                </label>
                <input
                  type="text"
                  value={firstName}
                  onChange={(e) => setFirstName(e.target.value)}
                  required
                  maxLength={120}
                  className="w-full border border-gray-300 rounded-lg px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">
                  Nachname
                </label>
                <input
                  type="text"
                  value={lastName}
                  onChange={(e) => setLastName(e.target.value)}
                  required
                  maxLength={120}
                  className="w-full border border-gray-300 rounded-lg px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">
                E-Mail-Adresse
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                autoComplete="email"
                className="w-full border border-gray-300 rounded-lg px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
                placeholder="ihre@email.de"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">
                Passwort{" "}
                <span className="text-gray-400 font-normal">(mind. 10 Zeichen)</span>
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                minLength={10}
                maxLength={128}
                autoComplete="new-password"
                className="w-full border border-gray-300 rounded-lg px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">
                Telefon{" "}
                <span className="text-gray-400 font-normal">(optional)</span>
              </label>
              <input
                type="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                maxLength={32}
                className="w-full border border-gray-300 rounded-lg px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
                placeholder="+49 …"
              />
            </div>

            <div className="flex gap-3 pt-2">
              <button
                type="button"
                onClick={() => setStep(1)}
                className="flex-1 bg-white border border-gray-300 text-gray-700 font-semibold py-2.5 px-4 rounded-lg text-sm hover:bg-gray-50 transition-colors"
              >
                Zurück
              </button>
              <button
                type="submit"
                disabled={loading}
                className="flex-1 bg-[#2E86C1] hover:bg-[#236898] text-white font-semibold py-2.5 px-4 rounded-lg text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? "Wird registriert …" : "Konto erstellen"}
              </button>
            </div>
          </form>
        )}

        <p className="mt-6 text-center text-sm text-gray-500">
          Bereits registriert?{" "}
          <Link href="/login" className="text-[#2E86C1] hover:underline font-medium">
            Anmelden
          </Link>
        </p>
      </div>
    </div>
  );
}
