"use client";

import { useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { CareCase, CaseCreateRequest } from "@/lib/types";
import { Alert, Button, Card, controlClass } from "@/components/ui";
import {
  HKP_OPTIONS,
  KOGNITION_OPTIONS,
  MOBILITAET_OPTIONS,
} from "./constants";

interface CaseFormProps {
  onCreated: (created: CareCase) => void;
  onCancel: () => void;
}

export function CaseForm({ onCreated, onCancel }: CaseFormProps) {
  const [personRef, setPersonRef] = useState("");
  const [mobilitaet, setMobilitaet] = useState("");
  const [kognition, setKognition] = useState("");
  const [hkp, setHkp] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      const body: CaseCreateRequest = {
        person_ref: personRef.trim(),
        mobilitaet: (mobilitaet || null) as CaseCreateRequest["mobilitaet"],
        kognition: (kognition || null) as CaseCreateRequest["kognition"],
        hkp_aufwand: (hkp || null) as CaseCreateRequest["hkp_aufwand"],
      };
      const created = await apiFetch<CareCase>("/api/cases", {
        method: "POST",
        body: JSON.stringify(body),
      });
      onCreated(created);
    } catch (err) {
      setError(
        err instanceof ApiRequestError
          ? err.detail
          : "Fehler beim Anlegen des Falls.",
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card className="p-5">
      <form onSubmit={handleSubmit} className="space-y-4">
        <Alert tone="warning" title="Pseudonym-Wächter">
          Bitte ausschließlich ein Pseudonym eingeben (z. B. „Person 3“). Keine
          Namen, Geburtsdaten oder anderen Klardaten.
        </Alert>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Pseudonym der versorgten Person
          </label>
          <input
            value={personRef}
            onChange={(e) => setPersonRef(e.target.value)}
            placeholder="z. B. Person 3"
            required
            maxLength={40}
            className={controlClass}
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Mobilität
            </label>
            <select
              value={mobilitaet}
              onChange={(e) => setMobilitaet(e.target.value)}
              className={controlClass}
            >
              <option value="">– keine Angabe –</option>
              {MOBILITAET_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Kognition
            </label>
            <select
              value={kognition}
              onChange={(e) => setKognition(e.target.value)}
              className={controlClass}
            >
              <option value="">– keine Angabe –</option>
              {KOGNITION_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              HKP-Aufwand
            </label>
            <select
              value={hkp}
              onChange={(e) => setHkp(e.target.value)}
              className={controlClass}
            >
              <option value="">– keine Angabe –</option>
              {HKP_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        {error && <Alert tone="error">{error}</Alert>}

        <div className="flex gap-3">
          <Button type="submit" disabled={saving || !personRef.trim()}>
            {saving ? "Wird angelegt …" : "Fall anlegen"}
          </Button>
          <Button type="button" variant="secondary" onClick={onCancel}>
            Abbrechen
          </Button>
        </div>
      </form>
    </Card>
  );
}
