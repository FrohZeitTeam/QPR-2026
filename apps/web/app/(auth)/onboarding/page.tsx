"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import type { Pruefteil } from "@/lib/types";
import { Card, CardBody, Button, Input, Alert, BrandMark } from "@/components/ui";
import { cn } from "@/lib/cn";

const PRUEFTEIL_OPTIONS: {
  value: Pruefteil;
  title: string;
  description: string;
}[] = [
  {
    value: "1a",
    title: "Teil 1a — Ambulanter Pflegedienst",
    description:
      "Ambulante Pflege nach SGB V/XI (Grund- und Behandlungspflege). Für die meisten ambulanten Pflegedienste.",
  },
  {
    value: "1b",
    title: "Teil 1b — Ambulanter Betreuungsdienst",
    description:
      "Ambulanter Betreuungsdienst nach § 36 SGB XI (Alltagsbegleitung/Betreuung ohne körperbezogene Pflegemaßnahmen).",
  },
];

export default function OnboardingPage() {
  const { onboard } = useAuth();
  const router = useRouter();

  const [step, setStep] = useState<1 | 2>(1);

  // Step 1: Org
  const [orgName, setOrgName] = useState("");
  const [ikNumber, setIkNumber] = useState("");
  const [street, setStreet] = useState("");
  const [postalCode, setPostalCode] = useState("");
  const [city, setCity] = useState("");
  const [pruefteil, setPruefteil] = useState<Pruefteil>("1a");

  // Step 2: User
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [phone, setPhone] = useState("");

  // Rechtliche Zustimmung (#54): AGB/Datenschutz + AVV als Checkbox beim Registrieren
  const [agbAccepted, setAgbAccepted] = useState(false);
  const [avvAccepted, setAvvAccepted] = useState(false);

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
        ik_number: ikNumber.trim() || null,
        street: street.trim() || null,
        postal_code: postalCode.trim() || null,
        city: city.trim() || null,
      });
      // Multi-Intent von der Marketing-Seite (?plan=multi) durchreichen → Konto/Billing
      // hebt den Multi-Zugang hervor; Einzel-/kein Plan → wie bisher zum Dashboard.
      const plan = new URLSearchParams(window.location.search).get("plan");
      router.replace(plan === "multi" ? "/konto?plan=multi" : "/dashboard");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Registrierung fehlgeschlagen.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="w-full max-w-lg">
      <Card className="shadow-xl">
        <CardBody className="p-8">
          {/* Marke */}
          <div className="mb-6 flex flex-col items-center text-center">
            <BrandMark size={44} title="QPR-2026" className="mb-2" />
            <h1 className="text-2xl font-bold text-petrol-700">QPR-2026</h1>
            <p className="text-gray-500 text-sm mt-1">Pflege- oder Betreuungsdienst registrieren</p>
            <p className="text-gray-400 text-xs mt-1">von Fröhlich Dienste</p>
          </div>

          {/* Schritt-Anzeige */}
          <div className="flex items-center gap-2 mb-8">
            {[1, 2].map((s) => (
              <div key={s} className="flex items-center gap-2 flex-1">
                <div
                  className={cn(
                    "w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0 transition-colors",
                    s <= step ? "bg-cta text-white" : "bg-gray-200 text-gray-500"
                  )}
                >
                  {s}
                </div>
                <span
                  className={cn(
                    "text-xs font-medium",
                    s <= step ? "text-petrol-700" : "text-gray-400"
                  )}
                >
                  {s === 1 ? "Organisation" : "Ihr Konto"}
                </span>
                {s < 2 && <div className="flex-1 h-px bg-gray-200 mx-2" />}
              </div>
            ))}
          </div>

          {error && (
            <Alert tone="error" className="mb-5">
              {error}
            </Alert>
          )}

          {/* Schritt 1: Organisation */}
          {step === 1 && (
            <form onSubmit={handleNextStep} className="space-y-5">
              <Input
                label="Name des Dienstes"
                type="text"
                value={orgName}
                onChange={(e) => setOrgName(e.target.value)}
                required
                maxLength={200}
                placeholder="z. B. Pflegedienst Müller GmbH / Betreuungsdienst Sonnenschein"
              />

              <Input
                label="IK-Nummer"
                hint="optional – erscheint auf Ihren Dokumenten und der Prüfungsmappe"
                type="text"
                value={ikNumber}
                onChange={(e) => setIkNumber(e.target.value)}
                maxLength={20}
                inputMode="numeric"
                placeholder="z. B. 461234567"
              />

              <Input
                label="Straße & Hausnummer"
                hint="optional – erscheint auf dem Deckblatt der Prüfungsmappe"
                type="text"
                value={street}
                onChange={(e) => setStreet(e.target.value)}
                maxLength={255}
                autoComplete="street-address"
                placeholder="z. B. Hauptstraße 12"
              />

              <div className="grid grid-cols-3 gap-4">
                <Input
                  label="PLZ"
                  type="text"
                  value={postalCode}
                  onChange={(e) => setPostalCode(e.target.value)}
                  maxLength={10}
                  inputMode="numeric"
                  autoComplete="postal-code"
                  placeholder="12345"
                />
                <div className="col-span-2">
                  <Input
                    label="Ort"
                    type="text"
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    maxLength={120}
                    autoComplete="address-level2"
                    placeholder="z. B. Musterstadt"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Prüfteil auswählen
                </label>
                <div className="space-y-3">
                  {PRUEFTEIL_OPTIONS.map((opt) => (
                    <label
                      key={opt.value}
                      className={cn(
                        "flex items-start gap-3 p-4 rounded-lg border-2 cursor-pointer transition-colors",
                        pruefteil === opt.value
                          ? "border-cta bg-petrol-50"
                          : "border-gray-200 hover:border-gray-300"
                      )}
                    >
                      <input
                        type="radio"
                        name="pruefteil"
                        value={opt.value}
                        checked={pruefteil === opt.value}
                        onChange={() => setPruefteil(opt.value)}
                        className="mt-0.5 accent-cta"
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

              <Button type="submit" fullWidth>
                Weiter
              </Button>
            </form>
          )}

          {/* Schritt 2: Konto */}
          {step === 2 && (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <Input
                  label="Vorname"
                  type="text"
                  value={firstName}
                  onChange={(e) => setFirstName(e.target.value)}
                  required
                  maxLength={120}
                />
                <Input
                  label="Nachname"
                  type="text"
                  value={lastName}
                  onChange={(e) => setLastName(e.target.value)}
                  required
                  maxLength={120}
                />
              </div>

              <Input
                label="E-Mail-Adresse"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                autoComplete="email"
                placeholder="ihre@email.de"
              />

              <Input
                label="Passwort"
                hint="mind. 10 Zeichen"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                minLength={10}
                maxLength={128}
                autoComplete="new-password"
              />

              <Input
                label="Telefon"
                hint="optional"
                type="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                maxLength={32}
                placeholder="+49 …"
              />

              {/* Transparenz: Preis/Laufzeit (DSGVO Art. 13, R2-5) */}
              <div className="rounded-lg bg-petrol-50 border border-petrol-100 px-3 py-2.5 text-xs text-petrol-800 leading-relaxed">
                <span className="font-semibold">14 Tage kostenlos testen</span> — voller
                Funktionsumfang, ohne Kreditkarte. Danach 80 € / Monat (netto), Mindestlaufzeit
                24 Monate.
              </div>

              {/* AGB-Zustimmung per Checkbox (#54) */}
              <label className="flex items-start gap-3 cursor-pointer group">
                <input
                  type="checkbox"
                  required
                  checked={agbAccepted}
                  onChange={(e) => setAgbAccepted(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-gray-300 text-cta focus:ring-cta shrink-0"
                  aria-required="true"
                />
                <span className="text-sm text-gray-700 leading-snug">
                  Ich habe die{" "}
                  <a href="/agb" target="_blank" rel="noopener" className="text-petrol-700 underline hover:text-petrol-900">
                    AGB
                  </a>{" "}
                  und die{" "}
                  <a href="/datenschutz" target="_blank" rel="noopener" className="text-petrol-700 underline hover:text-petrol-900">
                    Datenschutzerklärung
                  </a>{" "}
                  gelesen und stimme diesen zu.{" "}
                  <span className="text-red-500">*</span>
                </span>
              </label>

              {/* AVV-Zustimmung per Checkbox (Art. 28 DSGVO) — ersetzt das frühere Banner/Gate */}
              <label className="flex items-start gap-3 cursor-pointer group">
                <input
                  type="checkbox"
                  required
                  checked={avvAccepted}
                  onChange={(e) => setAvvAccepted(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-gray-300 text-cta focus:ring-cta shrink-0"
                  aria-required="true"
                />
                <span className="text-sm text-gray-700 leading-snug">
                  Ich schließe die{" "}
                  <a href="/avv" target="_blank" rel="noopener" className="text-petrol-700 underline hover:text-petrol-900">
                    Auftragsverarbeitungs-Vereinbarung (AVV)
                  </a>{" "}
                  nach Art. 28 DSGVO ab — Voraussetzung für die Verarbeitung echter
                  Pflegebedürftigendaten. <span className="text-red-500">*</span>
                </span>
              </label>
              <p className="text-xs text-gray-400 leading-relaxed">
                Alle Vereinbarungen können Sie später jederzeit unter{" "}
                <span className="font-medium">Konto → Recht &amp; Daten</span> einsehen und herunterladen.
              </p>

              <div className="flex gap-3 pt-2">
                <Button
                  type="button"
                  variant="secondary"
                  fullWidth
                  onClick={() => setStep(1)}
                >
                  Zurück
                </Button>
                <Button type="submit" fullWidth loading={loading} disabled={!agbAccepted || !avvAccepted}>
                  {loading ? "Wird registriert …" : "Konto erstellen"}
                </Button>
              </div>
            </form>
          )}

          <p className="mt-6 text-center text-sm text-gray-500">
            Bereits registriert?{" "}
            <Link href="/login" className="text-petrol-700 hover:underline font-medium">
              Anmelden
            </Link>
          </p>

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
