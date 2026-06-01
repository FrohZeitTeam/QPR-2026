"use client";

/**
 * RefundRequestForm — 30-Tage-Geld-zurueck-Garantie (Issue #91).
 *
 * Self-Service-Antragsformular fuer Inhaber:innen im Konto-Bereich.
 * Laedt zunaechst den aktuellen Window-Status (GET /api/billing/refund-request)
 * — wenn die 30-Tage-Frist ablief oder bereits ein Antrag existiert, wird das
 * Formular durch eine passende Meldung ersetzt. Sonst kann der Inhaber einen
 * kurzen Grund eintippen und absenden (POST /api/billing/refund-request).
 *
 * Backend-Vertrag siehe `app/api/billing.py` (post_refund_request /
 * get_refund_request) und `app/services/refund.py`.
 */

import { useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Button } from "@/components/ui";

interface RefundRequestOut {
  id: number;
  status: string;
  created_at: string;
  reason: string;
}

interface RefundWindowOut {
  eligible: boolean;
  deadline: string | null;
  days_left: number;
  window_days: number;
  last_request: RefundRequestOut | null;
}

const STATUS_LABEL: Record<string, string> = {
  offen: "Offen — wird gepruft",
  bearbeitet: "In Bearbeitung",
  "stripe-erstattet": "Erstattet",
  abgelehnt: "Abgelehnt",
};

export function RefundRequestForm() {
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [window_, setWindow] = useState<RefundWindowOut | null>(null);
  const [reason, setReason] = useState("");

  async function reload() {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<RefundWindowOut>("/api/billing/refund-request");
      setWindow(data);
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Konnte den Garantie-Status nicht laden.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void reload();
  }, []);

  async function submit(ev: React.FormEvent) {
    ev.preventDefault();
    if (!reason.trim()) {
      setError("Bitte beschreibe kurz, warum du den Antrag stellst.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await apiFetch<RefundRequestOut>("/api/billing/refund-request", {
        method: "POST",
        body: JSON.stringify({ reason: reason.trim() }),
      });
      setReason("");
      await reload();
    } catch (e) {
      const msg =
        e instanceof ApiRequestError && e.status === 403 && e.detail
          ? String(e.detail)
          : e instanceof ApiRequestError && e.detail
            ? String(e.detail)
            : e instanceof Error
              ? e.message
              : "Antrag konnte nicht gesendet werden.";
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <section className="rounded-lg border border-neutral-200 bg-white p-4">
        <p className="text-sm text-neutral-600">Lade Garantie-Status …</p>
      </section>
    );
  }

  const last = window_?.last_request ?? null;
  const eligible = window_?.eligible ?? false;
  const daysLeft = window_?.days_left ?? 0;
  const windowDays = window_?.window_days ?? 30;

  return (
    <section className="rounded-lg border border-neutral-200 bg-white p-5">
      <header className="mb-3">
        <h3 className="text-base font-semibold text-neutral-900">
          30-Tage-Geld-zurueck-Garantie
        </h3>
        <p className="text-sm text-neutral-600">
          Wenn QPR-2026 in den ersten {windowDays} Tagen nicht haelt, was wir
          versprechen, erstatten wir den vollen Beitrag — ohne Diskussion.
        </p>
      </header>

      {last && (
        <div className="mb-4 rounded-md bg-neutral-50 p-3 text-sm">
          <p className="font-medium text-neutral-900">
            Status: {STATUS_LABEL[last.status] ?? last.status}
          </p>
          <p className="text-xs text-neutral-600">
            Eingereicht am {new Date(last.created_at).toLocaleDateString("de-DE")}.
          </p>
          {last.reason && (
            <p className="mt-1 text-xs text-neutral-700">
              Begruendung: {last.reason}
            </p>
          )}
        </div>
      )}

      {!last && eligible && (
        <>
          <p className="mb-3 text-xs text-neutral-600">
            Verbleibende Tage in der Garantie-Frist: <strong>{daysLeft}</strong>
          </p>
          <form onSubmit={submit} className="flex flex-col gap-3">
            <label className="flex flex-col gap-1 text-sm">
              <span className="font-medium text-neutral-800">
                Warum moechtest du den Antrag stellen?
              </span>
              <textarea
                className="rounded border border-neutral-300 p-2 text-sm"
                rows={4}
                maxLength={5000}
                placeholder="Kurze Begruendung (wir nutzen sie nur zur Verbesserung)"
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                disabled={submitting}
                required
              />
            </label>
            <div>
              <Button type="submit" variant="primary" size="md" loading={submitting}>
                {submitting ? "Wird gesendet …" : "Antrag absenden"}
              </Button>
            </div>
          </form>
        </>
      )}

      {!last && !eligible && (
        <p className="text-sm text-neutral-700">
          Die {windowDays}-Tage-Garantie ist fuer dein Konto nicht (mehr) aktiv.
          Bitte melde dich beim Support, wenn du Klaerungsbedarf hast.
        </p>
      )}

      {error && (
        <p className="mt-3 text-sm font-medium text-red-700">{error}</p>
      )}
    </section>
  );
}

export default RefundRequestForm;
