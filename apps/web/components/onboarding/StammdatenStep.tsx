"use client";

/**
 * StammdatenStep — Schritt 0 des Profil-Wizards (UI/UX-Plan §3, Pain P17).
 *
 * Anschrift und IK-Nummer wurden bisher nie abgefragt — das Mappe-Deckblatt
 * zeigte Platzhalter ("[bitte im Org-Profil eintragen]", ×12 in den
 * Persona-Runden). Dieser Schritt holt die vier Pflichtangaben vor den
 * 37 Atlas-Feldern ab, damit die erste Mappe ab Tag 1 vorzeigbar ist.
 *
 * Schreibt via PATCH /api/org (Inhaber-Recht). QMB sehen die Felder
 * read-only mit Hinweis — der Schritt ist für sie überspringbar.
 */

import { useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Alert, Input } from "@/components/ui";
import type { Org } from "@/lib/types";

interface StammdatenStepProps {
  /** Wird vom Wizard vor dem Weiter-Sprung aufgerufen. */
  onReady: (saveFn: () => Promise<boolean>) => void;
}

export function StammdatenStep({ onReady }: StammdatenStepProps) {
  const [org, setOrg] = useState<Org | null>(null);
  const [street, setStreet] = useState("");
  const [postalCode, setPostalCode] = useState("");
  const [city, setCity] = useState("");
  const [ik, setIk] = useState("");
  const [phone, setPhone] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [readOnly, setReadOnly] = useState(false);

  useEffect(() => {
    apiFetch<Org>("/api/org")
      .then((o) => {
        setOrg(o);
        setStreet(o.street ?? "");
        setPostalCode(o.postal_code ?? "");
        setCity(o.city ?? "");
        setIk(o.ik_number ?? "");
        setPhone((o as Org & { phone?: string | null }).phone ?? "");
      })
      .catch(() => setOrg(null));
  }, []);

  // Save-Funktion beim Wizard registrieren (wird bei "Weiter" ausgeführt).
  useEffect(() => {
    onReady(async () => {
      if (readOnly) return true;
      setError(null);
      const payload: Record<string, string> = {};
      if (street.trim()) payload.street = street.trim();
      if (postalCode.trim()) payload.postal_code = postalCode.trim();
      if (city.trim()) payload.city = city.trim();
      if (ik.trim()) payload.ik_number = ik.trim();
      if (phone.trim()) payload.phone = phone.trim();
      if (Object.keys(payload).length === 0) return true; // nichts geändert
      try {
        await apiFetch("/api/org", { method: "PATCH", body: JSON.stringify(payload) });
        return true;
      } catch (e) {
        if (e instanceof ApiRequestError && e.status === 403) {
          // QMB ohne Inhaber-Recht: nicht blockieren, nur erklären.
          setReadOnly(true);
          setError(
            "Stammdaten kann nur die Inhaberin / der Inhaber ändern — Sie können diesen Schritt überspringen.",
          );
          return true;
        }
        setError(
          e instanceof ApiRequestError ? e.detail : "Stammdaten konnten nicht gespeichert werden.",
        );
        return false;
      }
    });
  }, [onReady, street, postalCode, city, ik, phone, readOnly]);

  const fehltNoch = [
    !street.trim() && "Straße",
    !(postalCode.trim() && city.trim()) && "PLZ/Ort",
    !ik.trim() && "IK-Nummer",
  ].filter(Boolean) as string[];

  return (
    <div className="space-y-4">
      <p className="text-sm leading-relaxed text-gray-600">
        Diese Angaben erscheinen auf dem Deckblatt Ihrer Prüfungsmappe und in
        den Kopfzeilen aller erzeugten Dokumente — Prüfer:innen sehen sie als
        Erstes.
      </p>

      {error && <Alert tone={readOnly ? "info" : "error"}>{error}</Alert>}

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div className="sm:col-span-2">
          <Input
            label="Straße und Hausnummer"
            value={street}
            onChange={(e) => setStreet(e.target.value)}
            placeholder="z. B. Lindenstraße 12"
            disabled={readOnly}
          />
        </div>
        <Input
          label="PLZ"
          value={postalCode}
          onChange={(e) => setPostalCode(e.target.value)}
          placeholder="z. B. 50667"
          maxLength={10}
          disabled={readOnly}
        />
        <Input
          label="Ort"
          value={city}
          onChange={(e) => setCity(e.target.value)}
          placeholder="z. B. Köln"
          disabled={readOnly}
        />
        <Input
          label="IK-Nummer"
          hint="Institutionskennzeichen — steht auf Ihren Abrechnungen"
          value={ik}
          onChange={(e) => setIk(e.target.value)}
          placeholder="z. B. 460 123 456"
          maxLength={20}
          disabled={readOnly}
        />
        <Input
          label="Telefon"
          hint="optional"
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
          placeholder="z. B. 0221 123456"
          disabled={readOnly}
        />
      </div>

      {org && fehltNoch.length > 0 && !readOnly && (
        <p className="text-xs text-gray-500">
          Noch offen: {fehltNoch.join(", ")} — Sie können auch später im{" "}
          <span className="font-medium">Konto</span> ergänzen.
        </p>
      )}
    </div>
  );
}
