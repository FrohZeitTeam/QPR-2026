"use client";

/**
 * PflichtDetail (Issue #259 + Issue #258 + Mockup-Sync /mockups/pflicht-detail-drawer).
 *
 * Right-Drawer mit 7 Tabs, prominenter Quelle-Box, Reifegrad-Badge im Header
 * und sticky Override-Form unten. Loesst den frueheren langen Stack auf —
 * Tabs reduzieren die Scrollstrecke.
 *
 * Aufbau:
 *   - DetailHeader: ID-Pill, Reifegrad, Pruef-Notiz, Titel, Tier/Status-Chips
 *   - QuelleBox: Petrol-light Card (Gesetz, Paragraph, Link, Datum, Kopie)
 *   - DetailTabs: 7 Tabs (Was / Sanktion / Inferenz / Templates / Cross /
 *     Notiz / Audit-History)
 *   - Tab-Body: lazy je nach aktivem Tab
 *   - OverrideForm: sticky Footer, Petrol-50, Status-Select + Begruendung
 *
 * Detail + History werden parallel beim Pflicht-Wechsel geladen.
 */

import { useCallback, useEffect, useState } from "react";
import { Alert, Spinner } from "@/components/ui";
import type {
  PflichtDetail as PflichtDetailType,
  PflichtMitStatus,
  PflichtStatus,
  StatusHistoryEntry,
} from "@/hooks/useAtlasPflichten";
import { DelegationButton } from "./DelegationButton";
import { VoiceRecorder } from "./VoiceRecorder";
import {
  DetailHeader,
  type Reifegrad,
} from "./pflicht-detail/DetailHeader";
import { QuelleBox } from "./pflicht-detail/QuelleBox";
import { DetailTabs, type DetailTabId } from "./pflicht-detail/DetailTabs";
import { TabWasZuTun } from "./pflicht-detail/TabWasZuTun";
import { TabSanktion } from "./pflicht-detail/TabSanktion";
import { TabInferenz } from "./pflicht-detail/TabInferenz";
import { TabTemplates } from "./pflicht-detail/TabTemplates";
import { TabCrossRefs } from "./pflicht-detail/TabCrossRefs";
import { TabRechercheNotiz } from "./pflicht-detail/TabRechercheNotiz";
import { TabAuditHistory } from "./pflicht-detail/TabAuditHistory";
import { OverrideForm } from "./pflicht-detail/OverrideForm";

interface PflichtDetailProps {
  pflicht: PflichtMitStatus;
  onClose: () => void;
  onOverride: (
    pflicht_id: string,
    status: PflichtStatus,
    grund: string,
  ) => Promise<void>;
  loadHistory: (pflicht_id: string) => Promise<StatusHistoryEntry[]>;
  loadDetail: (pflicht_id: string) => Promise<PflichtDetailType>;
  /**
   * Cross-Ref-Klick — schaltet den Drawer auf eine andere Pflicht um.
   * Optional: wenn nicht gesetzt, wird kein Klick-Handler gerendert
   * (Drawer ist read-only auf die aktuelle Pflicht).
   */
  onSwitchPflicht?: (pflicht_id: string) => void;
  /**
   * Set der fuer die aktuelle Org N1-relevanten Pflicht-IDs. Cross-Refs auf
   * NICHT relevante Pflichten werden disabled gerendert mit Tooltip
   * "fuer diese Org nicht relevant" — kein silent No-Op (Review-Fix #258).
   */
  relevantIds?: Set<string>;
}

/**
 * Reifegrad-Heuristik. Solange das Backend kein eigenes Feld liefert,
 * leiten wir den Atlas-R&D-Lifecycle aus vorhandenen Signalen ab:
 *   - Detail UND Recherche-Notiz vorhanden → 'freigegeben'
 *   - Detail vorhanden ohne Recherche-Notiz → 'in-review'
 *   - kein Detail (Backend hat keinen Eintrag) → 'entwurf'
 */
function deriveReifegrad(detail: PflichtDetailType | null): Reifegrad {
  if (!detail) return "entwurf";
  if (detail.recherche_notiz && detail.recherche_notiz.trim().length > 0) {
    return "freigegeben";
  }
  return "in-review";
}

