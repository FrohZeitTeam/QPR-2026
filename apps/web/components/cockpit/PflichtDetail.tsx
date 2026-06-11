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
import {
  toOverrideStatus,
  type PflichtDetail as PflichtDetailType,
  type PflichtMitStatus,
  type PflichtStatus,
  type StatusHistoryEntry,
} from "@/hooks/useAtlasPflichten";
import { DelegationButton } from "./DelegationButton";
import { VoiceRecorder } from "./VoiceRecorder";
import {
  DetailHeader,
  type Reifegrad,
} from "./pflicht-detail/DetailHeader";
import { QuelleBox } from "./pflicht-detail/QuelleBox";
import { KapitelKarte } from "./pflicht-detail/KapitelKarte";
import { EmpfehlungsKarte } from "./pflicht-detail/EmpfehlungsKarte";
import { TabWasZuTun } from "./pflicht-detail/TabWasZuTun";
import { TabSanktion } from "./pflicht-detail/TabSanktion";
import { TabInferenz } from "./pflicht-detail/TabInferenz";
import { TabTemplates } from "./pflicht-detail/TabTemplates";
import { TabCrossRefs } from "./pflicht-detail/TabCrossRefs";
import { TabRechercheNotiz } from "./pflicht-detail/TabRechercheNotiz";
import { TabAuditHistory } from "./pflicht-detail/TabAuditHistory";
import { OverrideForm } from "./pflicht-detail/OverrideForm";
import { ReifegradControl } from "./pflicht-detail/ReifegradControl";
import { InferenzTraceTab } from "./pflicht-detail/InferenzTraceTab";
import { useAuth } from "@/lib/auth-context";
import { apiFetch, ApiRequestError } from "@/lib/api";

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
  /**
   * Wenn true (Aufruf von /admin/atlas-reife), wird die ReifegradControl-
   * Sektion prominent oben im "Was zu tun"-Tab angezeigt und der Workflow
   * steht im Vordergrund — der Tab wechselt automatisch auf "Was zu tun".
   */
  reifegradFocus?: boolean;
}

interface AdminPflichtRow {
  id: string;
  titel: string;
  kategorie: string;
  atlas_reife: string;
  tier: string | null;
}

/**
 * Reifegrad-Heuristik. Solange das Backend kein eigenes Feld liefert,
 * leiten wir den Atlas-R&D-Lifecycle aus vorhandenen Signalen ab:
 *   - Detail UND Recherche-Notiz vorhanden → 'freigegeben'
 *   - Detail vorhanden ohne Recherche-Notiz → 'in-review'
 *   - kein Detail (Backend hat keinen Eintrag) → 'entwurf'
 */
/**
 * Backend speichert "review" (kein Bindestrich), UI rendert "in-review".
 * Diese Helper-Funktion uebersetzt sicher; unbekannte Werte fallen auf
 * "entwurf" zurueck.
 */
function mapBackendReifeToUi(reife: string | null): Reifegrad | null {
  if (reife === null) return null;
  if (reife === "freigegeben" || reife === "entwurf") return reife;
  if (reife === "review" || reife === "in-review") return "in-review";
  return "entwurf";
}

