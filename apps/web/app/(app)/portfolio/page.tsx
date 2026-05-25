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
import { ampelTone, TONE_CHIP_CLASS } from "@/lib/qb-labels";
import { PageHeader, Button, Card, Alert, Spinner, EmptyState, Badge, controlClass } from "@/components/ui";

function fmtDate(iso: string | null): string {
  if (!iso) return "–";
  return new Intl.DateTimeFormat("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" }).format(new Date(iso));
}

function OrgCard({ item, onOpen }: { item: PortfolioItem; onOpen: () => void }) {
  const tone = ampelTone(item.overall_ampel);
  return (
    <div className="bg-white border border-gray-200 rounded-lg p-4 hover:border-petrol-300 hover:shadow-sm transition-all">
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-semibold text-gray-900 truncate">{item.name}</span>
            {item.is_primary && <Badge tone="petrol">Träger / Heim</Badge>}
            {item.is_standort && <Badge tone="gray">Standort</Badge>}
            {item.role === "berater" && <Badge tone="gray">Berater</Badge>}
            {item.pruefteil && <Badge tone="gray">Teil {item.pruefteil}</Badge>}
          </div>
          <div className="mt-2 flex items-center gap-2 flex-wrap text-sm">
            {item.has_check ? (
              <>
                <span className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium ${TONE_CHIP_CLASS[tone]}`}>
                  Gesamt-Ampel
                </span>
                {item.overall_score != null && (
                  <span className="text-gray-500 text-xs tabular-nums">
                    Bearbeitungsstand {Math.round(item.overall_score * 100)}%
                  </span>
                )}
                {item.bereiche_rot > 0 && (
                  <span className="text-xs font-medium text-ampel-rot">
                    {item.bereiche_rot} Bereich{item.bereiche_rot === 1 ? "" : "e"} mit Handlungsbedarf
                  </span>
                )}
                <span className="text-xs text-gray-400">Stand {fmtDate(item.last_updated)}</span>
              </>
            ) : (
              <span className="text-xs text-gray-400">Noch kein Readiness-Check</span>
            )}
          </div>
        </div>
        <Button variant="secondary" size="sm" onClick={onOpen}>Öffnen →</Button>
      </div>
    </div>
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
    <div className="max-w-3xl mx-auto">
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
          <EmptyState title="Noch keine verwalteten Dienste" description="Sobald Sie Standorte anlegen oder Mandanten betreuen, erscheinen sie hier." />
        )}

        {!loading && data && data.orgs.length > 0 && (
          <div className="space-y-2">
            {data.orgs.map((item) => (
              <OrgCard key={item.org_id} item={item} onOpen={() => openOrg(item)} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
