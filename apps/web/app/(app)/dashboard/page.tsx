"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, apiBlob, ApiRequestError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { InfoTooltip } from "@/components/ui/InfoTooltip";
import { PageHeader, Card, CardBody, Button, ButtonLink, Badge, Alert, Spinner } from "@/components/ui";
import { EmailVerifyBanner } from "@/components/ui/EmailVerifyBanner";
import { WelcomeCard } from "@/components/onboarding/WelcomeCard";
import { HeuteWaechter } from "@/components/cockpit/HeuteWaechter";
import { WeiterbildungsAlertsBanner } from "@/components/cockpit/WeiterbildungsAlertsBanner";
import { SiegelCard } from "@/components/seal/SiegelCard";
import { ProgressRing } from "@/components/illustrations/ProgressRing";
import { GrowthPlant, plantStage } from "@/components/illustrations/GrowthPlant";
import type { AssessmentDetail, AssessmentListItem, GapsResponse, GapItem, QbScoreDetail, Pruefteil, Org } from "@/lib/types";
import { qbInfo, statusTone, ampelTone, statusShortLabel, TONE_CHIP_CLASS, type StatusTone } from "@/lib/qb-labels";
import { GLOSSARY } from "@/lib/glossary";

// ─── Quick-Link card ──────────────────────────────────────────────────────────

function QuickLink({
  href,
  title,
  description,
  icon,
}: {
  href: string;
  title: string;
  description: string;
  icon: React.ReactNode;
}) {
  return (
    <Link
      href={href}
      className="block bg-white rounded-lg border border-gray-200 p-5 hover:border-petrol-500 hover:shadow-sm transition-all group"
    >
      <div className="flex items-start gap-4">
        <div className="w-10 h-10 rounded-lg bg-petrol-50 flex items-center justify-center text-petrol-700 group-hover:bg-petrol-500 group-hover:text-white transition-colors flex-shrink-0">
          {icon}
        </div>
        <div>
          <p className="font-semibold text-gray-800 text-sm">{title}</p>
          <p className="text-xs text-gray-500 mt-0.5">{description}</p>
        </div>
      </div>
    </Link>
  );
}

// ─── Schnellzugriff-Zeile (Design-Refresh: Icon-Kachel + Titel + Sublabel) ──────

function qaInner(title: string, description: string, icon: React.ReactNode, cta?: boolean) {
  return (
    <>
      <span className={`grid h-10 w-10 flex-none place-items-center rounded-[10px] ${cta ? "bg-white/20 text-white" : "bg-petrol-50 text-petrol-700"}`}>
        {icon}
      </span>
      <span className="min-w-0 text-left">
        <b className={`block text-sm font-semibold ${cta ? "text-white" : "text-gray-700"}`}>{title}</b>
        <small className={`text-xs ${cta ? "text-white/85" : "text-gray-500"}`}>{description}</small>
      </span>
    </>
  );
}

function QaLink({
  href,
  title,
  description,
  icon,
  cta,
}: {
  href: string;
  title: string;
  description: string;
  icon: React.ReactNode;
  cta?: boolean;
}) {
  return (
    <Link
      href={href}
      className={`flex items-center gap-3 rounded-xl border p-3.5 transition-all ${
        cta ? "border-cta bg-cta hover:bg-cta-hover" : "border-gray-200 bg-white hover:border-cta hover:shadow-sm"
      }`}
    >
      {qaInner(title, description, icon, cta)}
    </Link>
  );
}

function QaButton({
  onClick,
  title,
  description,
  icon,
  loading,
}: {
  onClick: () => void;
  title: string;
  description: string;
  icon: React.ReactNode;
  loading?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={loading}
      className="flex items-center gap-3 rounded-xl border border-gray-200 bg-white p-3.5 text-left transition-all hover:border-cta hover:shadow-sm disabled:opacity-60"
    >
      {qaInner(loading ? "Wird erstellt …" : title, description, icon)}
    </button>
  );
}

// ─── QB Score card ────────────────────────────────────────────────────────────

