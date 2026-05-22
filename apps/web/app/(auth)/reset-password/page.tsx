"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Card, CardBody, Button, Input, Alert } from "@/components/ui";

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

  return (
    <div className="w-full max-w-md">
      <Card className="shadow-xl">
        <CardBody className="p-8">
          {/* Marke */}
          <div className="mb-8 text-center">
            <h1 className="text-2xl font-bold text-petrol-700">QPR-2026</h1>
            <p className="text-gray-500 text-sm mt-1">Qualitätsprüfungs-Vorbereitung</p>
          </div>

          <h2 className="text-lg font-semibold text-gray-800 mb-2">Neues Passwort setzen</h2>

          {!success ? (
            <>
              <p className="text-sm text-gray-500 mb-6">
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
            <Link href="/login" className="text-petrol-700 hover:underline font-medium">
              ← Zurück zur Anmeldung
            </Link>
          </p>
        </CardBody>
      </Card>
    </div>
  );
}