export function PflichtDetail({
  pflicht,
  onClose,
  onOverride,
  loadHistory,
  loadDetail,
  onSwitchPflicht,
  relevantIds,
}: PflichtDetailProps) {
  const [activeTab, setActiveTab] = useState<DetailTabId>("was");

  const [history, setHistory] = useState<StatusHistoryEntry[] | null>(null);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState<string | null>(null);

  const [detail, setDetail] = useState<PflichtDetailType | null>(null);
  const [detailLoading, setDetailLoading] = useState(true);
  const [detailError, setDetailError] = useState<string | null>(null);

  // Detail + History parallel laden, sobald die Pflicht-ID wechselt.
  useEffect(() => {
    let cancelled = false;
    setActiveTab("was");
    setHistoryLoading(true);
    setHistoryError(null);
    setHistory(null);
    setDetailLoading(true);
    setDetailError(null);
    setDetail(null);

    loadHistory(pflicht.id)
      .then((h) => {
        if (!cancelled) setHistory(h);
      })
      .catch((e: unknown) => {
        if (!cancelled) {
          setHistoryError(
            e instanceof Error ? e.message : "History konnte nicht geladen werden.",
          );
        }
      })
      .finally(() => {
        if (!cancelled) setHistoryLoading(false);
      });

    loadDetail(pflicht.id)
      .then((d) => {
        if (!cancelled) setDetail(d);
      })
      .catch((e: unknown) => {
        if (!cancelled) {
          setDetailError(
            e instanceof Error
              ? e.message
              : "Pflicht-Details konnten nicht geladen werden.",
          );
        }
      })
      .finally(() => {
        if (!cancelled) setDetailLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [pflicht.id, loadHistory, loadDetail]);

  // ESC schliesst Drawer
  useEffect(() => {
    function handler(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [onClose]);

  const refreshHistoryAndDetail = useCallback(async () => {
    const [fresh, freshDetail] = await Promise.all([
      loadHistory(pflicht.id),
      loadDetail(pflicht.id),
    ]);
    setHistory(fresh);
    setDetail(freshDetail);
  }, [loadHistory, loadDetail, pflicht.id]);

  const handleSaveOverride = useCallback(
    async (status: PflichtStatus, grund: string) => {
      await onOverride(pflicht.id, status, grund);
      await refreshHistoryAndDetail();
    },
    [onOverride, pflicht.id, refreshHistoryAndDetail],
  );

  // Reset auf Inferenz: Backend bietet (Stand jetzt) kein eigenes Endpoint —
  // wir setzen den Status auf den aktuell vom Inferenz-Engine vorgeschlagenen
  // Wert UND markieren das ueber den Begruendungs-Trail. Sobald ein
  // dedizierter Reset-Endpoint exposed wird, hier umstellen.
  const handleReset = useCallback(async () => {
    const fallback = pflicht.status ?? "erforderlich";
    await onOverride(
      pflicht.id,
      fallback,
      "Reset auf Inferenz-Wert (User-Override entfernt).",
    );
    await refreshHistoryAndDetail();
  }, [onOverride, pflicht.id, pflicht.status, refreshHistoryAndDetail]);

  // Cross-Refs aus Detail (cross_refs + setzt_voraus, dedup nach ID).
  const crossRefs = (() => {
    if (!detail) return [];
    const seen = new Set<string>();
    const out: { id: string; titel: string; tone: "neutral" | "voraussetzt" }[] = [];
    for (const cr of detail.cross_refs) {
      if (!seen.has(cr.id)) {
        out.push({ id: cr.id, titel: cr.titel, tone: "neutral" });
        seen.add(cr.id);
      }
    }
    for (const cr of detail.abhaengigkeiten.setzt_voraus) {
      if (!seen.has(cr.id)) {
        out.push({ id: cr.id, titel: cr.titel, tone: "voraussetzt" });
        seen.add(cr.id);
      }
    }
    return out;
  })();

  const reifegrad = deriveReifegrad(detail);
  const templatesCount = detail?.templates?.length ?? 0;
  const auditCount = history?.length ?? 0;

  return (
    <div className="fixed inset-0 z-50 flex">
      {/* Backdrop */}
      <button
        type="button"
        className="flex-1 bg-petrol-900/40 backdrop-blur-[2px]"
        onClick={onClose}
        aria-label="Schliessen"
      />
      {/* Drawer */}
      <aside
        className="flex h-full w-full max-w-2xl flex-col overflow-hidden bg-white shadow-2xl"
        role="dialog"
        aria-labelledby="pflicht-detail-titel"
      >
        <DetailHeader
          pflicht={pflicht}
          reifegrad={reifegrad}
          gepruefteAm={detail?.quelle?.abgerufen ?? null}
          gepruefteDurch={null}
          onClose={onClose}
        />

        {/* Scrollender Body */}
        <div className="flex-1 overflow-y-auto px-6 py-5">
          {detailLoading && (
            <div className="mb-4 flex items-center gap-2 text-xs text-gray-500">
              <Spinner size={14} /> Atlas-Details werden geladen …
            </div>
          )}
          {detailError && (
            <div className="mb-4">
              <Alert tone="error">{detailError}</Alert>
            </div>
          )}

          {detail?.quelle && (
            <QuelleBox
              gesetz={detail.quelle.gesetz}
              paragraph={detail.quelle.paragraph}
              link={detail.quelle.link}
              abgerufen={detail.quelle.abgerufen}
              lokalKopie={detail.quelle.lokal_kopie}
              fundstelle={detail.quelle.fundstelle_in_quelle}
            />
          )}

          <DetailTabs
            active={activeTab}
            onChange={setActiveTab}
            templatesCount={templatesCount}
            crossRefsCount={crossRefs.length}
            auditCount={auditCount}
          />

          <div className="pb-6">
            {activeTab === "was" && (
              <>
                <TabWasZuTun
                  beschreibung={detail?.pflicht?.beschreibung}
                  verantwortlich={detail?.pflicht?.verantwortlich ?? []}
                  frequenz={detail?.pflicht?.frequenz ?? ""}
                  ersteFaelligkeit={detail?.pflicht?.erste_faelligkeit ?? null}
                  nachweis={detail?.pflicht?.nachweis ?? null}
                />

                {/* Voice-Memo + Delegation: leben weiter im "Was zu tun"-Tab
                    — sind Aktionen rund um die operative Pflicht. */}
                <section className="mt-8">
                  <h3 className="mb-2 text-sm font-semibold text-petrol-800">
                    Sprachnotiz
                  </h3>
                  <p className="mb-2 text-xs text-gray-500">
                    Kurz aufnehmen, transkribieren lassen und als datierte
                    Protokoll-Notiz an diese Pflicht anhaengen.
                  </p>
                  <VoiceRecorder
                    pflichtId={pflicht.id}
                    onAttached={() => {
                      loadDetail(pflicht.id)
                        .then((d) => setDetail(d))
                        .catch(() => {
                          /* Notiz ist persistiert, nur UI-Refresh tolerieren */
                        });
                    }}
                  />
                </section>

                <section className="mt-8">
                  <h3 className="mb-2 text-sm font-semibold text-petrol-800">
                    An Mitarbeiter:in delegieren
                  </h3>
                  <p className="mb-2 text-xs text-gray-500">
                    Generiert einen Self-Service-Upload-Link (gueltig 14 Tage).
                    Die MA laedt den Nachweis ohne Login hoch — Sie bestaetigen
                    ihn im Cockpit.
                  </p>
                  <DelegationButton
                    pflichtId={pflicht.id}
                    pflichtTitel={pflicht.titel}
                  />
                </section>
              </>
            )}

            {activeTab === "sanktion" && (
              <TabSanktion sanktion={detail?.sanktion ?? null} />
            )}

            {activeTab === "inferenz" && (
              <TabInferenz
                begruendung={pflicht.inferenz_begruendung}
                abgeleiteterStatus={pflicht.status}
                profilUnvollstaendig={pflicht.profil_unvollstaendig}
              />
            )}

            {activeTab === "templates" && (
              <TabTemplates templates={detail?.templates ?? []} />
            )}

            {activeTab === "crossrefs" && (
              <TabCrossRefs
                refs={crossRefs}
                onSwitchPflicht={onSwitchPflicht}
                relevantIds={relevantIds}
              />
            )}

            {activeTab === "notiz" && (
              <TabRechercheNotiz notiz={detail?.recherche_notiz ?? null} />
            )}

            {activeTab === "audit" && (
              <TabAuditHistory
                history={history}
                loading={historyLoading}
                error={historyError}
              />
            )}
          </div>
        </div>

        {/* Sticky Override-Form */}
        <OverrideForm
          currentStatus={pflicht.status}
          letzterOverrider={detail?.ueberschrieben_durch_email ?? null}
          letzterOverrideAm={null}
          onSave={handleSaveOverride}
          onReset={handleReset}
        />
      </aside>
    </div>
  );
}
