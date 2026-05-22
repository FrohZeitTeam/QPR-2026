"use client";

import { useState } from "react";
import { apiFetch } from "@/lib/api";
import { Alert } from "@/components/ui";

/** Umschalter für Lifecycle-/Hinweis-E-Mails (Onboarding-Tipps, Trial-Erinnerungen). */
export function EmailPrefsToggle({ initialOptOut }: { initialOptOut: boolean }) {
  const [optOut, setOptOut] = useState(initialOptOut);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function toggle(next: boolean) {
    setSaving(true);
    setError(null);
    const prev = optOut;
    setOptOut(next);
    try {
      await apiFetch("/api/email/preferences", {
        method: "POST",
        body: JSON.stringify({ lifecycle_opt_out: next }),
      });
    } catch {
      setOptOut(prev);
      setError("Konnte nicht gespeichert werden.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-3">
      <label className="flex items-start gap-3 cursor-pointer">
        <input
          type="checkbox"
          className="mt-1 h-4 w-4 rounded border-gray-300 text-cta focus-visible:ring-2 focus-visible:ring-cta"
          checked={!optOut}
          disabled={saving}
          onChange={(e) => toggle(!e.target.checked)}
        />
        <span className="text-sm text-gray-700">
          Hinweis-E-Mails erhalten
          <span className="block text-xs text-gray-500">
            Onboarding-Tipps und Erinnerungen (z. B. wenn Ihr Testzeitraum endet).
            Wichtige Konto-E-Mails wie Passwort-Reset erhalten Sie unabhängig davon.
          </span>
        </span>
      </label>
      {error && <Alert tone="error">{error}</Alert>}
    </div>
  );
}
