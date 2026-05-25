"use client";

/**
 * Portfolio (#100, Multi-Zugang) — Übersicht aller verwalteten Orgs (Träger-
 * Standorte + Berater-Mandanten + Heim-Org) mit Readiness-Kurzstatus.
 * „Öffnen" wechselt die aktive Org; „+ Standort" nur für den Multi-Träger.
 */

import { useCallback, useEffect, useState } from "react";
import { apiFetch, ApiRequestError, setActiveOrgId } from "@/lib/api";
import type { Org, PortfolioItem, PortfolioResponse, Pruefteil } from "@/lib/types";
import { friendlyError } from "@/lib/errors";
import { ampelTone } from "@/lib/qb-labels";
import { PageHeader, Button, Card, Alert, Spinner, Badge, controlClass } from "@/components/ui";

function fmtDate(iso: string | null): string {
  if (!iso) return "–";
  return new Intl.DateTimeFormat("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" }).format(new Date(iso));
}

const AMPEL_DOT: Record<string, string> = {
  gruen: "bg-ampel-gruen",
  gelb: "bg-ampel-gelb",
  orange: "bg-ampel-orange",
  rot: "bg-ampel-rot",
  grau: "bg-gray-300",
};

function OrgCard({ item, onOpen }: { item: PortfolioItem; onOpen: () => void }) {
  const tone = ampelTone(item.overall_ampel);
  const pct = item.overall_score != null ? Math.round(item.overall_score * 100) : null;
  return (
    <button
      type="button"
      onClick={onOpen}
      className="flex w-full flex-col rounded-2xl border border-gray-200 bg-white p-5 text-left shadow-sm transition-all hover:border-petrol-300 hover:shadow-md focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="truncate text-base font-bold text-petrol-900">{item.name}</p>
          <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
            {item.is_primary && <Badge tone="petrol">Träger / Heim</Badge>}
            {item.is_standort && <Badge tone="gray">Standort</Badge>}
            {item.role === "berater" && <Badge tone="gray">Berater</Badge>}
            {item.pruefteil && <Badge tone="gray">Teil {item.pruefteil}</Badge>}
          </div>
        </div>
        {/* Gesamt-Ampel als kräftiger Punkt */}
        <span
          className={`mt-0.5 h-9 w-9 flex-none rounded-full ${item.has_check ? AMPEL_DOT[tone] : "bg-gray-200"}`}
          aria-hidden="true"
        />
      </div>

      {item.has_check ? (
        <div className="mt-4">
          <div className="mb-1 flex items-center justify-between text-xs text-gray-500">
            <span>Bearbeitungsstand</span>
            {pct != null && <span className="font-semibold tabular-nums text-gray-700">{pct} %</span>}
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-gray-100">
            <div
              className="h-full rounded-full bg-gradient-to-r from-petrol-500 to-green-500"
              style={{ width: `${Math.max(pct ?? 0, 2)}%` }}
            />
          </div>
          <div className="mt-3 flex items-center justify-between gap-2">
            {item.bereiche_rot > 0 ? (
              <span className="text-xs font-medium text-ampel-rot">
                ⚠ {item.bereiche_rot} Bereich{item.bereiche_rot === 1 ? "" : "e"} mit Handlungsbedarf
              </span>
            ) : (
              <span className="text-xs font-medium text-ampel-gruen">✓ keine offenen Lücken</span>
            )}
            <span className="text-xs text-gray-400">Stand {fmtDate(item.last_updated)}</span>
          </div>
        </div>
      ) : (
        <p className="mt-4 text-xs text-gray-400">Noch kein Readiness-Check</p>
      )}

      <span className="mt-4 inline-flex items-center gap-1 self-end text-sm font-semibold text-petrol-700">
        Öffnen
        <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
        </svg>
      </span>
    </button>
  );
}