const STATUS_DISPLAY_ORDER = [
  "A", "B", "C", "D",
  "ja", "nein", "tnz",
  "erfuellt", "teilweise", "nicht_zutreffend",
  "entfaellt", "offen",
];

/** Oben farbig akzentuierte Karte (Design-Refresh: 3px Top-Border je Ampel). */
function cardBorder(tone: StatusTone): string {
  const top =
    tone === "gruen"
      ? "border-t-ampel-gruen"
      : tone === "gelb"
      ? "border-t-ampel-gelb"
      : tone === "orange"
      ? "border-t-ampel-orange"
      : tone === "rot"
      ? "border-t-ampel-rot"
      : "border-t-gray-300";
  return `border-gray-200 border-t-[3px] ${top}`;
}

/** Kurz-Verteilungstext analog zu QbTabs. */
function distributionSummary(score: QbScoreDetail): string {
  const c = score.counts ?? {};
  const sum = (...keys: string[]) => keys.reduce((acc, k) => acc + (c[k] ?? 0), 0);

  if (score.bewertungstyp === "binaer") {
    const ja = sum("ja", "erfuellt");
    const relevant = score.items_total - sum("tnz", "nicht_zutreffend", "entfaellt");
    return relevant > 0 ? `${ja}/${relevant} ja` : "—";
  }
  if (score.bewertungstyp === "freitext") {
    return score.vollstaendig ? "bearbeitet" : "teils offen";
  }
  return "";
}

/** Farbiges A/B/C/D-Notenabzeichen (A grün, B gelb, C orange, D rot). */
function gradeBadgeClass(grade: string): string {
  switch (grade) {
    case "A": return "bg-green-100 text-green-700";
    case "B": return "bg-yellow-100 text-yellow-700";
    case "C": return "bg-orange-100 text-orange-700";
    case "D": return "bg-red-100 text-red-700";
    default:  return "bg-gray-100 text-gray-500";
  }
}

/** Bearbeitungsstand in Prozent (Anteil beantworteter Fragen). */
function pctOf(a: AssessmentDetail): number {
  if (a.overall_score !== null && a.overall_score !== undefined) return Math.round(a.overall_score * 100);
  if (a.total_items > 0) return Math.round((a.total_answered / a.total_items) * 100);
  return 0;
}

/** Ermutigende, von der Quote abhängige Zeile – damit das Ausfüllen Freude macht. */
function encouragement(pct: number): string {
  if (pct >= 100) return "Großartig – Sie haben alle Fragen bearbeitet! 🎉";
  if (pct >= 67) return "Fast geschafft – nur noch ein kleiner Rest!";
  if (pct >= 34) return "Sie sind auf einem guten Weg – weiter so!";
  if (pct >= 1) return "Ein guter Anfang ist gemacht – dranbleiben lohnt sich!";
  return "Lassen Sie uns starten – die erste Frage ist die wichtigste.";
}

