"use client";

/**
 * Cross-Link Atlas/Chat ↔ Readiness (Phase A).
 *
 * URL: ``/readiness/aspect/{qb_id}`` — wird aus der InlinePflichtCard im
 * Chat und aus dem PflichtDetail-Drawer als "Im Readiness ansehen"-Pill
 * angesprungen. ``qb_id`` kann ein Item-Code (``"5.2.1"``) oder ein QB-
 * Aspekt-Code (``"5.2"``) sein.
 *
 * Strategie:
 *   1. Aktives Assessment laden (``/api/readiness/active``). Fehlt es,
 *      eines anlegen (POST /api/readiness/assessments).
 *   2. Auf die Bestandsaufnahme-Seite umleiten, mit ``#qb-{QBn}``-Anker.
 *      Wir mappen ``5.2.1`` → ``QB5`` (erste Ziffer + "QB"-Praefix).
 *   3. Item-Code als ``?focus={code}``-Query mitnehmen, damit die
 *      Bestandsaufnahme spaeter das Item scrollen/hervorheben kann
 *      (optional — kein 404 wenn ignoriert).
 *
 * Fehlerfall: ohne Login redirected /api/readiness via 401 → Login-Page;
 * andere Fehler zeigen einen freundlichen Hinweis und Link zurueck zum
 * Readiness-Index.
 */

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { Spinner, Alert } from "@/components/ui";
import { apiFetch, ApiRequestError } from "@/lib/api";

interface ActiveAssessment {
  id: number;
  public_token?: string | null;
}

function qbKeyFromRef(ref: string): string {
  // "5.2.1" → "QB5"; "QB5.2" → "QB5"; "QB7" → "QB7".
  const cleaned = ref.toUpperCase().replace(/^QB/, "");
  const head = cleaned.split(".")[0];
  return `QB${head}`;
}

export default function ReadinessAspectRedirect() {
  const params = useParams();
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);

  const qbId = params.qb_id ? String(params.qb_id) : "";

  useEffect(() => {
    if (!qbId) return;
    let cancelled = false;

    async function go() {
      try {
        let assessment: ActiveAssessment;
        try {
          assessment = await apiFetch<ActiveAssessment>(
            "/api/readiness/active",
          );
        } catch (err) {
          // Noch keins → eines anlegen.
          if (err instanceof ApiRequestError && err.status === 404) {
            assessment = await apiFetch<ActiveAssessment>(
              "/api/readiness/assessments",
              { method: "POST", body: JSON.stringify({}) },
            );
          } else {
            throw err;
          }
        }
        if (cancelled) return;
        const qbKey = qbKeyFromRef(qbId);
        // Item-Code als Query mitgeben — Bestandsaufnahme kann ihn ignorieren.
        const ref = assessment.public_token || String(assessment.id);
        const target =
          `/readiness/${ref}/bestandsaufnahme`
          + `?focus=${encodeURIComponent(qbId)}`
          + `#qb-${qbKey}`;
        router.replace(target);
      } catch (err) {
        if (cancelled) return;
        if (err instanceof ApiRequestError) {
          setError(err.detail || "Readiness-Check konnte nicht geoeffnet werden.");
        } else {
          setError("Unerwarteter Fehler beim Oeffnen des Readiness-Checks.");
        }
      }
    }

    void go();
    return () => {
      cancelled = true;
    };
  }, [qbId, router]);

  if (error) {
    return (
      <div className="mx-auto max-w-xl px-4 py-12">
        <Alert tone="warning" title="Konnte nicht oeffnen">
          {error}
        </Alert>
        <p className="mt-4 text-sm">
          <a
            href="/readiness"
            className="font-semibold text-petrol-700 hover:underline"
          >
            ← Zurueck zur Readiness-Uebersicht
          </a>
        </p>
      </div>
    );
  }

  return (
    <div className="flex items-center justify-center h-64 text-petrol-600">
      <Spinner size={32} />
    </div>
  );
}