export default function PortfolioPage() {
  const [data, setData] = useState<PortfolioResponse | null>(null);
  const [org, setOrg] = useState<Org | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Standort-Formular
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [pruefteil, setPruefteil] = useState<Pruefteil>("1a");
  const [creating, setCreating] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [pf, o] = await Promise.all([
        apiFetch<PortfolioResponse>("/api/portfolio"),
        apiFetch<Org>("/api/org").catch(() => null),
      ]);
      setData(pf);
      setOrg(o);
    } catch (e) {
      setError(e instanceof ApiRequestError ? e.detail : "Fehler beim Laden des Portfolios.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  function openOrg(item: PortfolioItem) {
    setActiveOrgId(item.is_primary ? null : item.org_id);
    window.location.href = "/dashboard";
  }

  async function createStandort(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setCreating(true);
    setError(null);
    try {
      await apiFetch("/api/org/standorte", {
        method: "POST",
        body: JSON.stringify({ name: name.trim(), pruefteil }),
      });
      setName("");
      setShowForm(false);
      await load();
    } catch (e) {
      setError(friendlyError(e, "Standort konnte nicht angelegt werden."));
    } finally {
      setCreating(false);
    }
  }

  // „+ Standort" nur für den bezahlten Multi-Träger (nicht für Standorte/Berater).
  const isMultiTraeger = org?.subscription_tier === "multi";

  return (
    <div className="max-w-5xl mx-auto">
      <PageHeader
        title="Portfolio"
        description="Alle von Ihnen verwalteten Dienste auf einen Blick — mit Readiness-Status je Standort."
        actions={
          isMultiTraeger ? (
            <Button onClick={() => setShowForm((v) => !v)}>+ Standort anlegen</Button>
          ) : undefined
        }
      />

      <div className="space-y-4">
        {error && <Alert tone="error">{error}</Alert>}

        {isMultiTraeger && showForm && (
          <Card className="p-4">
            <form onSubmit={createStandort} className="space-y-3">
              <h3 className="font-semibold text-gray-800 text-sm">Neuen Standort anlegen</h3>
              <input
                className={controlClass}
                placeholder="Name des Standorts (z. B. Sozialstation Nord)"
                value={name}
                onChange={(e) => setName(e.target.value)}
                maxLength={200}
                required
              />
              <select className={controlClass} value={pruefteil} onChange={(e) => setPruefteil(e.target.value as Pruefteil)}>
                <option value="1a">Teil 1a — Pflegedienst</option>
                <option value="1b">Teil 1b — Betreuungsdienst</option>
              </select>
              <div className="flex gap-2">
                <Button type="submit" loading={creating} disabled={creating}>Standort anlegen</Button>
                <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Abbrechen</Button>
              </div>
              <p className="text-xs text-gray-400">Der Standort ist über Ihren Multi-Zugang sofort freigeschaltet — ohne eigenes Abo.</p>
            </form>
          </Card>
        )}

        {loading && (
          <div className="flex items-center justify-center h-40 text-petrol-600"><Spinner size={32} /></div>
        )}

        {!loading && data && data.orgs.length === 0 && (
          <div className="rounded-2xl border border-gray-200 bg-gradient-to-b from-white to-petrol-50 px-6 py-12 text-center">
            <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-white shadow-sm">
              <svg className="h-8 w-8 text-petrol-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 6v6m0 0v6m0-6h6m-6 0H6M4 6h4v4H4V6zm12 8h4v4h-4v-4z" />
              </svg>
            </div>
            <p className="text-lg font-bold text-petrol-900">Noch keine verwalteten Dienste</p>
            <p className="mx-auto mt-1 max-w-md text-sm text-gray-500">
              Legen Sie Ihren ersten Standort an oder übernehmen Sie einen Mandanten. Jeder Dienst
              erscheint hier als eigene Karte mit Ampel-Status und Bearbeitungsstand.
            </p>
            {isMultiTraeger && (
              <Button className="mt-5" onClick={() => setShowForm(true)}>
                Ersten Standort anlegen
              </Button>
            )}
            <p className="mt-3 text-xs font-medium text-ampel-gruen">🌱 Ihr Portfolio wächst mit jedem Standort</p>
          </div>
        )}

        {!loading && data && data.orgs.length > 0 && (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {data.orgs.map((item) => (
              <OrgCard key={item.org_id} item={item} onOpen={() => openOrg(item)} />
            ))}
            {isMultiTraeger && !showForm && (
              <button
                type="button"
                onClick={() => setShowForm(true)}
                className="flex min-h-[160px] flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-gray-300 bg-transparent p-5 text-gray-500 transition-colors hover:border-petrol-400 hover:text-petrol-700"
              >
                <span className="text-2xl">+</span>
                <span className="text-sm font-semibold">Standort hinzufügen</span>
                <span className="text-xs text-gray-400">Über Ihren Multi-Zugang sofort freigeschaltet</span>
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