function QbCard({
  qbKey,
  score,
  assessmentId,
  pruefteil,
}: {
  qbKey: string;
  score: QbScoreDetail;
  assessmentId: number;
  pruefteil: Pruefteil;
}) {
  const info = qbInfo(qbKey, pruefteil);
  const counts = score.counts ?? {};
  const chips = STATUS_DISPLAY_ORDER.filter((k) => counts[k]);
  // #73: Ein QB ohne jede beantwortete Frage ist „unberührt" → grau/„noch nicht
  // bewertet", nie gelb/„In Arbeit". items_answered ist das maßgebliche Signal
  // (statt nur leerer counts), damit auch ein binär-QB mit 0 Antworten nicht über
  // eine lokale Ableitung gelb wird.
  const isUnscored = score.items_answered === 0 || chips.length === 0;
  // 4-stufige A/B/C/D-Treue (#23): ABCD-Kacheln nach worst färben, damit C (orange,
  // Defizit mit Risiko) ≠ D (rot, eingetretener Schaden) — deckungsgleich mit
  // QbTabs, Item-Chips und Report-PDF. binär/freitext nutzen weiter die kanonische
  // Ampel (behält den K3-Fix „binär-grau trotz Ja"). Unberührt → immer grau.
  const tone = isUnscored
    ? "grau"
    : score.bewertungstyp === "ABCD" && score.worst
    ? statusTone(score.worst)
    : ampelTone(score.ampel);
  const summary = distributionSummary(score);
  const grade = score.bewertungstyp === "ABCD" ? score.worst ?? null : null;

  return (
    <Link
      href={`/readiness/${assessmentId}/bestandsaufnahme#qb-${qbKey}`}
      className={`bg-white rounded-xl border p-4 flex flex-col gap-3 hover:border-petrol-500 hover:shadow-md transition-all ${cardBorder(tone)}`}
    >
      <div className="flex items-start gap-3">
        <span className="text-2xl leading-none shrink-0" aria-hidden>{info.icon}</span>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-gray-800 leading-snug">{info.friendly}</p>
          <p className="text-[11px] text-gray-500 leading-snug mt-0.5">{info.official}</p>
        </div>
        {grade && (
          <span className={`shrink-0 w-7 h-7 rounded-full flex items-center justify-center text-sm font-bold ${gradeBadgeClass(grade)}`}>
            {grade}
          </span>
        )}
      </div>
      {isUnscored ? (
        <span className="text-xs text-gray-400">Noch nicht bewertet</span>
      ) : score.bewertungstyp === "ABCD" ? (
        <div className="flex flex-wrap gap-1">
          {chips.map((k) => (
            <span
              key={k}
              className={`inline-flex items-center text-[11px] font-medium px-1.5 py-0.5 rounded ${TONE_CHIP_CLASS[statusTone(k)]} ${
                k === score.worst ? "ring-1 ring-current" : ""
              }`}
            >
              {counts[k]}× {statusShortLabel(k)}
            </span>
          ))}
        </div>
      ) : (
        <div className="flex items-center justify-between">
          <span
            className={`inline-flex items-center gap-1.5 text-xs font-medium px-2 py-0.5 rounded ${TONE_CHIP_CLASS[tone]}`}
          >
            <span className={`w-2 h-2 rounded-full ${tone === "gruen" ? "bg-ampel-gruen" : tone === "rot" ? "bg-ampel-rot" : "bg-gray-400"}`} />
            {summary}
          </span>
        </div>
      )}
    </Link>
  );
}

// ─── Top-3-Lücken Mini-Liste ──────────────────────────────────────────────────

/**
 * Dringlichkeits-Rang einer Lücke (#75): D/nein zuerst (eingetretener Schaden),
 * dann C (Defizit mit Risiko), dann offen, zuletzt B/teilweise (Hinweis).
 * Kleinere Zahl = dringender.
 */
function gapSeverityRank(status: string): number {
  switch (status) {
    case "D":
    case "nein":
      return 0;
    case "C":
      return 1;
    case "offen":
      return 2;
    case "B":
    case "teilweise":
      return 3;
    default:
      return 4;
  }
}

/** Dringlichkeits-Label + Farben einer Lücke (Design-Refresh: KRITISCH/WICHTIG/HINWEIS). */
function gapSeverity(status: string): { label: string; pill: string; border: string } {
  switch (gapSeverityRank(status)) {
    case 0:
      return { label: "Kritisch", pill: "bg-ampel-rot text-white", border: "border-l-ampel-rot" };
    case 1:
      return { label: "Wichtig", pill: "bg-ampel-orange text-white", border: "border-l-ampel-orange" };
    case 3:
      return { label: "Hinweis", pill: "bg-ampel-gelb text-white", border: "border-l-ampel-gelb" };
    default:
      return { label: "Offen", pill: "bg-petrol-600 text-white", border: "border-l-petrol-300" };
  }
}

