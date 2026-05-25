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
import { SiegelCard } from "@/components/seal/SiegelCard";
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

// ─── QB Score card ────────────────────────────────────────────────────────────

const STATUS_DISPLAY_ORDER = [
  "A", "B", "C", "D",
  "ja", "nein", "tnz",
  "erfuellt", "teilweise", "nicht_zutreffend",
  "entfaellt", "offen",
];

function cardBorder(tone: StatusTone): string {
  return tone === "gruen"
    ? "border-green-300"
    : tone === "gelb"
    ? "border-yellow-300"
    : tone === "orange"
    ? "border-orange-300"
    : tone === "rot"
    ? "border-red-300"
    : "border-gray-200";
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

function TopGapItem({ gap, qbKey, assessmentId }: { gap: GapItem; qbKey: string; assessmentId: number }) {
  const tone = statusTone(gap.status);
  return (
    <Link
      href={`/readiness/${assessmentId}/bestandsaufnahme`}
      className="flex items-start gap-3 p-3 bg-white border border-gray-200 rounded-lg hover:border-petrol-500 hover:shadow-sm transition-all"
    >
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-0.5 flex-wrap">
          {/* Farbiges QB-Badge zur schnellen Zuordnung (#75) */}
          <span className={`inline-flex items-center px-1.5 py-0.5 rounded text-xs font-semibold shrink-0 ${TONE_CHIP_CLASS[tone]}`}>
            {qbKey}
          </span>
          <span className="text-xs font-mono text-gray-400 shrink-0">{gap.item_code}</span>
        </div>
        <p className="text-sm text-gray-800 line-clamp-2 leading-snug">{gap.text}</p>
        {gap.evidence_hint && (
          <p className="text-xs text-amber-700 mt-1 line-clamp-1">
            <span className="font-medium">Nachweis:</span> {gap.evidence_hint}
          </p>
        )}
      </div>
      <svg
        className="w-4 h-4 text-gray-400 shrink-0 mt-0.5"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
        strokeWidth={2}
      >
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
          {/* Overall progress — Selbsteinschätzungs-Fortschritt (KEINE Qualitätsnote) */}
          <Card>
            <CardBody className="p-6">
              <div className="flex flex-col sm:flex-row items-start sm:items-center gap-6">
                <div className="shrink-0 flex flex-col items-center gap-2">
                  <div className="w-24 h-24 rounded-full border-4 border-gray-300 flex items-center justify-center bg-gray-50">
                    <span className="text-2xl font-bold tabular-nums text-gray-700">
                      {assessment.overall_score !== null && assessment.overall_score !== undefined
                        ? `${Math.round(assessment.overall_score * 100)}%`
                        : assessment.total_items > 0
                        ? `${Math.round((assessment.total_answered / assessment.total_items) * 100)}%`
                        : "0%"}
                    </span>
                  </div>
                  <span className="text-xs font-semibold text-gray-700 text-center max-w-[7rem] leading-tight">
                    Bearbeitungsstand
                  </span>
                  <span className="text-[11px] text-gray-500 text-center max-w-[8rem] leading-tight">
                    Anteil beantworteter Fragen – keine Qualitätsnote
                  </span>
                </div>
                <div className="flex-1 w-full space-y-4">
                  {/* Ermutigung + Fortschrittsbalken (Blau→Grün) */}
                  <div>
                    <p className="text-sm font-semibold text-gray-800">
                      {encouragement(pctOf(assessment))}
                    </p>
                    <div className="mt-2 h-2.5 w-full bg-gray-100 rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-petrol-500 to-green-500 transition-all duration-500"
                        style={{ width: `${Math.max(pctOf(assessment), 2)}%` }}
                      />
                    </div>
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-sm">
                    <div className="bg-gray-50 rounded-lg p-3">
                      <p className="text-xs text-gray-500 uppercase tracking-wide font-medium">
                        Fragen gesamt
                      </p>
                      <p className="text-xl font-bold text-gray-800 mt-1">
                        {assessment.total_items}
                      </p>
                    </div>
                    <div className="bg-gray-50 rounded-lg p-3">
                      <p className="text-xs text-gray-500 uppercase tracking-wide font-medium">
                        Beantwortet
                      </p>
                      <p className="text-xl font-bold text-gray-800 mt-1">
                        {assessment.total_answered}
                      </p>
                    </div>
                    <div className="bg-gray-50 rounded-lg p-3">
                      <p className="text-xs text-gray-500 uppercase tracking-wide font-medium">
                        Status
                      </p>
                      <p className="text-sm font-semibold text-gray-800 mt-1">
                        {assessment.status === "in_progress"
                          ? "In Bearbeitung"
                          : assessment.status === "completed"
                          ? "Abgeschlossen"
                          : "Archiviert"}
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </CardBody>
          </Card>

          {/* Freundlicher Hinweis statt Warnton */}
          <Alert
            tone="info"
            title="Gut zu wissen"
            icon={
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            }
          >
            Diese Übersicht ist Ihre persönliche Vorbereitung. Die verbindliche A–D-Bewertung
            trifft später der Medizinische Dienst direkt vor Ort – anhand einzelner versorgter
            Personen, nicht allein anhand der Unterlagen.
          </Alert>

          {/* PDF-Download + Nächste Aktion / CTA */}
          <div className="bg-petrol-50 rounded-xl border border-petrol-200 p-5">
            <div className="flex flex-col sm:flex-row sm:items-center gap-4">
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-petrol-800">
                  {assessment.total_answered} von {assessment.total_items} Prüfpunkten bearbeitet
                </p>
                {assessment.total_items > 0 && (
                  <div className="mt-2 h-2 bg-white rounded-full overflow-hidden">
                    <div
                      className="h-full bg-petrol-500 rounded-full transition-all"
                      style={{
                        width: `${Math.round(
                          (assessment.total_answered / assessment.total_items) * 100
                        )}%`,
                      }}
                    />
                  </div>
                )}
                {gaps && gaps.total_gaps > 0 && (
                  <p className="text-xs text-petrol-700 mt-1.5">
                    {gaps.total_gaps} {gaps.total_gaps === 1 ? "offene Lücke" : "offene Lücken"} identifiziert
                  </p>
                )}
              </div>
              <div className="shrink-0 flex flex-wrap gap-2">
                {/* PDF-Download */}
                <Button
                  variant="secondary"
                  onClick={handleDownloadPdf}
                  disabled={downloadingPdf}
                  loading={downloadingPdf}
                  leftIcon={
                    downloadingPdf ? undefined : (
                      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                      </svg>
                    )
                  }
                >
                  Readiness-Report (PDF)
                </Button>
                {/* CTA */}
                <ButtonLink
                  href={`/readiness/${assessment.id}/bestandsaufnahme`}
                  rightIcon={
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                    </svg>
                  }
                >
                  Readiness-Check fortsetzen
                </ButtonLink>
              </div>
            </div>
            {pdfError && (
              <div className="mt-3">
                <Alert tone="error">{pdfError}</Alert>
              </div>
            )}
          </div>

          {/* Top-3 offene Lücken — nach Dringlichkeit sortiert (#75) */}
          {topGaps.length > 0 && (
            <div>
              <h2 className="text-base font-semibold text-gray-700 mb-3">
                Dringendste Lücken
              </h2>
              <div className="space-y-2">
                {topGaps.map(({ gap, qbKey }) => (
                  <TopGapItem key={gap.item_id} gap={gap} qbKey={qbKey} assessmentId={assessment.id} />
                ))}
              </div>
              {/* CTA als gut sichtbarer, vollbreiter Sekundär-Button (#75) */}
              <ButtonLink
                href={`/readiness/${assessment.id}/luecken`}
                variant="secondary"
                className="w-full mt-3 justify-center"
                rightIcon={
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                  </svg>
                }
              >
                Alle Lücken anzeigen
              </ButtonLink>
            </div>
          )}

          {/* QB cards */}
          {qbEntries.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <h2 className="text-base font-semibold text-gray-700">
                  Qualitätsbereiche im Überblick
                </h2>
                <InfoTooltip text={GLOSSARY.QB} />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {qbEntries.map(([qbKey, detail]) => (
                  <QbCard
                    key={qbKey}
                    qbKey={qbKey}
                    score={detail}
                    assessmentId={assessment.id}
                    pruefteil={pruefteil}
                  />
                ))}
              </div>
            </div>
          )}

          {/* QM-Prüfsiegel (#18) */}
          <SiegelCard />
        </>
      )}

      {/* Quick links — immer sichtbar */}
      <div>
        <h2 className="text-base font-semibold text-gray-700 mb-3">
          Schnellzugriff
        </h2>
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
    </div>
  );
}
