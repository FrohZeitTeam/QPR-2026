"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Button, Input, Alert } from "@/components/ui";
import { AuthSplitLayout } from "@/components/auth/AuthSplitLayout";

// Reine Frontend-Bewertung der Passwort-Stärke (keine API, keine Logikänderung).
// Anforderungen entsprechen dem Mockup reset-password.html.
function evalPasswordStrength(pw: string) {
  const reqs = {
    length: pw.length >= 10,
    case: /[a-zäöü]/.test(pw) && /[A-ZÄÖÜ]/.test(pw),
    digit: /\d/.test(pw),
    special: /[^A-Za-z0-9]/.test(pw),
  };
  const score = (reqs.length ? 1 : 0) + (reqs.case ? 1 : 0) + (reqs.digit ? 1 : 0) + (reqs.special ? 1 : 0);
  const LABELS = ["Sehr schwach", "Schwach", "Mittel", "Gut", "Stark — gut gewählt"];
  return { reqs, score, label: LABELS[score] };
}

// Farb-Tokens je Stärke-Stufe (ampel-* gemäß Design-System).
const STRENGTH_BAR = ["bg-ampel-rot", "bg-ampel-orange", "bg-ampel-gelb", "bg-ampel-gruen"];
const STRENGTH_TEXT = [
  "text-ampel-rot",
  "text-ampel-orange",
  "text-ampel-gelb",
  "text-ampel-gruen",
  "text-ampel-gruen",
];

export default function ResetPasswordPage() {
  const router = useRouter();

  const [token, setToken] = useState("");
  const [tokenFromUrl, setTokenFromUrl] = useState(false);
  const [newPassword, setNewPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  // Token aus dem E-Mail-Link (?token=…) übernehmen und Feld ausblenden.
  useEffect(() => {
    const t = new URLSearchParams(window.location.search).get("token");
    if (t) {
      setToken(t.trim());
      setTokenFromUrl(true);
    }
  }, []);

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

  const strength = evalPasswordStrength(newPassword);

  return (
    <AuthSplitLayout
      headline="Fast geschafft."
      subline="Vergeben Sie ein neues Passwort — danach geht es direkt weiter mit Ihrer Vorbereitung."
    >
      <div className="mb-7 text-center">
        <h1 className="text-2xl font-extrabold tracking-tight text-petrol-700">
          QPR<span className="text-cta">-2026</span>
        </h1>
        <p className="mt-1 text-sm text-gray-500">Qualitätsprüfungs-Vorbereitung</p>
      </div>

      <h2 className="mb-2 text-lg font-bold text-gray-700">Neues Passwort setzen</h2>

      {!success ? (
        <>
          <p className="mb-6 text-sm text-gray-500">
            {tokenFromUrl
              ? "Vergeben Sie jetzt Ihr neues Passwort."
              : "Geben Sie den Token aus Ihrer E-Mail sowie Ihr neues Passwort ein."}
          </p>

          {error && (
            <Alert tone="error" className="mb-5">
              {error}
            </Alert>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            {!tokenFromUrl && (
              <Input
                id="token"
                label="Reset-Token"
                type="text"
                autoComplete="off"
                value={token}
                onChange={(e) => setToken(e.target.value.trim())}
                required
                className="font-mono"
                placeholder="Aus der Reset-E-Mail"
                hint="Öffnen Sie den Link aus der E-Mail, dann wird der Token automatisch eingetragen."
              />
            )}

            <Input
              id="new-password"
              label="Neues Passwort"
              hint="mind. 10 Zeichen"
              type="password"
              autoComplete="new-password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              required
              minLength={10}
              placeholder="Mindestens 10 Zeichen"
            />

            {/* Passwort-Stärke-Meter (4 Balken) + Live-Anforderungen — reine
                Frontend-Berechnung aus dem Passwort-State (Design-Refresh #124). */}
            {newPassword.length > 0 && (
              <div className="-mt-2" aria-live="polite">
                <div className="mb-1.5 flex gap-1.5">
                  {[0, 1, 2, 3].map((i) => (
                    <span
                      key={i}
                      className={`h-1.5 flex-1 rounded-full ${
                        i < strength.score ? STRENGTH_BAR[strength.score - 1] : "bg-gray-200"
                      }`}
                    />
                  ))}
                </div>
                <p className={`text-xs font-semibold ${STRENGTH_TEXT[strength.score]}`}>
                  {strength.label}
                </p>
                <div className="mt-1.5 flex flex-wrap gap-x-3 gap-y-1 text-xs text-gray-500">
                  <span className={strength.reqs.length ? "font-semibold text-ampel-gruen" : ""}>
                    {strength.reqs.length ? "✓" : "○"} mind. 10 Zeichen
                  </span>
                  <span className={strength.reqs.case ? "font-semibold text-ampel-gruen" : ""}>
                    {strength.reqs.case ? "✓" : "○"} Groß-/Kleinbuchstaben
                  </span>
                  <span className={strength.reqs.digit ? "font-semibold text-ampel-gruen" : ""}>
                    {strength.reqs.digit ? "✓" : "○"} Ziffer
                  </span>
                  <span className={strength.reqs.special ? "font-semibold text-ampel-gruen" : ""}>
                    {strength.reqs.special ? "✓" : "○"} Sonderzeichen
                  </span>
                </div>
              </div>
            )}

            <Button type="submit" fullWidth loading={loading}>
              {loading ? "Wird gesetzt …" : "Passwort setzen"}
            </Button>
          </form>
        </>
      ) : (
        <Alert tone="success" title="Passwort erfolgreich gesetzt.">
          Sie werden in Kürze zur Anmeldung weitergeleitet …
        </Alert>
      )}

      <p className="mt-6 text-center text-sm text-gray-500">
        <Link href="/login" className="font-medium text-petrol-700 hover:underline">
          ← Zurück zur Anmeldung
        </Link>
      </p>
    </AuthSplitLayout>
  );
}
