"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import {
  clearPendingGoogleOnboard,
  consumePendingGoogleOnboard,
} from "@/lib/google-onboard-handoff";
import type { Pruefteil } from "@/lib/types";
import { Button, Input, Alert, BrandMark } from "@/components/ui";
import { AuthSplitLayout } from "@/components/auth/AuthSplitLayout";
import { GoogleButton } from "@/components/auth/GoogleButton";
import { cn } from "@/lib/cn";
import { TRACK_EVENTS, track } from "@/lib/track";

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
  const { onboard, onboardWithGoogle, loginWithGoogle } = useAuth();
  const router = useRouter();

  const [step, setStep] = useState<1 | 2>(1);

  // Google-Registrierung: Identität + ID-Token kommen entweder vom Login-Handoff
  // (?google=1, In-Memory-Modul) oder vom Google-Button auf Schritt 2. Im
  // Google-Modus entfällt das Passwort; die E-Mail ist fix (aus dem Token).
  // Das credential lebt NUR in React-State (in-memory) — kein Storage (Issue fe-sec).
  const [googleMode, setGoogleMode] = useState(false);
  const [googleCredential, setGoogleCredential] = useState<string | null>(null);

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

  // Handoff vom Login: dort hat sich der/die Nutzer:in via Google angemeldet,
  // hatte aber noch kein Konto → Identität + Token aus dem In-Memory-Handoff
  // übernehmen (Issue fe-sec; ersetzt das frühere sessionStorage-basierte Handoff).
  // consume() löscht den Handoff zugleich — das Token lebt danach nur noch im
  // React-State dieser Page und wird beim erfolgreichen Submit gelöscht.
  useEffect(() => {
    if (typeof window === "undefined") return;
    const params = new URLSearchParams(window.location.search);
    if (params.get("google") !== "1") return;
    const handoff = consumePendingGoogleOnboard();
    if (!handoff) return;
    setGoogleMode(true);
    setGoogleCredential(handoff.credential);
    setEmail(handoff.email);
    setFirstName(handoff.first_name);
    setLastName(handoff.last_name);
  }, []);

  function enterGoogleMode(credential: string, identity: { email: string; first_name: string; last_name: string }) {
    setGoogleMode(true);
    setGoogleCredential(credential);
    setEmail(identity.email);
    setFirstName(identity.first_name);
    setLastName(identity.last_name);
    setError(null);
  }

  // Google-Button auf Schritt 2: holt über /auth/google die verifizierte Identität.
  // Existiert bereits ein Konto → direkt eingeloggt (zum Dashboard); sonst → in den
  // Google-Modus wechseln und mit den Org-Daten registrieren.
  async function handleGoogleSignup(credential: string) {
    setError(null);
    try {
      const identity = await loginWithGoogle(credential);
      if (identity) {
        enterGoogleMode(credential, identity);
      } else {
        router.replace("/dashboard");
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Google-Anmeldung fehlgeschlagen.");
    }
  }

  function handleNextStep(e: React.FormEvent) {
    e.preventDefault();
    // Funnel-Start: Schritt 1 -> 2 ist die echte Intent-Bestaetigung
    // (Pruefteil gewaehlt). Vor diesem Klick ist die Seite nur ein "Landing".
    track(TRACK_EVENTS.ONBOARDING_START, { pruefteil });
    setStep(2);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (googleMode && googleCredential) {
        await onboardWithGoogle({
          credential: googleCredential,
          org_name: orgName,
          pruefteil,
          phone: phone || null,
          ik_number: ikNumber.trim() || null,
          street: street.trim() || null,
          postal_code: postalCode.trim() || null,
          city: city.trim() || null,
          agb_accepted: agbAccepted,
          avv_accepted: avvAccepted,
        });
        // Token nach erfolgreichem Onboarding sofort aus dem In-Memory-State
        // löschen — keine Spuren in DevTools/Storage, kein Re-Use möglich.
        setGoogleCredential(null);
        clearPendingGoogleOnboard();
      } else {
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
          agb_accepted: agbAccepted,
          avv_accepted: avvAccepted,
        });
      }
      // Funnel-Endstufe: erfolgreicher Account-Anlage. Wir feuern HIER und
      // nicht im AuthContext, damit auch der signup-Pfad (vs. Login) klar
      // getrennt im Plausible-Dashboard erscheint.
      track(TRACK_EVENTS.SIGNUP_COMPLETED, {
        method: googleMode ? "google" : "email",
        pruefteil,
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
    <AuthSplitLayout
      headline="Jetzt starten."
      subline="In wenigen Minuten zu Ihrem Konto — 14 Tage kostenlos, ohne Kreditkarte. Ihr Bearbeitungsstand wächst mit jedem Schritt."
      plantProgress={25}
      maxWidthClass="max-w-[520px]"
    >
      <div>
          {/* Marke */}
          <div className="mb-6 flex flex-col items-center text-center">
            <BrandMark size={44} title="QM-Cockpit" className="mb-2" />
            <h1 className="text-2xl font-bold text-petrol-700">
              QM-<span className="text-cta">Cockpit</span>
            </h1>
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
              {googleMode ? (
                <div className="flex items-center gap-2 rounded-lg bg-petrol-50 border border-petrol-100 px-3 py-2.5 text-sm text-petrol-800">
                  <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
                    <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.27-4.74 3.27-8.1z"/>
                    <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.99.66-2.26 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84A11 11 0 0 0 12 23z"/>
                    <path fill="#FBBC05" d="M5.84 14.1a6.6 6.6 0 0 1 0-4.2V7.06H2.18a11 11 0 0 0 0 9.88l3.66-2.84z"/>
                    <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06L5.84 9.9C6.71 7.31 9.14 5.38 12 5.38z"/>
                  </svg>
                  Mit Google angemeldet als <strong>{email}</strong>
                </div>
              ) : (
                <GoogleButton
                  text="signup_with"
                  onCredential={handleGoogleSignup}
                  onError={(m) => setError(m)}
                />
              )}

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
                hint={googleMode ? "über Ihr Google-Konto bestätigt" : undefined}
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                readOnly={googleMode}
                autoComplete="email"
                placeholder="ihre@email.de"
              />

              {!googleMode && (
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
              )}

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
                  {loading ? "Wird registriert …" : googleMode ? "Mit Google registrieren" : "Konto erstellen"}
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
      </div>
    </AuthSplitLayout>
  );
}