/** Ampelfarbe des Status-Bands oben im Drawer (Familie wie StatusBadge). */
function statusBandClass(status: string | null): string {
  switch (status) {
    case "erfuellt":
      return "bg-green-600";
    case "erforderlich":
      return "bg-red-600";
    case "klaerung-noetig":
    case "in-arbeit":
      return "bg-orange-500";
    case "anlassbezogen":
    case "anlassbezogen-spaeter":
    case "vermutlich-erforderlich":
      return "bg-yellow-500";
    case "nicht-erforderlich":
      return "bg-gray-300";
    default:
      return "bg-petrol-100";
  }
}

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
  reifegradFocus = false,
}: PflichtDetailProps) {
  const { user } = useAuth();
  const isAdmin = Boolean(user?.is_admin);
  // Drawer-Redesign „Begleiter": Kapitel-Karten statt Tabs. „was" startet
  // offen; das Override-Formular lebt als Expand in der EmpfehlungsKarte.
  const [openKapitel, setOpenKapitel] = useState<Set<string>>(
    () => new Set(["was"]),
  );
  const [statusFormOpen, setStatusFormOpen] = useState(false);
  const toggleKapitel = useCallback((id: string) => {
    setOpenKapitel((cur) => {
      const next = new Set(cur);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }, []);
  const [adminReife, setAdminReife] = useState<string | null>(null);
  const [overrideAktiv, setOverrideAktiv] = useState<boolean>(false);
  const [reifeReloadTick, setReifeReloadTick] = useState(0);

  const [history, setHistory] = useState<StatusHistoryEntry[] | null>(null);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState<string | null>(null);

  const [detail, setDetail] = useState<PflichtDetailType | null>(null);
  const [detailLoading, setDetailLoading] = useState(true);
  const [detailError, setDetailError] = useState<string | null>(null);

  // Detail + History parallel laden, sobald die Pflicht-ID wechselt.
  useEffect(() => {
    let cancelled = false;
    setOpenKapitel(new Set(["was"]));
    setStatusFormOpen(false);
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

  // Admin-only: Reife + Override-Status fuer ReifegradControl laden.
  // Wir nutzen /api/admin/atlas/pflichten und filtern lokal — der dedizierte
  // PUT-Response liefert override_aktiv, GET aktuell nicht; bis zum
  // dedizierten Endpoint reicht das fuer die Page (n=221).
  useEffect(() => {
    if (!isAdmin) return;
    let cancelled = false;
    apiFetch<AdminPflichtRow[]>("/api/admin/atlas/pflichten")
      .then((rows) => {
        if (cancelled) return;
        const me = rows.find((r) => r.id === pflicht.id);
        if (me) setAdminReife(me.atlas_reife);
      })
      .catch((e: unknown) => {
        // 403/404 — User ist nicht Admin (oder Endpoint unbekannt). Liste
        // degradiert dann auf reine Read-Anzeige; Control bleibt versteckt.
        if (!(e instanceof ApiRequestError)) {
          // network — still degrade silently.
        }
      });
    return () => {
      cancelled = true;
    };
  }, [isAdmin, pflicht.id, reifeReloadTick]);

  const handleReifegradChanged = useCallback(() => {
    setOverrideAktiv(true);
    setReifeReloadTick((t) => t + 1);
    // History neu laden, damit der frische Audit-Eintrag erscheint.
    loadHistory(pflicht.id)
      .then(setHistory)
      .catch(() => {
        /* tolerable — toast wird im Control gezeigt */
      });
  }, [loadHistory, pflicht.id]);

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
    // POST /status akzeptiert nur die 6 Override-Werte — gelesene
    // Inferenz-Vorschläge auf ihre Familie mappen.
    const fallback = toOverrideStatus(pflicht.status);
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

  // Header-Reifegrad: bevorzugt den Admin-Wert (echte Reife aus Override-Tabelle),
  // sonst die UI-Heuristik aus Detail.
  const reifegrad: Reifegrad =
    mapBackendReifeToUi(adminReife) ?? deriveReifegrad(detail);
  const templatesCount =
    (detail?.templates?.length ?? 0) + (detail?.generator_vorlagen?.length ?? 0);
  const auditCount = history?.length ?? 0;

  return (
    <div className="fixed inset-0 z-50 flex">
      {/* Backdrop */}
      <button
        type="button"
        className="flex-1 bg-petrol-900/40 backdrop-blur-[2px]"
        onClick={onClose}
        aria-label="Schließen"
      />
      {/* Drawer */}
      <aside
        data-tour="pflicht-drawer"
        className="flex h-full w-full max-w-2xl flex-col overflow-hidden bg-white shadow-2xl"
        role="dialog"
        aria-labelledby="pflicht-detail-titel"
      >
        {/* Status-Band: Ampelfarbe als Drawer-Identität (Begleiter-Redesign) */}
        <div aria-hidden className={`h-1.5 flex-none ${statusBandClass(pflicht.status)}`} />
        <DetailHeader
          pflicht={pflicht}
          reifegrad={reifegrad}
          gepruefteAm={detail?.quelle?.abgerufen ?? null}
          gepruefteDurch={null}
          adminView={isAdmin}
          onClose={onClose}
        />

        {/* Scrollender Body — Kapitel-Karten („Begleiter"-Redesign) */}
        <div className="flex-1 space-y-3.5 overflow-y-auto bg-[#F7FAFC] px-5 py-4">
          {detailLoading && (
            <div className="flex items-center gap-2 text-xs text-gray-500">
              <Spinner size={14} /> Details werden geladen …
            </div>
          )}
          {detailError && <Alert tone="error">{detailError}</Alert>}

          <EmpfehlungsKarte
            status={pflicht.status}
            statusQuelle={pflicht.status_quelle}
            begruendung={pflicht.inferenz_begruendung}
            onConfirm={() =>
              onOverride(
                pflicht.id,
                toOverrideStatus(pflicht.status),
                "Empfehlung geprüft und bestätigt.",
              ).then(refreshHistoryAndDetail)
            }
            formOpen={statusFormOpen}
            onToggleForm={() => setStatusFormOpen((v) => !v)}
          >
            <OverrideForm
              currentStatus={pflicht.status}
              letzterOverrider={detail?.ueberschrieben_durch_email ?? null}
              letzterOverrideAm={null}
              onSave={async (status, grund) => {
                await handleSaveOverride(status, grund);
                setStatusFormOpen(false);
              }}
              onReset={async () => {
                await handleReset();
                setStatusFormOpen(false);
              }}
            />
          </EmpfehlungsKarte>

          {isAdmin && (
            <section
              className={
                reifegradFocus
                  ? "rounded-2xl ring-2 ring-petrol-700 ring-offset-2"
                  : ""
              }
            >
              <ReifegradControl
                pflichtId={pflicht.id}
                current={mapBackendReifeToUi(adminReife) ?? reifegrad}
                overrideAktiv={overrideAktiv}
                onReifegradChanged={handleReifegradChanged}
              />
            </section>
          )}

          <KapitelKarte
            icon="📋"
            title="Was ist zu tun"
            open={openKapitel.has("was")}
            onToggle={() => toggleKapitel("was")}
          >
            <TabWasZuTun
              beschreibung={detail?.pflicht?.beschreibung}
              verantwortlich={detail?.pflicht?.verantwortlich ?? []}
              frequenz={detail?.pflicht?.frequenz ?? ""}
              ersteFaelligkeit={detail?.pflicht?.erste_faelligkeit ?? null}
              nachweis={detail?.pflicht?.nachweis ?? null}
              readinessQbRefs={detail?.readiness_qb_refs ?? []}
            />
          </KapitelKarte>

          <KapitelKarte
            icon="💡"
            title="Warum gilt das für Sie?"
            open={openKapitel.has("warum")}
            onToggle={() => toggleKapitel("warum")}
          >
            <TabInferenz
              begruendung={pflicht.inferenz_begruendung}
              abgeleiteterStatus={pflicht.status}
              profilUnvollstaendig={pflicht.profil_unvollstaendig}
              geltungsbereich={detail?.geltungsbereich ?? null}
            />
          </KapitelKarte>

          <KapitelKarte
            icon="📄"
            title="Passende Vorlagen"
            count={templatesCount}
            open={openKapitel.has("vorlagen")}
            onToggle={() => toggleKapitel("vorlagen")}
          >
            <TabTemplates
              templates={detail?.templates ?? []}
              generatorVorlagen={detail?.generator_vorlagen ?? []}
              vorlagenHinweis={detail?.vorlagen_hinweis ?? null}
            />
          </KapitelKarte>

          <KapitelKarte
            icon="⚖️"
            title="Quelle & Sanktion"
            open={openKapitel.has("recht")}
            onToggle={() => toggleKapitel("recht")}
          >
            {detail?.quelle && (
              <div className="mb-4">
                <QuelleBox
                  gesetz={detail.quelle.gesetz}
                  paragraph={detail.quelle.paragraph}
                  link={detail.quelle.link}
                  abgerufen={detail.quelle.abgerufen}
                  lokalKopie={detail.quelle.lokal_kopie}
                  fundstelle={detail.quelle.fundstelle_in_quelle}
                  fassung={detail.quelle.fassung}
                  verifiziertAm={detail.verifiziert_am}
                />
              </div>
            )}
            <TabSanktion sanktion={detail?.sanktion ?? null} />
          </KapitelKarte>

          <KapitelKarte
            icon="🔗"
            title="Verwandte Pflichten"
            count={crossRefs.length}
            open={openKapitel.has("verwandte")}
            onToggle={() => toggleKapitel("verwandte")}
          >
            <TabCrossRefs
              refs={crossRefs}
              onSwitchPflicht={onSwitchPflicht}
              relevantIds={relevantIds}
            />
          </KapitelKarte>

          <KapitelKarte
            icon="🤝"
            title="Delegieren & Notizen"
            open={openKapitel.has("aktionen")}
            onToggle={() => toggleKapitel("aktionen")}
          >
            <section>
              <h3 className="mb-2 text-sm font-semibold text-petrol-800">
                An Mitarbeiter:in delegieren
              </h3>
              <p className="mb-2 text-xs text-gray-500">
                Generiert einen Self-Service-Upload-Link (gültig 14 Tage). Die
                MA lädt den Nachweis ohne Login hoch — Sie bestätigen ihn im
                Cockpit.
              </p>
              <DelegationButton
                pflichtId={pflicht.id}
                pflichtTitel={pflicht.titel}
              />
            </section>
            <section className="mt-6">
              <h3 className="mb-2 text-sm font-semibold text-petrol-800">
                Sprachnotiz
              </h3>
              <p className="mb-2 text-xs text-gray-500">
                Kurz aufnehmen, transkribieren lassen und als datierte
                Protokoll-Notiz an diese Pflicht anhängen.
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
          </KapitelKarte>

          <KapitelKarte
            icon="🕘"
            title="Verlauf"
            count={auditCount}
            open={openKapitel.has("verlauf")}
            onToggle={() => toggleKapitel("verlauf")}
          >
            <TabAuditHistory
              history={history}
              loading={historyLoading}
              error={historyError}
            />
          </KapitelKarte>

          {isAdmin && (
            <KapitelKarte
              icon="🧪"
              title="Recherche-Notiz (intern)"
              open={openKapitel.has("notiz")}
              onToggle={() => toggleKapitel("notiz")}
            >
              <TabRechercheNotiz notiz={detail?.recherche_notiz ?? null} />
            </KapitelKarte>
          )}

          {isAdmin && (
            <KapitelKarte
              icon="🔬"
              title="Inferenz-Trace (intern)"
              open={openKapitel.has("trace")}
              onToggle={() => toggleKapitel("trace")}
            >
              <InferenzTraceTab pflichtId={pflicht.id} />
            </KapitelKarte>
          )}
        </div>
      </aside>
    </div>
  );
}