function TopGapItem({ gap, qbKey, assessmentId }: { gap: GapItem; qbKey: string; assessmentId: number }) {
  const tone = statusTone(gap.status);
  const sev = gapSeverity(gap.status);
  return (
    <Link
      href={`/readiness/${assessmentId}/bestandsaufnahme`}
      className={`flex items-start gap-3 p-3.5 bg-white border border-gray-200 ${sev.border} border-l-4 rounded-xl hover:shadow-md transition-all`}
    >
      <span className={`shrink-0 inline-flex items-center px-1.5 py-0.5 rounded text-xs font-bold ${TONE_CHIP_CLASS[tone]}`}>
        {qbKey}
      </span>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1 flex-wrap">
          <span className={`inline-block text-[0.66rem] font-extrabold uppercase tracking-wide px-1.5 py-0.5 rounded ${sev.pill}`}>
            {sev.label}
          </span>
          <span className="text-xs font-mono text-gray-400">{gap.item_code}</span>
        </div>
        <p className="text-sm text-gray-800 line-clamp-2 leading-snug">{gap.text}</p>
        {gap.evidence_hint && (
          <p className="text-xs text-amber-700 mt-1 line-clamp-1">
            <span className="font-medium">Nachweis:</span> {gap.evidence_hint}
          </p>
        )}
      </div>
      <svg className="w-4 h-4 text-gray-300 shrink-0 self-center" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
      </svg>
    </Link>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function DashboardPage() {
  const { user } = useAuth();
  const [assessment, setAssessment] = useState<AssessmentDetail | null>(null);
  const [gaps, setGaps] = useState<GapsResponse | null>(null);
  const [pruefteil, setPruefteil] = useState<Pruefteil>("1a");
  const [org, setOrg] = useState<Org | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [pdfError, setPdfError] = useState<string | null>(null);

  useEffect(() => {
    async function loadOrCreateAssessment() {
      try {
        // 1. Try to get existing assessments
        const list = await apiFetch<AssessmentListItem[]>(
          "/api/readiness/assessments"
        );

        let assessmentId: number;

        if (list.length > 0) {
          // Use the most recently updated in-progress assessment, or fallback to first
          const inProgress = list.filter((a) => a.status === "in_progress");
          const target = inProgress.length > 0 ? inProgress[0] : list[0];
          assessmentId = target.id;
        } else {
          // 2. No assessments exist — create one automatically
          const created = await apiFetch<AssessmentListItem>(
            "/api/readiness/assessments",
            {
              method: "POST",
              body: JSON.stringify({ title: "Readiness-Assessment" }),
            }
          );
          assessmentId = created.id;
        }

        // 3. Load full detail + gaps + Org (Prüfteil, Stammdaten) in parallel
        const [detail, gapsData, orgData] = await Promise.all([
          apiFetch<AssessmentDetail>(`/api/readiness/assessments/${assessmentId}`),
          apiFetch<GapsResponse>(`/api/readiness/assessments/${assessmentId}/gaps`).catch(() => null),
          apiFetch<Org>(`/api/org`).catch(() => null),
        ]);
        setAssessment(detail);
        setGaps(gapsData);
        setOrg(orgData);
        if (orgData?.pruefteil) setPruefteil(orgData.pruefteil);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Fehler beim Laden.");
      } finally {
        setLoading(false);
      }
    }

    loadOrCreateAssessment();
  }, []);

  async function handleDownloadPdf() {
    if (!assessment) return;
    setDownloadingPdf(true);
    setPdfError(null);
    try {
      const { blob, filename } = await apiBlob(
        `/api/readiness/assessments/${assessment.id}/report.pdf`
      );
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (e) {
      setPdfError(
        e instanceof ApiRequestError
          ? e.detail
          : e instanceof Error
          ? e.message
          : "Fehler beim Download."
      );
    } finally {
      setDownloadingPdf(false);
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-petrol-600">
        <Spinner size={32} />
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-5xl mx-auto">
        <Alert tone="error">{error}</Alert>
      </div>
    );
  }

  const isFresh = assessment !== null && assessment.total_answered === 0;

  const qbEntries = assessment
    ? Object.entries(assessment.qb_scores).sort(([a], [b]) => a.localeCompare(b))
    : [];

  // Top-3 Lücken nach Dringlichkeit (#75): D vor C vor offen, jede mit QB-Zuordnung.
  const topGaps: { gap: GapItem; qbKey: string }[] = [];
  if (gaps && gaps.total_gaps > 0) {
    const allGaps = Object.entries(gaps.gaps_by_qb).flatMap(([qbKey, items]) =>
      items.map((gap) => ({ gap, qbKey }))
    );
    allGaps.sort((a, b) => gapSeverityRank(a.gap.status) - gapSeverityRank(b.gap.status));
    topGaps.push(...allGaps.slice(0, 3));
  }

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      {/* Page header */}
      <PageHeader
        title={
          <span className="inline-flex items-center gap-2">
            {user?.first_name ? `Schön, dass Sie da sind, ${user.first_name}!` : "Willkommen zurück!"}
            <InfoTooltip text={GLOSSARY.QPR} className="text-gray-400" />
          </span>
        }
        description={
          <span className="inline-flex items-center gap-1">
            Hier behalten Sie Ihre Vorbereitung auf die
            <span className="inline-flex items-center gap-1">
              MD-Qualitätsprüfung
              <InfoTooltip text={GLOSSARY.MDPruefung} />
            </span>
            im Blick – Schritt für Schritt.
          </span>
        }
        className="mb-0"
      />

      {/* ── E-Mail-Verifikation (sanftes Gate fürs Hochladen echter Daten) ── */}
      {user && user.verified_email === false && (
        <EmailVerifyBanner verified={false} email={user.email} />
      )}

      {/* ── Stammdaten-Nudge (#57): dezenter Hinweis wenn Anschrift fehlt ── */}
      {org !== null && !org.street && (
        <div className="flex items-start gap-3 rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-900">
          <svg
            aria-hidden="true"
            className="mt-0.5 h-5 w-5 shrink-0 text-blue-400"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <p className="leading-relaxed">
            <span className="font-semibold">Tipp: Adresse &amp; IK-Nummer fehlen noch.&nbsp;</span>
            Ohne sie erscheinen auf dem Deckblatt Ihrer Prüfungsmappe Platzhalter.{" "}
            <Link
              href="/konto?tab=organisation"
              className="font-medium underline underline-offset-2 hover:text-blue-700 transition-colors"
            >
              Jetzt im Organisationsprofil eintragen →
            </Link>
          </p>
        </div>
      )}

      {/* ── Issue #256: Express-CTA fuer Erst-Nutzer ohne Daten ──
          Wenn das Assessment noch frisch ist (= Inhaber hat noch nichts
          beantwortet), bieten wir prominent den Express-Pfad an. Drip-Default
          bleibt: Wer nichts klickt, geht weiter durch den Normal-Wizard. */}
      {isFresh && (
        <Link
          href="/onboarding/express"
          className="flex items-center gap-4 rounded-xl border border-amber-300 bg-gradient-to-r from-amber-50 to-petrol-50 px-5 py-4 hover:border-petrol-500 hover:shadow-sm transition-all"
        >
          <span className="grid h-12 w-12 flex-none place-items-center rounded-xl bg-amber-100 text-2xl">
            ⚡
          </span>
          <span className="min-w-0 flex-1">
            <b className="block text-sm font-bold text-petrol-900">
              Morgen steht eine MD-Pruefung an? Express-Setup in 15-20 Minuten
            </b>
            <small className="block text-xs text-petrol-700/80 mt-0.5">
              Nur die wichtigsten Stammdaten + Tier-A-Bestaetigung — ohne den
              vollen Profil-Wizard durchzuklicken.
            </small>
          </span>
          <svg className="w-5 h-5 text-petrol-600 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
          </svg>
        </Link>
      )}

      {/* ── First-Run-Willkommen (einmalig, dismissible) ── */}
      {isFresh && user && assessment && (
        <WelcomeCard
          assessmentId={assessment.id}
          orgId={user.org_id}
          userId={user.id}
        />
      )}

      {/* ── Fristen-Wächter: der ruhige Morgenblick „heute alles grün" (#14) ── */}
      {!isFresh && <HeuteWaechter />}

      {/* ── Weiterbildungs-Alerts: bald ablaufende Pflicht-Schulungen (#275) ── */}
      {!isFresh && <WeiterbildungsAlertsBanner />}

      {/* ── Frisches Assessment: motivierende Leeransicht ── */}
      {isFresh && (
        <div className="bg-petrol-50 rounded-xl border border-petrol-200 p-8 flex flex-col items-center text-center gap-4">
          <div className="w-14 h-14 rounded-full bg-white flex items-center justify-center shadow-sm">
            <svg className="w-7 h-7 text-petrol-700" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <div>
            <p className="text-lg font-semibold text-petrol-800">
              Willkommen bei Ihrem Readiness-Check
            </p>
            <p className="text-sm text-petrol-700/80 mt-1 max-w-md">
              Beantworten Sie in der geführten Bestandsaufnahme sachliche Fragen zu Ihrem
              Ist-Stand – kein Selbst-Benoten. Daraus ermitteln wir Ihren Vorbereitungsstand
              und passende nächste Schritte.
            </p>
          </div>
          <ButtonLink
            href={`/readiness/${assessment!.id}/bestandsaufnahme`}
            size="lg"
            rightIcon={
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
              </svg>
            }
          >
            Bestandsaufnahme starten
          </ButtonLink>
        </div>
      )}

      {/* ── Assessments mit Daten: Score + Widgets ── */}
      {!isFresh && assessment && (
        <>
          {/* ── Hero: Bearbeitungsstand-Ring + Fortschritts-Pflanze (#109) ── */}
          {(() => {
            const pct = pctOf(assessment);
            const stage = plantStage(pct);
            const plantCaption =
              stage === 100
                ? "Geschafft – Ihre Mappe blüht! 🌸"
                : stage >= 75
                ? "Fast ausgewachsen – weiter so!"
                : stage >= 50
                ? "Wächst kräftig 🌿"
                : stage >= 25
                ? "Erste Triebe – dranbleiben!"
                : "Frisch gesät – los geht's!";
            return (
              <div className="grid grid-cols-1 gap-5 lg:grid-cols-[1.35fr_1fr]">
                <Card>
                  <CardBody className="flex flex-col items-center gap-6 p-6 sm:flex-row sm:items-center">
                    <ProgressRing percent={pct} className="shrink-0" />
                    <div className="min-w-0">
                      <h2 className="text-lg font-extrabold text-petrol-900">{encouragement(pct)}</h2>
                      <p className="mt-1.5 max-w-[36ch] text-sm leading-relaxed text-gray-500">
                        Sie haben {assessment.total_answered} von {assessment.total_items} Prüfpunkten
                        bearbeitet. Ihr Bearbeitungsstand ist keine Qualitätsnote – die A–D-Bewertung
                        trifft später der Medizinische Dienst vor Ort.
                      </p>
                      <div className="mt-3.5 h-2 w-full overflow-hidden rounded-full bg-gray-100">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-petrol-500 to-green-500 transition-all duration-500"
                          style={{ width: `${Math.max(pct, 2)}%` }}
                        />
                      </div>
                      <p className="mt-1.5 text-xs text-gray-500">
                        {assessment.total_answered} / {assessment.total_items} Prüfpunkte
                        {gaps && gaps.total_gaps > 0
                          ? ` · ${gaps.total_gaps} offene ${gaps.total_gaps === 1 ? "Lücke" : "Lücken"} identifiziert`
                          : ""}
                      </p>
                    </div>
                  </CardBody>
                </Card>
                <Card className="bg-gradient-to-b from-white to-petrol-50">
                  <CardBody className="flex h-full flex-col items-center justify-center p-5 text-center">
                    <GrowthPlant progress={pct} size={150} sway />
                    <p className="mt-2 text-sm font-bold text-petrol-900">{plantCaption}</p>
                    <p className="mt-0.5 text-xs text-gray-500">wächst mit Ihrem Bearbeitungsstand</p>
                  </CardBody>
                </Card>
              </div>
            );
          })()}

          {/* QB-Überblick — eine Reihe à 5 Karten (Top-Border je Ampel, #109) */}
          {qbEntries.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <h2 className="text-base font-bold text-gray-700">Qualitätsbereiche im Überblick</h2>
                <InfoTooltip text={GLOSSARY.QB} />
              </div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-5">
                {qbEntries.map(([qbKey, detail]) => (
                  <QbCard key={qbKey} qbKey={qbKey} score={detail} assessmentId={assessment.id} pruefteil={pruefteil} />
                ))}
              </div>
            </div>
          )}

          {/* Dringendste Lücken + Schnellzugriff (#109) */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-[1.5fr_1fr]">
            <div>
              <h2 className="mb-3 text-base font-bold text-gray-700">Dringendste Lücken</h2>
              {topGaps.length > 0 ? (
                <>
                  <div className="space-y-2.5">
                    {topGaps.map(({ gap, qbKey }) => (
                      <TopGapItem key={gap.item_id} gap={gap} qbKey={qbKey} assessmentId={assessment.id} />
                    ))}
                  </div>
                  <ButtonLink
                    href={`/readiness/${assessment.id}/luecken`}
                    variant="secondary"
                    className="mt-3 w-full justify-center"
                    rightIcon={
                      <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                      </svg>
                    }
                  >
                    {gaps ? `Alle ${gaps.total_gaps} Lücken anzeigen` : "Alle Lücken anzeigen"}
                  </ButtonLink>
                </>
              ) : (
                <div className="flex items-center gap-3 rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-800">
                  <span className="text-xl">✓</span>
                  Aktuell keine offenen Lücken identifiziert – sehr gut!
                </div>
              )}
            </div>

            <div>
              <h2 className="mb-3 text-base font-bold text-gray-700">Schnellzugriff</h2>
              <div className="flex flex-col gap-2.5">
                <QaLink
                  href={`/readiness/${assessment.id}/bestandsaufnahme`}
                  cta
                  title="Readiness-Check fortsetzen"
                  description="Bestandsaufnahme weiterführen"
                  icon={
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round">
                      <path d="M13 9l3 3-3 3M3 12a9 9 0 1118 0 9 9 0 01-18 0z" />
                    </svg>
                  }
                />
                <QaButton
                  onClick={handleDownloadPdf}
                  loading={downloadingPdf}
                  title="Readiness-Report (PDF)"
                  description="Aktuellen Stand herunterladen"
                  icon={
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.6}>
                      <path d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                  }
                />
                <QaLink
                  href="/dokumente"
                  title="Prüfungsmappe"
                  description="Dokumente hochladen & verwalten"
                  icon={
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.6}>
                      <path d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                    </svg>
                  }
                />
                <QaLink
                  href="/ereignisse"
                  title="Ereignislog"
                  description="Ereignisse & Maßnahmen dokumentieren"
                  icon={
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.6}>
                      <path d="M12 9v2m0 4h.01M5.07 19h13.86c1.54 0 2.5-1.67 1.73-3L13.73 4c-.77-1.33-2.69-1.33-3.46 0L3.34 16c-.77 1.33.19 3 1.73 3z" />
                    </svg>
                  }
                />
              </div>
              {pdfError && (
                <div className="mt-3">
                  <Alert tone="error">{pdfError}</Alert>
                </div>
              )}
            </div>
          </div>

          {/* QM-Prüfsiegel (#18) */}
          <SiegelCard />
        </>
      )}

      {/* Schnellzugriff für die frische Leeransicht (sonst steckt er im Datenbereich) */}
      {isFresh && (
        <div>
          <h2 className="text-base font-bold text-gray-700 mb-3">Schnellzugriff</h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <QuickLink
              href="/readiness"
              title="Readiness-Check"
              description="Fragen beantworten und Ampelstatus ermitteln"
              icon={
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              }
            />
            <QuickLink
              href="/dokumente"
              title="Prüfungsmappe"
              description="Dokumente hochladen und verwalten"
              icon={
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                </svg>
              }
            />
            <QuickLink
              href="/ereignisse"
              title="Ereignislog"
              description="Ereignisse und Maßnahmen dokumentieren"
              icon={
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
              }
            />
          </div>
        </div>
      )}
    </div>
  );
}
