"use client";

import { useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { Button, Badge, Alert, Spinner } from "@/components/ui";

interface BillingStatus {
  billing_enabled: boolean;
  subscription_status: string | null;
  subscription_tier: string;
  current_period_end: string | null;
  commitment_until: string | null;
  has_subscription: boolean;
  price_eur: number;
  commitment_months: number;
  // Multi-Zugang (#100)
  multi_billing_enabled: boolean;
  price_eur_multi: number;
  is_multi: boolean;
  is_standort: boolean;
}

const CONTACT_EMAIL = "info@froehlichdienste.de";

function fmtDate(iso: string | null): string {
  if (!iso) return "–";
  try {
    return new Date(iso).toLocaleDateString("de-DE", { day: "2-digit", month: "long", year: "numeric" });
  } catch {
    return iso;
  }
}

export function BillingSection({ isInhaber }: { isInhaber: boolean }) {
  const [status, setStatus] = useState<BillingStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [flash, setFlash] = useState<"success" | "cancel" | null>(null);
  const [planIntent, setPlanIntent] = useState<"multi" | null>(null);
  const [upgradeFlash, setUpgradeFlash] = useState<string | null>(null);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const p = params.get("billing");
    if (p === "success" || p === "cancel") setFlash(p);
    if (params.get("plan") === "multi") setPlanIntent("multi");
    // Issue #72: Marketing-Seite ?checkout=single|multi → direkt Stripe-Checkout
    // ohne Zwischenschritt. Nur, wenn Inhaber + billing_enabled. Sonst wird der
    // Param verworfen und die normale Aktions-Box gerendert.
    const checkoutIntent = params.get("checkout");
    apiFetch<BillingStatus>("/api/billing/status")
      .then((s) => {
        setStatus(s);
        if (
          (checkoutIntent === "single" || checkoutIntent === "multi") &&
          isInhaber &&
          s.billing_enabled &&
          !s.is_standort &&
          !(s.has_subscription && (s.subscription_status === "active" || s.subscription_status === "trialing"))
        ) {
          const path =
            checkoutIntent === "multi"
              ? "/api/billing/checkout?plan=multi"
              : "/api/billing/checkout";
          // fire-and-forget; go() managed Busy/Error & Redirect.
          go(path);
        }
      })
      .catch(() => setError("Abo-Status konnte nicht geladen werden."))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function go(path: string) {
    setBusy(true);
    setError(null);
    try {
      const { url } = await apiFetch<{ url: string }>(path, { method: "POST" });
      window.location.href = url;
    } catch (e) {
      const msg =
        e instanceof ApiRequestError && e.status === 503
          ? "Online-Abschluss ist noch nicht freigeschaltet — bitte kontaktieren Sie uns."
          : e instanceof Error
          ? e.message
          : "Aktion fehlgeschlagen.";
      setError(msg);
      setBusy(false);
    }
  }

  async function upgradeToMulti() {
    setBusy(true);
    setError(null);
    setUpgradeFlash(null);
    try {
      const res = await apiFetch<{ tier: string; changed: boolean }>(
        "/api/billing/change-plan",
        {
          method: "POST",
          body: JSON.stringify({ target_tier: "multi" }),
          headers: { "Content-Type": "application/json" },
        },
      );
      setUpgradeFlash(
        res.changed
          ? "Multi-Zugang freigeschaltet — Sie können jetzt weitere Standorte anlegen."
          : "Multi-Zugang ist bereits aktiv.",
      );
      // Status neu laden, damit die Karten den neuen Tier widerspiegeln.
      const fresh = await apiFetch<BillingStatus>("/api/billing/status");
      setStatus(fresh);
    } catch (e) {
      const msg =
        e instanceof ApiRequestError && e.status === 503
          ? "Multi-Zugang ist noch nicht freigeschaltet — bitte kontaktieren Sie uns."
          : e instanceof Error
          ? e.message
          : "Upgrade fehlgeschlagen.";
      setError(msg);
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return (
      <div className="flex items-center gap-2 text-gray-500 text-sm">
        <Spinner size={16} /> Abo-Status wird geladen …
      </div>
    );
  }

  // Träger-Standort: über das Träger-Abo freigeschaltet → kein eigenes Abo/Checkout.
  if (status?.is_standort) {
    return (
      <div className="rounded-xl border border-petrol-200 bg-petrol-50/50 p-5">
        <div className="flex items-center gap-2">
          <h4 className="text-base font-semibold text-petrol-800">Über Träger-Abo freigeschaltet</h4>
          <Badge tone="green" dot>Aktiv</Badge>
        </div>
        <p className="mt-2 text-sm text-gray-600">
          Dieser Standort ist Teil eines Multi-Zugangs. Funktionsumfang und Abrechnung laufen
          zentral über den Träger — hier ist kein eigenes Abo nötig.
        </p>
        <p className="mt-3 text-sm">
          <a href="/portfolio" className="text-petrol-700 font-medium hover:underline">
            Zum Portfolio (alle Standorte) →
          </a>
        </p>
      </div>
    );
  }

  const active = status?.subscription_status === "active" || status?.subscription_status === "trialing";

  return (
    <div className="space-y-4">
      {flash === "success" && (
        <Alert tone="success" title="Vielen Dank!">
          Ihr Abo wurde aktiviert. Es kann einen Moment dauern, bis der Status hier erscheint.
        </Alert>
      )}
      {flash === "cancel" && (
        <Alert tone="info">Der Bezahlvorgang wurde abgebrochen — es wurde nichts berechnet.</Alert>
      )}
      {upgradeFlash && (
        <Alert tone="success" title="Multi-Zugang">{upgradeFlash}</Alert>
      )}
      {planIntent === "multi" && !active && !status?.is_multi && status?.multi_billing_enabled && (
        <Alert tone="info" title="Multi-Zugang ausgewählt">
          Ihre 14-tägige Testphase läuft bereits — alle Funktionen sind freigeschaltet.
          Den Multi-Zugang ({status?.price_eur_multi ?? 199} €/Monat, unbegrenzt Standorte) können
          Sie unten jederzeit abschließen.
        </Alert>
      )}
      {error && <Alert tone="error">{error}</Alert>}

      {/* Tarif-Karte */}
      <div className="rounded-xl border border-petrol-200 bg-petrol-50/50 p-5">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <h4 className="text-base font-semibold text-petrol-800">
                {status?.is_multi ? "QM-Cockpit Multi-Zugang" : "QM-Cockpit Vollzugang"}
              </h4>
              {active ? (
                <Badge tone="green" dot>Aktiv</Badge>
              ) : status?.has_subscription ? (
                <Badge tone="yellow" dot>{status.subscription_status}</Badge>
              ) : (
                <Badge tone="gray">Kein Abo</Badge>
              )}
            </div>
            <p className="mt-1 text-sm text-gray-600">
              {status?.is_multi ? (
                <>Multi-Zugang (unbegrenzt Standorte). <strong>{status?.price_eur_multi ?? 199} € / Monat</strong> (netto),</>
              ) : (
                <>Voller Funktionsumfang. <strong>{status?.price_eur ?? 80} € / Monat</strong> (netto),</>
              )}{" "}
              Mindestlaufzeit {status?.commitment_months ?? 24} Monate.
            </p>
          </div>
        </div>

        {active && (
          <dl className="mt-4 grid grid-cols-1 gap-2 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-gray-500">Nächste Verlängerung</dt>
              <dd className="font-medium text-gray-800">{fmtDate(status?.current_period_end ?? null)}</dd>
            </div>
            <div>
              <dt className="text-gray-500">Mindestlaufzeit bis</dt>
              <dd className="font-medium text-gray-800">{fmtDate(status?.commitment_until ?? null)}</dd>
            </div>
          </dl>
        )}

        {active && status?.is_multi && (
          <p className="mt-3 text-sm">
            <a href="/portfolio" className="text-petrol-700 font-medium hover:underline">
              Standorte verwalten im Portfolio →
            </a>
          </p>
        )}
      </div>

      {/* Aktionen */}
      {active ? (
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-3">
            {isInhaber && status?.billing_enabled && (
              <Button variant="secondary" onClick={() => go("/api/billing/portal")} loading={busy}>
                Zahlungsdaten & Rechnungen
              </Button>
            )}
            <p className="text-xs text-gray-500">
              Kündigung/Änderung der Laufzeit bitte über uns: {" "}
              <a href={`mailto:${CONTACT_EMAIL}`} className="text-petrol-700 hover:underline">{CONTACT_EMAIL}</a>
            </p>
          </div>
          {/* Aktiver Einzel-Tarif → Self-Serve-Upgrade auf Multi (#227).
              Wechsel läuft direkt über die bestehende Stripe-Subscription
              (Proration via Stripe-Default) — kein zweites Abo, kein mailto. */}
          {isInhaber && status?.multi_billing_enabled && !status?.is_multi && (
            <div className="rounded-2xl border border-dashed border-petrol-300 bg-gradient-to-b from-white to-petrol-50/60 p-5">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex-1">
                  <h5 className="text-base font-semibold text-petrol-800">
                    Multi-Zugang freischalten
                  </h5>
                  <p className="mt-1 text-sm text-gray-700">
                    Mehrere Standorte unter einem Zugang — ideal für Träger.{" "}
                    <strong>{status?.price_eur_multi ?? 199} € / Monat</strong> (netto),
                    Mindestlaufzeit unverändert.
                  </p>
                  <p className="mt-1 text-xs text-gray-500">
                    Die anteilige Verrechnung übernimmt Stripe automatisch.
                  </p>
                </div>
                <Button
                  onClick={upgradeToMulti}
                  loading={busy}
                  className="shrink-0"
                >
                  Jetzt upgraden
                </Button>
              </div>
            </div>
          )}
        </div>
      ) : (
        <div className="space-y-4">
          {/* Stripe-Checkout-Hinweis-Box (Design-Refresh #135) — gestrichelter Rahmen.
              Der Button löst die BESTEHENDE Checkout-Funktion go() aus. */}
          {isInhaber && status?.billing_enabled && (
            <div className="flex flex-col gap-4 rounded-2xl border border-dashed border-petrol-300 bg-gradient-to-b from-white to-petrol-50/60 p-5 sm:flex-row sm:items-center">
              <svg
                className="hidden shrink-0 sm:block"
                width="56"
                height="56"
                viewBox="0 0 56 56"
                fill="none"
                aria-hidden="true"
              >
                <rect x="6" y="14" width="44" height="30" rx="5" fill="#fff" stroke="#1A5276" strokeWidth="2" />
                <rect x="6" y="20" width="44" height="6" fill="#2471A3" />
                <rect x="12" y="33" width="16" height="4" rx="2" fill="#aed6f1" />
                <circle cx="42" cy="38" r="9" fill="#E9F7EF" stroke="#1E8449" strokeWidth="2" />
                <path d="M38 38l3 3 5-6" stroke="#1E8449" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              <div className="flex-1">
                <p className="text-sm leading-relaxed text-gray-700">
                  <strong className="text-petrol-800">Bezahlung über Stripe-gehosteten Checkout.</strong>{" "}
                  Beim Abschluss werden Sie auf die sichere, von Stripe gehostete Checkout-Seite
                  weitergeleitet — Zahlungsdaten werden nie im QM-Cockpit gespeichert.
                </p>
                <p className="mt-2 flex items-center gap-1.5 text-xs text-gray-500">
                  <svg className="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} aria-hidden="true">
                    <rect x="5" y="11" width="14" height="9" rx="2" />
                    <path d="M8 11V8a4 4 0 018 0v3" />
                  </svg>
                  SSL-verschlüsselt · PCI-DSS-konform über Stripe
                </p>
              </div>
              <Button
                onClick={() => go("/api/billing/checkout")}
                loading={busy}
                className="shrink-0"
              >
                Einzel abonnieren ({status?.price_eur ?? 80} €/Monat)
              </Button>
            </div>
          )}

          <div className="flex flex-wrap items-center gap-3">
            {isInhaber && status?.multi_billing_enabled && (
              <Button
                variant={planIntent === "multi" ? "primary" : "secondary"}
                className={planIntent === "multi" ? "ring-2 ring-petrol-400 ring-offset-2" : undefined}
                onClick={() => go("/api/billing/checkout?plan=multi")}
                loading={busy}
              >
                Multi-Zugang ({status?.price_eur_multi ?? 199} €/Monat)
              </Button>
            )}
            <a
              href={`mailto:${CONTACT_EMAIL}?subject=QPR-2026%20Onboarding`}
              className="text-sm text-petrol-700 hover:underline font-medium"
            >
              Lieber persönlich? Onboarding per Telefon/E-Mail anfragen →
            </a>
            {!isInhaber && (
              <p className="text-xs text-gray-500">Nur der Inhaber kann das Abo abschließen.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
