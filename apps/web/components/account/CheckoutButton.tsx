"use client";

/**
 * CheckoutButton — Self-Service-Checkout (Issue #72).
 *
 * Ersetzt den frueheren mailto-„Vollzugang anfragen"-Flow durch einen
 * Klick → Stripe-Checkout-Session (POST /api/billing/checkout) → window.location.
 * Wird im Trial-Banner und im Konto-Tab eingebunden, damit Inhaber:innen
 * den Vollzugang oder Multi-Zugang ohne E-Mail-Schleife buchen koennen.
 *
 * Verhalten:
 * - Trial-User (active oder abgelaufen) koennen direkt buchen, solange das
 *   Backend billing_enabled ist und kein bestehendes Abo blockiert. Standorte
 *   und nicht-Inhaber bekommen einen Hinweis statt eines toten Buttons.
 * - 503 (billing nicht konfiguriert) → freundlicher Fallback-Hinweis.
 * - 409 (Standort/aktives Abo) → server-Detail wird angezeigt.
 *
 * Bewusst KEIN automatischer Redirect bei fehlender Authentifizierung —
 * der Button rendert nur in eingeloggten Surfaces.
 */

import { useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Button } from "@/components/ui";

type Plan = "single" | "multi";

interface CheckoutButtonProps {
  /**
   * Single (80 €/Monat) oder Multi-Zugang (199 €/Monat). Standard: single.
   * Backend setzt den Stripe-Preis anhand des Query-Params.
   */
  plan?: Plan;
  /** Anzeige-Text. Standard: „Vollzugang buchen". */
  label?: string;
  /** Visueller Stil (Button-Variante). */
  variant?: "primary" | "secondary";
  /** Groesse (Button-Komponente). */
  size?: "sm" | "md" | "lg";
  /** Optional: zusaetzliche Klassen (z. B. shrink-0 in Bannern). */
  className?: string;
  /** Optional: callback bei Fehler (z. B. Banner-Inline-Text). Default: setzt eigenen State. */
  onError?: (msg: string) => void;
}

export function CheckoutButton({
  plan = "single",
  label = "Vollzugang buchen",
  variant = "primary",
  size = "md",
  className,
  onError,
}: CheckoutButtonProps) {
  const [busy, setBusy] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  async function start() {
    setBusy(true);
    setLocalError(null);
    const path =
      plan === "multi"
        ? "/api/billing/checkout?plan=multi"
        : "/api/billing/checkout";
    try {
      const { url } = await apiFetch<{ url: string }>(path, { method: "POST" });
      window.location.href = url;
    } catch (e) {
      const msg =
        e instanceof ApiRequestError && e.status === 503
          ? "Online-Abschluss ist gerade nicht verfuegbar — bitte kurz nochmal versuchen."
          : e instanceof ApiRequestError && e.detail
          ? String(e.detail)
          : e instanceof Error
          ? e.message
          : "Checkout konnte nicht gestartet werden.";
      if (onError) onError(msg);
      else setLocalError(msg);
      setBusy(false);
    }
  }

  return (
    <div className={className}>
      <Button
        type="button"
        onClick={start}
        loading={busy}
        variant={variant}
        size={size}
      >
        {busy ? "Wird geoeffnet …" : label}
      </Button>
      {!onError && localError && (
        <p className="mt-1 text-xs font-medium text-red-700">{localError}</p>
      )}
    </div>
  );
}

export default CheckoutButton;
