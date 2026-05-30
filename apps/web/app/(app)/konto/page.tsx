"use client";

import { useEffect, useId, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { apiFetch, apiUpload, ApiRequestError } from "@/lib/api";
import type {
  Org,
  User,
  OrgUpdateRequest,
  UserUpdateMe,
  MemberInviteRequest,
  UserRole,
  AgreementStatus,
  AgreementAcceptRequest,
  AgreementDocType,
  ImportVendor,
  StammdatenImportResult,
} from "@/lib/types";
import { DigestSettings } from "@/components/DigestSettings";
import { friendlyError } from "@/lib/errors";
import { roleLabel } from "@/lib/qb-labels";
import { TarifMatrix } from "@/components/ui/TarifMatrix";
import { BillingSection } from "@/components/billing/BillingSection";
import { EmailPrefsToggle } from "@/components/EmailPrefsToggle";
import { LogoUpload } from "@/components/LogoUpload";
import { SealOptInSection } from "@/components/seal/SealOptInSection";
import { UpgradeHint } from "@/components/ui/UpgradeHint";
import { hasCapability, isPaidTier } from "@/lib/capabilities";
import {
  PageHeader,
  Card,
  CardHeader,
  CardTitle,
  CardBody,
  Button,
  Field,
  Input,
  Textarea,
  Select,
  Alert,
  Badge,
  Spinner,
} from "@/components/ui";

// ─── Hilfsfunktionen ──────────────────────────────────────────────────────────

function fmtDate(iso: string | null): string {
  if (!iso) return "—";
  try {
    return new Intl.DateTimeFormat("de-DE", { dateStyle: "medium" }).format(
      new Date(iso)
    );
  } catch {
    return iso;
  }
}

// ─── Section wrapper (Card mit Titel) ─────────────────────────────────────────

function Section({
  id,
  title,
  description,
  children,
}: {
  id?: string;
  title: string;
  description?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <Card id={id} className="scroll-mt-6">
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        {description && <p className="mt-1 text-sm text-gray-500">{description}</p>}
      </CardHeader>
      <CardBody className="px-6 py-5">{children}</CardBody>
    </Card>
  );
}

// ─── Vollständigkeits-Pill an Block-Headern (Design-Refresh #135) ─────────────
// Rein presentational: leitet den Status aus den real vorhandenen Org-Feldern des
// Blocks ab (keine Daten-/Logikänderung). Wird neben dem jeweiligen <h3> gezeigt.

function CompletenessPill({ fields }: { fields: Array<string | boolean | null | undefined> }) {
  const filled = fields.filter(
    (f) => (typeof f === "boolean" ? f : f != null && String(f).trim() !== "")
  ).length;
  const total = fields.length;
  if (total === 0) return null;
  const complete = filled === total;
  const none = filled === 0;
  const cls = complete
    ? "border-green-200 bg-green-50 text-ampel-gruen"
    : none
    ? "border-gray-200 bg-gray-50 text-gray-500"
    : "border-amber-200 bg-amber-50 text-amber-800";
  const offen = total - filled;
  const status = complete
    ? "vollständig"
    : none
    ? "offen"
    : `${offen} Feld${offen === 1 ? "" : "er"} offen`;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-semibold ${cls}`}
    >
      <span aria-hidden="true">{complete ? "✓" : "•"}</span>
      {status}
    </span>
  );
}

// Wrapper für einen Block-Header mit optionaler Vollständigkeits-Pill.
function BlockHeader({
  title,
  pillFields,
}: {
  title: React.ReactNode;
  pillFields?: Array<string | boolean | null | undefined>;
}) {
  return (
    <div className="mb-3 flex items-center gap-2">
      <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider">{title}</h3>
      {pillFields && <CompletenessPill fields={pillFields} />}
    </div>
  );
}

// ─── Statusanzeige für gespeicherte Meldungen ─────────────────────────────────

function SaveMsg({ msg }: { msg: string | null }) {
  if (!msg) return null;
  const isError =
    msg.toLowerCase().includes("fehler") || msg.toLowerCase().includes("error");
  return (
    <span
      className={`text-sm ${isError ? "text-ampel-rot" : "text-green-700"}`}
      role="status"
      aria-live="polite"
    >
      {msg}
    </span>
  );
}

// ─── Vereinbarungs-Labels ─────────────────────────────────────────────────────

const AGR_LABELS: Record<AgreementDocType, { title: string; short: string }> = {
  avv: {
    title: "Auftragsverarbeitungs-Vereinbarung (AVV)",
    short: "AVV",
  },
  agb: {
    title: "Allgemeine Geschäftsbedingungen (AGB)",
    short: "AGB",
  },
  datenschutz: {
    title: "Datenschutzerklärung",
    short: "Datenschutz",
  },
};

// Platzhalter-Vertragstexte – werden durch echte Dokumente vom Backend ersetzt
const PLACEHOLDER_TEXTS: Record<AgreementDocType, string> = {
  avv: `AUFTRAGSVERARBEITUNGS-VEREINBARUNG gemäß Art. 28 DSGVO

1. Gegenstand und Dauer der Verarbeitung
Der Auftraggeber (die Organisation) beauftragt den Auftragnehmer (QPR-2026 / Fröhlich Dienste) mit der Verarbeitung personenbezogener Daten im Rahmen der Qualitätsprüfungs-Vorbereitung für ambulante Pflege- und Betreuungsdienste (Pflegebedürftige in der eigenen Häuslichkeit).

2. Art und Zweck der Verarbeitung
Verarbeitet werden Daten von Bewohnerinnen und Bewohnern sowie Mitarbeitenden der Einrichtung, soweit diese für die Vorbereitung auf Qualitätsprüfungen nach §§ 114 ff. SGB XI erforderlich sind.

3. Weisungsgebundenheit
Der Auftragnehmer verarbeitet personenbezogene Daten ausschließlich auf dokumentierte Weisung des Auftraggebers.

4. Technische und organisatorische Maßnahmen (TOM)
Der Auftragnehmer trifft geeignete technische und organisatorische Maßnahmen gemäß Art. 32 DSGVO zum Schutz der verarbeiteten Daten.

5. Unterauftragnehmer
Der Auftragnehmer darf Unterauftragnehmer nur nach vorheriger schriftlicher Genehmigung des Auftraggebers einsetzen.

6. Löschung und Rückgabe
Nach Abschluss der Auftragsverarbeitung löscht oder gibt der Auftragnehmer alle personenbezogenen Daten zurück, sofern keine gesetzliche Aufbewahrungspflicht entgegensteht.

[Dieser Text ist ein Platzhalter. Die verbindliche Vereinbarung wird Ihnen vom Support bereitgestellt.]`,
  agb: `ALLGEMEINE GESCHÄFTSBEDINGUNGEN – QPR-2026

1. Geltungsbereich
Diese AGB gelten für alle Leistungen der QPR-2026-Plattform (Fröhlich Dienste) gegenüber Organisationen im Pflegebereich.

2. Leistungsumfang
Die Plattform stellt digitale Werkzeuge zur Vorbereitung auf Qualitätsprüfungen nach SGB XI bereit.

3. Nutzungsrechte
Das Nutzungsrecht ist auf die vertraglich vereinbarte Organisation beschränkt und nicht übertragbar.

4. Datenschutz
Es gilt die gesonderte Datenschutzerklärung sowie ggf. die Auftragsverarbeitungs-Vereinbarung (AVV).

5. Haftung
Die Haftung ist auf Vorsatz und grobe Fahrlässigkeit beschränkt, soweit gesetzlich zulässig.

[Dieser Text ist ein Platzhalter. Die verbindlichen AGB werden Ihnen vom Support bereitgestellt.]`,
  datenschutz: `DATENSCHUTZERKLÄRUNG – QPR-2026

1. Verantwortlicher
Verantwortlicher im Sinne der DSGVO ist die Fröhlich Dienste.

2. Verarbeitete Daten
Wir verarbeiten Stammdaten der Organisation (Name, Adresse, Kontaktdaten), Nutzerdaten (E-Mail, Name) sowie im Rahmen der Auftragsverarbeitung Daten von Pflegebedürftigen.

3. Rechtsgrundlagen
Vertragserfüllung (Art. 6 Abs. 1 lit. b DSGVO), berechtigtes Interesse (Art. 6 Abs. 1 lit. f DSGVO) sowie Auftragsverarbeitung (Art. 28 DSGVO).

4. Speicherdauer
Daten werden gelöscht, sobald sie für den Zweck nicht mehr erforderlich sind, spätestens nach Vertragsende zuzüglich gesetzlicher Aufbewahrungsfristen.

5. Ihre Rechte
Sie haben das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung und Datenübertragbarkeit (Art. 15–20 DSGVO).

[Dieser Text ist ein Platzhalter. Die verbindliche Datenschutzerklärung wird Ihnen vom Support bereitgestellt.]`,
};

// ─── Vereinbarungen-Modal ─────────────────────────────────────────────────────

interface AgreementModalProps {
  agreement: AgreementStatus;
  onClose: () => void;
  onAccepted: () => void;
}

function AgreementModal({ agreement, onClose, onAccepted }: AgreementModalProps) {
  const [checked, setChecked] = useState(false);
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const checkboxId = useId();
  const closeRef = useRef<HTMLButtonElement>(null);

  const info = AGR_LABELS[agreement.doc_type];

  function handleDownload() {
    const text = `${info.title}\nVersion: ${agreement.current_version}\nStand: ${new Date().toLocaleDateString("de-DE")}\n\n${PLACEHOLDER_TEXTS[agreement.doc_type]}\n`;
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `QPR-2026_${info.short}_v${agreement.current_version}.txt`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  async function handleAccept() {
    if (!checked) return;
    setSaving(true);
    setErr(null);
    try {
      const payload: AgreementAcceptRequest = {
        doc_type: agreement.doc_type,
        version: agreement.current_version,
      };
      await apiFetch("/api/org/agreements/accept", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      onAccepted();
      onClose();
    } catch (e) {
      setErr(
        e instanceof ApiRequestError
          ? e.detail
          : e instanceof Error
          ? e.message
          : "Fehler beim Akzeptieren."
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="agr-modal-title"
    >
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-2xl flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-100 shrink-0">
          <h3 id="agr-modal-title" className="font-semibold text-gray-800 text-base">
            {info.title}
          </h3>
          <button
            ref={closeRef}
            type="button"
            onClick={onClose}
            aria-label="Schließen"
            className="p-1 rounded hover:bg-gray-100 text-gray-400 hover:text-gray-600 transition-colors"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Body */}
        <div className="overflow-y-auto flex-1 px-6 py-4">
          <p className="text-xs text-gray-400 mb-3">Version: {agreement.current_version}</p>
          <pre className="text-xs text-gray-700 whitespace-pre-wrap font-sans leading-relaxed bg-gray-50 rounded-lg p-4 border border-gray-200">
            {PLACEHOLDER_TEXTS[agreement.doc_type]}
          </pre>
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-gray-100 space-y-4 shrink-0">
          <label className="flex items-start gap-3 cursor-pointer">
            <input
              id={checkboxId}
              type="checkbox"
              checked={checked}
              onChange={(e) => setChecked(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-gray-300 text-cta focus:ring-cta"
            />
            <span className="text-sm text-gray-700">
              Ich akzeptiere die vorstehende Vereinbarung im Namen der Organisation und bestätige,
              dass ich dazu berechtigt bin.
            </span>
          </label>

          {err && (
            <Alert tone="error">{err}</Alert>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3">
            <Button type="button" variant="secondary" onClick={handleDownload}>
              ↓ Herunterladen
            </Button>
            <div className="flex gap-3">
              <Button type="button" variant="secondary" onClick={onClose}>
                Schließen
              </Button>
              <Button
                type="button"
                onClick={handleAccept}
                disabled={!checked}
                loading={saving}
              >
                {saving ? "Wird akzeptiert …" : "Verbindlich akzeptieren"}
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Vereinbarungen-Abschnitt ─────────────────────────────────────────────────

function AgreementsSection({ isInhaber }: { isInhaber: boolean }) {
  const [agreements, setAgreements] = useState<AgreementStatus[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalAgreement, setModalAgreement] = useState<AgreementStatus | null>(null);

  function loadAgreements() {
    setLoading(true);
    setError(null);
    apiFetch<AgreementStatus[]>("/api/org/agreements")
      .then(setAgreements)
      .catch((e) => {
        setError(
          e instanceof ApiRequestError
            ? e.detail
            : e instanceof Error
            ? e.message
            : "Fehler beim Laden."
        );
      })
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    loadAgreements();
  }, []);

  if (loading) {
    return (
      <p className="text-sm text-gray-500 flex items-center gap-2">
        <Spinner size={16} className="text-cta" />
        Vereinbarungen werden geladen …
      </p>
    );
  }

  if (error) {
    return <Alert tone="error">{error}</Alert>;
  }

  return (
    <>
      {modalAgreement && (
        <AgreementModal
          agreement={modalAgreement}
          onClose={() => setModalAgreement(null)}
          onAccepted={loadAgreements}
        />
      )}

      <div className="space-y-3">
        {agreements.map((agr) => {
          const info = AGR_LABELS[agr.doc_type];
          const isAvv = agr.doc_type === "avv";

          return (
            <div
              key={agr.doc_type}
              className={`rounded-lg border px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                isAvv
                  ? "border-petrol-200 bg-petrol-50"
                  : "border-gray-200 bg-white"
              }`}
            >
              <div className="space-y-0.5 flex-1">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-sm font-medium text-gray-800">
                    {info.title}
                  </span>
                  {isAvv && <Badge tone="petrol">Art. 28 DSGVO</Badge>}
                </div>

                {isAvv && !agr.up_to_date && (
                  <p className="text-xs text-amber-700 font-medium mt-1">
                    Hinweis: Vor der Verarbeitung echter Patientendaten ist die AVV zwingend
                    erforderlich.
                  </p>
                )}

                <div className="text-xs text-gray-500 mt-1 space-y-0.5">
                  <p>Aktuelle Version: <span className="font-medium text-gray-700">{agr.current_version}</span></p>
                  {agr.accepted_version ? (
                    <p>
                      Akzeptiert:{" "}
                      <span className="font-medium text-green-700">
                        Version {agr.accepted_version} am {fmtDate(agr.accepted_at)}
                      </span>
                      {!agr.up_to_date && (
                        <span className="ml-2 text-amber-600 font-medium">
                          — neuere Version verfügbar
                        </span>
                      )}
                    </p>
                  ) : (
                    <p className="font-medium text-amber-700">Noch nicht akzeptiert</p>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                {agr.up_to_date ? (
                  <Badge tone="green" dot>Akzeptiert</Badge>
                ) : (
                  <Badge tone="yellow" dot>Ausstehend</Badge>
                )}

                {isInhaber && (
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    onClick={() => setModalAgreement(agr)}
                  >
                    {agr.up_to_date ? "Ansehen" : "Ansehen & akzeptieren"}
                  </Button>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </>
  );
}

// ─── Passwort ändern ──────────────────────────────────────────────────────────

function PasswordChangeSection() {
  const [currentPw, setCurrentPw] = useState("");
  const [newPw, setNewPw] = useState("");
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (newPw.length < 10) {
      setMsg({ type: "error", text: "Das neue Passwort muss mindestens 10 Zeichen haben." });
      return;
    }
    setSaving(true);
    setMsg(null);
    try {
      await apiFetch("/api/me/change-password", {
        method: "POST",
        body: JSON.stringify({ current_password: currentPw, new_password: newPw }),
      });
      setMsg({
        type: "success",
        text: "Passwort erfolgreich geändert. Andere aktive Sitzungen wurden abgemeldet.",
      });
      setCurrentPw("");
      setNewPw("");
    } catch (e) {
      let text = "Fehler beim Ändern des Passworts.";
      if (e instanceof ApiRequestError) {
        if (e.status === 400 || e.status === 401) {
          text = "Das aktuelle Passwort ist nicht korrekt.";
        } else {
          text = e.detail;
        }
      } else if (e instanceof Error) {
        text = e.message;
      }
      setMsg({ type: "error", text });
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4 max-w-md">
      <Input
        label="Aktuelles Passwort"
        type="password"
        value={currentPw}
        onChange={(e) => setCurrentPw(e.target.value)}
        autoComplete="current-password"
        required
      />
      <Input
        label="Neues Passwort"
        hint="mind. 10 Zeichen"
        type="password"
        value={newPw}
        onChange={(e) => setNewPw(e.target.value)}
        autoComplete="new-password"
        required
        minLength={10}
      />
      <div className="flex flex-wrap items-center gap-3">
        <Button type="submit" loading={saving}>
          {saving ? "Wird geändert …" : "Passwort ändern"}
        </Button>
        {msg && (
          <span
            className={`text-sm ${msg.type === "success" ? "text-green-700" : "text-ampel-rot"}`}
            role="status"
            aria-live="polite"
          >
            {msg.text}
          </span>
        )}
      </div>
    </form>
  );
}

// ─── Stammdaten-Import (Pflegesoftware) ───────────────────────────────────────

// Menschenlesbare Labels für die Org-Felder, die der Import zuordnen kann.
const IMPORT_FIELD_LABELS: Record<string, string> = {
  name: "Name der Einrichtung",
  legal_name: "Rechtlicher Name",
  rechtsform: "Rechtsform",
  ust_id: "USt-IdNr.",
  register_no: "Handelsregisternummer",
  ik_number: "IK-Nummer",
  manager_name: "Geschäftsführung / Trägervertretung",
  traeger_name: "Träger / Geschäftsführung",
  leitung_name: "Pflegedienstleitung",
  leitung_qualifikation: "Qualifikation Leitung",
  leitung_mobil: "Leitung — Mobil/Notfall",
  stellv_leitung_name: "Stellv. Leitung (Name)",
  stellv_leitung_qualifikation: "Qualifikation Stellv.",
  hygiene_beauftragter: "Hygienebeauftragte/r",
  qmb_name: "Qualitätsbeauftragte/r (QMB)",
  dsb_name: "Datenschutzbeauftragter (Name)",
  dsb_contact: "DSB Kontakt",
  versorgungsgebiet: "Versorgungsgebiet",
  leistungsspektrum: "Leistungsspektrum",
  pflegesoftware: "Pflegesoftware",
  phone: "Telefon",
  website: "Website",
  contact_email: "Kontakt-E-Mail",
  billing_email: "Rechnungs-E-Mail",
  billing_address: "Rechnungsadresse",
  street: "Straße und Hausnummer",
  postal_code: "PLZ",
  city: "Ort",
  country: "Land",
};

function importFieldLabel(key: string): string {
  return IMPORT_FIELD_LABELS[key] ?? key;
}

interface VendorOption {
  value: ImportVendor | "";
  label: string;
  /** UI-Hinweis: wie/wo der Export im Quellsystem erzeugt wird. */
  hint?: string;
  /** Stichworte für die "Welche Felder werden erwartet?"-Box. */
  beispielfelder?: string[];
}

const VENDOR_OPTIONS: VendorOption[] = [
  {
    value: "",
    label: "Automatisch erkennen",
    hint: "QPR analysiert die Spaltennamen heuristisch. Geeignet, wenn Sie das Quellsystem nicht kennen.",
  },
  {
    value: "medifox",
    label: "MEDIFOX DAN",
    hint:
      "Export aus MEDIFOX DAN → Stammdaten → Einrichtung → 'Export' (CSV, CP1252, Semikolon). " +
      "Erfahrungsbasiertes Mapping — bei Abweichungen greift die generische Heuristik.",
    beispielfelder: [
      "Einrichtungsname",
      "IK-Nummer",
      "Straße / PLZ / Ort",
      "Pflegedienstleitung",
      "Datenschutzbeauftragter",
      "Versorgungsgebiet",
    ],
  },
  {
    value: "vivendi",
    label: "Vivendi (Connext)",
    hint:
      "Export aus Vivendi → Mandant/Einrichtung → 'Stammdaten exportieren' (CSV, UTF-8, Semikolon). " +
      "Erfahrungsbasiertes Mapping — bei Abweichungen greift die generische Heuristik.",
    beispielfelder: [
      "MandantName / EinrichtungName",
      "IKNr / UStIdNr",
      "Strasse / PLZ / Ort",
      "PDL / StellvLeitung",
      "DSB / DSBKontakt",
      "Versorgungsregion",
    ],
  },
  {
    value: "snap",
    label: "snap (Hephaistos)",
    hint:
      "Export aus snap → Einrichtung → 'Stammdaten exportieren' (CSV, UTF-8 mit BOM, Semikolon, oft 2-spaltig). " +
      "Erfahrungsbasiertes Mapping — bei Abweichungen greift die generische Heuristik.",
    beispielfelder: [
      "Name der Einrichtung",
      "IK-Nummer",
      "Straße / PLZ / Ort",
      "Pflegedienstleitung",
      "Datenschutzbeauftragter",
      "Pflegesoftware",
    ],
  },
  {
    value: "myneva",
    label: "myneva",
    hint:
      "Stammdaten-Export aus myneva (CSV). Spaltenbezeichner variieren je Modul; QPR nutzt die generische Heuristik.",
  },
  {
    value: "generic",
    label: "Generisch (CSV)",
    hint:
      "Beliebige CSV (UTF-8 oder CP1252; Komma/Semikolon/Tab). Spalten werden per Keyword-Heuristik zugeordnet.",
  },
];

function StammdatenImportSection({
  onApplied,
}: {
  onApplied: (org: Org) => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [vendor, setVendor] = useState<ImportVendor | "">("");
  const [preview, setPreview] = useState<StammdatenImportResult | null>(null);
  const [previewing, setPreviewing] = useState(false);
  const [applying, setApplying] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  function buildForm(apply: boolean): FormData {
    const form = new FormData();
    if (file) form.append("file", file);
    if (vendor) form.append("vendor", vendor);
    form.append("apply", apply ? "true" : "false");
    return form;
  }

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    setFile(e.target.files?.[0] ?? null);
    setPreview(null);
    setError(null);
    setSuccessMsg(null);
  }

  async function handlePreview() {
    if (!file) return;
    setPreviewing(true);
    setError(null);
    setSuccessMsg(null);
    setPreview(null);
    try {
      const result = await apiUpload<StammdatenImportResult>(
        "/api/org/import/stammdaten",
        buildForm(false)
      );
      setPreview(result);
    } catch (e) {
      setError(friendlyError(e, "Fehler bei der Vorschau."));
    } finally {
      setPreviewing(false);
    }
  }

  async function handleApply() {
    if (!file) return;
    setApplying(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await apiUpload<StammdatenImportResult>(
        "/api/org/import/stammdaten",
        buildForm(true)
      );
      // Aktualisierte Stammdaten neu laden und das Org-Formular füllen.
      const updated = await apiFetch<Org>("/api/org");
      onApplied(updated);
      setSuccessMsg(
        "Stammdaten wurden übernommen. Bitte prüfen Sie die Felder im Abschnitt „Organisation“."
      );
      setPreview(null);
      setFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
    } catch (e) {
      setError(friendlyError(e, "Fehler bei der Übernahme."));
    } finally {
      setApplying(false);
    }
  }

  const mappedEntries = preview ? Object.entries(preview.mapped) : [];

  return (
    <div className="space-y-5">
      <p className="text-sm text-gray-500">
        Importieren Sie Betriebsstammdaten aus einem CSV-Export Ihrer
        Pflegesoftware. Wählen Sie eine Datei, sehen Sie sich die erkannten Felder
        an und übernehmen Sie diese in die Organisationsdaten.
      </p>

      <Alert tone="info">
        <span className="font-semibold">Hinweis:</span> Es werden ausschließlich
        Betriebsstammdaten importiert — keine Patientendaten.
      </Alert>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Field label="CSV-Datei">
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,text/csv"
            onChange={handleFileChange}
            className="block w-full text-sm text-gray-600 file:mr-3 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-medium file:bg-cta file:text-white hover:file:bg-cta-hover file:cursor-pointer"
          />
        </Field>
        <Select
          label="Pflegesoftware"
          hint="optional — bestimmt das Spalten-Mapping"
          value={vendor}
          onChange={(e) => setVendor(e.target.value as ImportVendor | "")}
        >
          {VENDOR_OPTIONS.map((o) => (
            <option key={o.value || "auto"} value={o.value}>
              {o.label}
            </option>
          ))}
        </Select>
      </div>

      {/* Vendor-spezifischer Hinweis: Beispieldatei + erwartete Felder. */}
      {(() => {
        const opt = VENDOR_OPTIONS.find((o) => o.value === vendor);
        if (!opt || (!opt.hint && !opt.beispielfelder)) return null;
        return (
          <div className="rounded-md border border-gray-100 bg-gray-50 p-3 text-xs text-gray-600 space-y-2">
            {opt.hint && <p>{opt.hint}</p>}
            {opt.beispielfelder && opt.beispielfelder.length > 0 && (
              <div>
                <span className="font-semibold text-gray-700">
                  Erwartete Spalten (Auswahl):
                </span>{" "}
                {opt.beispielfelder.join(" · ")}
              </div>
            )}
          </div>
        );
      })()}

      <div className="flex flex-wrap items-center gap-3">
        <Button
          type="button"
          variant="secondary"
          onClick={handlePreview}
          disabled={!file}
          loading={previewing}
        >
          {previewing ? "Wird geprüft …" : "Vorschau"}
        </Button>
        {successMsg && (
          <span className="text-sm text-green-700" role="status" aria-live="polite">
            {successMsg}
          </span>
        )}
      </div>

      {error && <Alert tone="error">{error}</Alert>}

      {preview && (
        <div className="space-y-4 border-t border-gray-100 pt-5">
          <div className="flex items-center gap-2 flex-wrap">
            <h3 className="text-sm font-semibold text-gray-700">
              Erkannte Felder
            </h3>
            <Badge tone="gray">Quelle: {preview.vendor}</Badge>
          </div>

          {mappedEntries.length === 0 ? (
            <p className="text-sm text-gray-500">
              Es konnten keine Felder zugeordnet werden. Bitte prüfen Sie die
              gewählte Pflegesoftware oder das Dateiformat.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-100">
                    <th className="text-left py-2 pr-4 font-medium text-gray-600">
                      Org-Feld
                    </th>
                    <th className="text-left py-2 font-medium text-gray-600">
                      Erkannter Wert
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {mappedEntries.map(([key, value]) => (
                    <tr
                      key={key}
                      className="border-b border-gray-50 last:border-0"
                    >
                      <td className="py-2 pr-4 text-gray-800 font-medium align-top">
                        {importFieldLabel(key)}
                      </td>
                      <td className="py-2 text-gray-600 align-top">
                        {value || <span className="text-gray-400">—</span>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {preview.unmapped.length > 0 && (
            <div>
              <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">
                Nicht zugeordnete Spalten ({preview.unmapped.length})
              </h4>
              <ul className="text-xs text-gray-500 space-y-1">
                {preview.unmapped.map((u, i) => (
                  <li key={`${u.column}-${i}`}>
                    <span className="font-medium text-gray-700">{u.column}</span>
                    {u.value && (
                      <span className="text-gray-400"> — {u.value}</span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {mappedEntries.length > 0 && (
            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Button type="button" onClick={handleApply} loading={applying}>
                {applying ? "Wird übernommen …" : "Übernehmen"}
              </Button>
              <span className="text-xs text-gray-400">
                Übernimmt die erkannten Felder in die Organisationsdaten.
              </span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function KontoPage() {
  const { user, logout, refresh } = useAuth();
  const router = useRouter();

  const [org, setOrg] = useState<Org | null>(null);
  const [members, setMembers] = useState<User[]>([]);
  const [loadingOrg, setLoadingOrg] = useState(true);

  // Profile form
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [profilePhone, setProfilePhone] = useState("");
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileMsg, setProfileMsg] = useState<string | null>(null);

  // Org form fields
  const [orgName, setOrgName] = useState("");
  const [orgLegalName, setOrgLegalName] = useState("");
  const [orgRechtsform, setOrgRechtsform] = useState("");
  const [orgUstId, setOrgUstId] = useState("");
  const [orgRegisterNo, setOrgRegisterNo] = useState("");
  const [orgManagerName, setOrgManagerName] = useState("");
  const [orgLeitungName, setOrgLeitungName] = useState("");
  const [orgLeitungQual, setOrgLeitungQual] = useState("");
  const [orgDsbName, setOrgDsbName] = useState("");
  const [orgDsbContact, setOrgDsbContact] = useState("");
  const [orgPhone, setOrgPhone] = useState("");
  const [orgWebsite, setOrgWebsite] = useState("");
  const [orgContactEmail, setOrgContactEmail] = useState("");
  const [orgBillingEmail, setOrgBillingEmail] = useState("");
  const [orgBillingAddress, setOrgBillingAddress] = useState("");
  // Funktionsträger & Versorgungsprofil
  const [orgTraegerName, setOrgTraegerName] = useState("");
  const [orgLeitungMobil, setOrgLeitungMobil] = useState("");
  const [orgStellvName, setOrgStellvName] = useState("");
  const [orgStellvQual, setOrgStellvQual] = useState("");
  const [orgHygieneBeauftragter, setOrgHygieneBeauftragter] = useState("");
  const [orgQmbName, setOrgQmbName] = useState("");
  const [orgVersorgungsgebiet, setOrgVersorgungsgebiet] = useState("");
  const [orgLeistungsspektrum, setOrgLeistungsspektrum] = useState("");
  const [orgPflegesoftware, setOrgPflegesoftware] = useState("");
  const [orgOffersAki, setOrgOffersAki] = useState(false);
  const [orgOffersPhkp, setOrgOffersPhkp] = useState(false);
  const [orgIkNumber, setOrgIkNumber] = useState("");
  const [orgStreet, setOrgStreet] = useState("");
  const [orgPostalCode, setOrgPostalCode] = useState("");
  const [orgCity, setOrgCity] = useState("");
  const [orgCountry, setOrgCountry] = useState("");
  const [orgSaving, setOrgSaving] = useState(false);
  const [orgMsg, setOrgMsg] = useState<string | null>(null);

  // Invite form
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteFirstName, setInviteFirstName] = useState("");
  const [inviteLastName, setInviteLastName] = useState("");
  const [inviteRole, setInviteRole] = useState<UserRole>("pflegekraft");
  const [inviteSaving, setInviteSaving] = useState(false);
  const [inviteMsg, setInviteMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  // DSGVO
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);
  const [deleteExpanded, setDeleteExpanded] = useState(false);
  const [deleteConfirmInput, setDeleteConfirmInput] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setFirstName(user.first_name);
      setLastName(user.last_name);
      setProfilePhone(user.phone ?? "");
    }
  }, [user]);

  function populateOrgForm(o: Org) {
    setOrgName(o.name ?? "");
    setOrgLegalName(o.legal_name ?? "");
    setOrgRechtsform(o.rechtsform ?? "");
    setOrgUstId(o.ust_id ?? "");
    setOrgRegisterNo(o.register_no ?? "");
    setOrgManagerName(o.manager_name ?? "");
    setOrgLeitungName(o.leitung_name ?? "");
    setOrgLeitungQual(o.leitung_qualifikation ?? "");
    setOrgDsbName(o.dsb_name ?? "");
    setOrgDsbContact(o.dsb_contact ?? "");
    setOrgPhone(o.phone ?? "");
    setOrgWebsite(o.website ?? "");
    setOrgContactEmail(o.contact_email ?? "");
    setOrgBillingEmail(o.billing_email ?? "");
    setOrgBillingAddress(o.billing_address ?? "");
    setOrgTraegerName(o.traeger_name ?? "");
    setOrgLeitungMobil(o.leitung_mobil ?? "");
    setOrgStellvName(o.stellv_leitung_name ?? "");
    setOrgStellvQual(o.stellv_leitung_qualifikation ?? "");
    setOrgHygieneBeauftragter(o.hygiene_beauftragter ?? "");
    setOrgQmbName(o.qmb_name ?? "");
    setOrgVersorgungsgebiet(o.versorgungsgebiet ?? "");
    setOrgLeistungsspektrum(o.leistungsspektrum ?? "");
    setOrgPflegesoftware(o.pflegesoftware ?? "");
    setOrgOffersAki(o.offers_aki ?? false);
    setOrgOffersPhkp(o.offers_phkp ?? false);
    setOrgIkNumber(o.ik_number ?? "");
    setOrgStreet(o.street ?? "");
    setOrgPostalCode(o.postal_code ?? "");
    setOrgCity(o.city ?? "");
    setOrgCountry(o.country ?? "");
  }

  function loadMembers() {
    apiFetch<User[]>("/api/org/members")
      .then(setMembers)
      .catch(() => null);
  }

  useEffect(() => {
    apiFetch<Org>("/api/org")
      .then((o) => {
        setOrg(o);
        populateOrgForm(o);
      })
      .catch(() => null)
      .finally(() => setLoadingOrg(false));

    loadMembers();
  }, []);

  async function handleProfileSave(e: React.FormEvent) {
    e.preventDefault();
    setProfileSaving(true);
    setProfileMsg(null);
    try {
      const payload: UserUpdateMe = {
        first_name: firstName,
        last_name: lastName,
        phone: profilePhone || null,
      };
      await apiFetch("/api/me", { method: "PATCH", body: JSON.stringify(payload) });
      await refresh();
      setProfileMsg("Profil gespeichert.");
    } catch (e) {
      setProfileMsg(e instanceof Error ? e.message : "Fehler beim Speichern.");
    } finally {
      setProfileSaving(false);
    }
  }

  async function handleOrgSave(e: React.FormEvent) {
    e.preventDefault();
    setOrgSaving(true);
    setOrgMsg(null);
    try {
      const payload: OrgUpdateRequest = {
        name: orgName || undefined,
        legal_name: orgLegalName || null,
        rechtsform: orgRechtsform || null,
        ust_id: orgUstId || null,
        register_no: orgRegisterNo || null,
        manager_name: orgManagerName || null,
        leitung_name: orgLeitungName || null,
        leitung_qualifikation: orgLeitungQual || null,
        dsb_name: orgDsbName || null,
        dsb_contact: orgDsbContact || null,
        phone: orgPhone || null,
        website: orgWebsite || null,
        contact_email: orgContactEmail || null,
        billing_email: orgBillingEmail || null,
        billing_address: orgBillingAddress || null,
        traeger_name: orgTraegerName || null,
        leitung_mobil: orgLeitungMobil || null,
        stellv_leitung_name: orgStellvName || null,
        stellv_leitung_qualifikation: orgStellvQual || null,
        hygiene_beauftragter: orgHygieneBeauftragter || null,
        qmb_name: orgQmbName || null,
        versorgungsgebiet: orgVersorgungsgebiet || null,
        leistungsspektrum: orgLeistungsspektrum || null,
        pflegesoftware: orgPflegesoftware || null,
        offers_aki: orgOffersAki,
        offers_phkp: orgOffersPhkp,
        ik_number: orgIkNumber || null,
        street: orgStreet || null,
        postal_code: orgPostalCode || null,
        city: orgCity || null,
        country: orgCountry || undefined,
      };
      const updated = await apiFetch<Org>("/api/org", {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      setOrg(updated);
      populateOrgForm(updated);
      setOrgMsg("Organisationsdaten gespeichert.");
    } catch (e) {
      setOrgMsg(e instanceof Error ? e.message : "Fehler beim Speichern.");
    } finally {
      setOrgSaving(false);
    }
  }

  async function handleInvite(e: React.FormEvent) {
    e.preventDefault();
    setInviteSaving(true);
    setInviteMsg(null);
    try {
      const payload: MemberInviteRequest = {
        email: inviteEmail,
        first_name: inviteFirstName,
        last_name: inviteLastName,
        role: inviteRole,
        // Kein Klartext-Passwort vom Admin erforderlich (#52): Server generiert es.
        // Die Person kann ihr Passwort über "Passwort vergessen" setzen.
      };
      await apiFetch("/api/org/members/invite", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setInviteMsg({
        type: "success",
        text: `${inviteFirstName} ${inviteLastName} wurde angelegt. Die Person kann ihr Passwort über „Passwort vergessen" auf der Login-Seite setzen.`,
      });
      setInviteEmail("");
      setInviteFirstName("");
      setInviteLastName("");
      setInviteRole("pflegekraft");
      loadMembers();
    } catch (e) {
      let text = "Fehler beim Einladen.";
      if (e instanceof ApiRequestError) {
        if (e.status === 403) {
          text = "Sie haben keine Berechtigung, Mitglieder einzuladen.";
        } else if (e.status === 409) {
          text = "Ein Benutzer mit dieser E-Mail-Adresse existiert bereits.";
        } else {
          text = e.detail;
        }
      } else if (e instanceof Error) {
        text = e.message;
      }
      setInviteMsg({ type: "error", text });
    } finally {
      setInviteSaving(false);
    }
  }

  async function handleExport() {
    setExporting(true);
    setExportError(null);
    try {
      const data = await apiFetch<unknown>("/api/org/export");
      const json = JSON.stringify(data, null, 2);
      const blob = new Blob([json], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "qpr-daten-export.json";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (e) {
      setExportError(
        e instanceof ApiRequestError ? e.detail : e instanceof Error ? e.message : "Fehler beim Export."
      );
    } finally {
      setExporting(false);
    }
  }

  async function handleDeleteOrg(e: React.FormEvent) {
    e.preventDefault();
    if (deleteConfirmInput !== "LÖSCHEN") return;
    setDeleting(true);
    setDeleteError(null);
    try {
      await apiFetch("/api/org/delete", {
        method: "POST",
        body: JSON.stringify({ confirmation: "LÖSCHEN" }),
      });
      await logout();
      router.push("/login");
    } catch (e) {
      setDeleteError(
        e instanceof ApiRequestError ? e.detail : e instanceof Error ? e.message : "Fehler beim Löschen."
      );
      setDeleting(false);
    }
  }

  async function handleLogout() {
    await logout();
    router.push("/login");
  }

  const canManageMembers = user?.role === "inhaber" || user?.role === "qmb";
  const isInhaber = user?.role === "inhaber";
  const invitableRoles: UserRole[] = isInhaber
    ? ["inhaber", "qmb", "pflegekraft"]
    : ["qmb", "pflegekraft"];

  // ── Tab-Navigation (statt langer Scroll-Seite) ──────────────────────────────
  const kontoTabs: { key: string; label: string }[] = [
    { key: "profil", label: "Profil & Sicherheit" },
    { key: "organisation", label: "Organisation" },
    { key: "abo", label: "Abo & Tarif" },
    ...(canManageMembers ? [{ key: "team", label: "Mitglieder" }] : []),
    ...(canManageMembers ? [{ key: "benachrichtigungen", label: "Benachrichtigungen" }] : []),
    { key: "siegel", label: "Siegel" },
    { key: "recht", label: "Recht & Daten" },
  ];
  const [tab, setTab] = useState<string>("profil");
  useEffect(() => {
    const valid = new Set(["profil", "organisation", "abo", "team", "benachrichtigungen", "siegel", "recht"]);
    // Aliase für bookmarkbare/verlinkte Deep-Links (mehrfach von Testern gemeldet)
    const alias: Record<string, string> = { vereinbarungen: "recht", mitglieder: "team" };
    function applyDeepLink() {
      const q = new URLSearchParams(window.location.search).get("tab") || "";
      const h = window.location.hash.replace("#", "");
      const want =
        (valid.has(q) && q) || alias[q] || (valid.has(h) && h) || alias[h] || "";
      if (want) setTab(want);
    }
    applyDeepLink();
    window.addEventListener("hashchange", applyDeepLink);
    return () => window.removeEventListener("hashchange", applyDeepLink);
  }, []);

  // Tab-Wechsel auch in der URL (?tab=) spiegeln → bookmarkbar/teilbar
  function selectTab(key: string) {
    setTab(key);
    try {
      const url = new URL(window.location.href);
      url.searchParams.set("tab", key);
      url.hash = "";
      window.history.replaceState(null, "", url.toString());
    } catch {
      /* no-op */
    }
  }

  // Leitung-Label abhängig von pruefteil
  const leitungLabel =
    org?.pruefteil === "1b"
      ? "Betreuungsleitung (§ 53b SGB XI)"
      : "Pflegedienstleitung (§ 71 SGB XI)";

  return (
    <div className="max-w-3xl mx-auto">
      <PageHeader
        title="Konto"
        description="Profil, Organisation, Vereinbarungen und Sicherheit verwalten."
        actions={
          <Button variant="secondary" onClick={handleLogout}>
            Abmelden
          </Button>
        }
      />


      {/* Tab-Navigation statt langer Scroll-Seite */}
      <nav
        className="mb-6 flex flex-wrap gap-1 border-b border-gray-200"
        aria-label="Konto-Bereiche"
      >
        {kontoTabs.map((t) => (
          <button
            key={t.key}
            type="button"
            onClick={() => selectTab(t.key)}
            aria-current={tab === t.key ? "page" : undefined}
            className={`-mb-px px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
              tab === t.key
                ? "border-cta text-petrol-800"
                : "border-transparent text-gray-500 hover:text-gray-800 hover:border-gray-300"
            }`}
          >
            {t.label}
          </button>
        ))}
      </nav>

      <div className="space-y-6">
      {/* ── Profil ── */}
      {tab === "profil" && (
      <Section title="Mein Profil">
        <form onSubmit={handleProfileSave} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input
              label="Vorname"
              type="text"
              value={firstName}
              onChange={(e) => setFirstName(e.target.value)}
              required
            />
            <Input
              label="Nachname"
              type="text"
              value={lastName}
              onChange={(e) => setLastName(e.target.value)}
              required
            />
          </div>
          <Input
            label="Telefon"
            hint="optional"
            type="tel"
            value={profilePhone}
            onChange={(e) => setProfilePhone(e.target.value)}
          />
          <div className="flex flex-wrap items-center gap-3">
            <Button type="submit" loading={profileSaving}>
              {profileSaving ? "Wird gespeichert …" : "Speichern"}
            </Button>
            <SaveMsg msg={profileMsg} />
          </div>
        </form>
      </Section>
      )}

      {/* ── Organisation ── */}
      {tab === "organisation" && !loadingOrg && org && (
        <Section title="Organisation">
          <form onSubmit={handleOrgSave} className="space-y-6">

            {/* Basisdaten */}
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <Input
                  label="Name der Einrichtung"
                  type="text"
                  value={orgName}
                  onChange={(e) => setOrgName(e.target.value)}
                  disabled={!isInhaber}
                  required
                />
                <Field label="Prüfteil">
                  <span className="inline-flex items-center px-3 py-2 bg-gray-100 rounded-md text-sm text-gray-700 font-medium">
                    {org.pruefteil}
                  </span>
                </Field>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <Input
                  label="IK-Nummer"
                  hint="optional"
                  type="text"
                  value={orgIkNumber}
                  onChange={(e) => setOrgIkNumber(e.target.value)}
                  disabled={!isInhaber}
                />
                <Field label="Status">
                  <span className="inline-flex items-center px-3 py-2 bg-gray-100 rounded-md text-sm text-gray-700 font-medium">
                    {org.trial_active
                      ? "Testphase (Vollzugang)"
                      : isPaidTier(org)
                      ? "Vollzugang aktiv"
                      : "Kostenlose Diagnose"}
                  </span>
                </Field>
              </div>
            </div>

            {/* Block: Logo */}
            <div>
              <BlockHeader title="Logo" pillFields={[org.has_logo ?? false]} />
              <LogoUpload hasLogo={org.has_logo ?? false} disabled={!isInhaber} />
            </div>

            {/* Block: Adresse */}
            <div>
              <BlockHeader
                title="Adresse"
                pillFields={[org.street, org.postal_code, org.city, org.country]}
              />
              <div className="space-y-3">
                <Input
                  label="Straße und Hausnummer"
                  hint="optional"
                  type="text"
                  value={orgStreet}
                  onChange={(e) => setOrgStreet(e.target.value)}
                  disabled={!isInhaber}
                />
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <Input
                    label="PLZ"
                    hint="optional"
                    type="text"
                    value={orgPostalCode}
                    onChange={(e) => setOrgPostalCode(e.target.value)}
                    disabled={!isInhaber}
                  />
                  <div className="sm:col-span-2">
                    <Input
                      label="Ort"
                      hint="optional"
                      type="text"
                      value={orgCity}
                      onChange={(e) => setOrgCity(e.target.value)}
                      disabled={!isInhaber}
                    />
                  </div>
                </div>
                <Input
                  label="Land"
                  hint="optional"
                  type="text"
                  value={orgCountry}
                  onChange={(e) => setOrgCountry(e.target.value)}
                  disabled={!isInhaber}
                />
              </div>
            </div>

            {/* Block: Rechtliche Angaben */}
            <div>
              <BlockHeader
                title="Rechtliche Angaben"
                pillFields={[org.legal_name, org.rechtsform, org.ust_id, org.register_no]}
              />
              <div className="space-y-3">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <Input
                    label="Rechtlicher Name"
                    hint="optional"
                    type="text"
                    value={orgLegalName}
                    onChange={(e) => setOrgLegalName(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="z. B. Pflege GmbH & Co. KG"
                  />
                  <Input
                    label="Rechtsform"
                    hint="optional"
                    type="text"
                    value={orgRechtsform}
                    onChange={(e) => setOrgRechtsform(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="z. B. GmbH, e.V., gGmbH"
                  />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <Input
                    label="USt-IdNr."
                    hint="optional"
                    type="text"
                    value={orgUstId}
                    onChange={(e) => setOrgUstId(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="DE123456789"
                  />
                  <Input
                    label="Handelsregisternummer"
                    hint="optional"
                    type="text"
                    value={orgRegisterNo}
                    onChange={(e) => setOrgRegisterNo(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="HRB 12345"
                  />
                </div>
              </div>
            </div>

            {/* Block: Verantwortliche */}
            <div>
              <BlockHeader
                title="Verantwortliche"
                pillFields={[org.manager_name, org.leitung_name, org.leitung_qualifikation, org.dsb_name]}
              />
              <div className="space-y-3">
                <Input
                  label="Geschäftsführung / Trägervertretung"
                  hint="optional"
                  type="text"
                  value={orgManagerName}
                  onChange={(e) => setOrgManagerName(e.target.value)}
                  disabled={!isInhaber}
                  placeholder="Vor- und Nachname"
                />
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <Input
                    label={leitungLabel}
                    hint="optional"
                    type="text"
                    value={orgLeitungName}
                    onChange={(e) => setOrgLeitungName(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="Vor- und Nachname"
                  />
                  <Input
                    label="Qualifikation Leitung"
                    hint="optional"
                    type="text"
                    value={orgLeitungQual}
                    onChange={(e) => setOrgLeitungQual(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="z. B. Examinierte Pflegefachkraft"
                  />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <Input
                    label="Datenschutzbeauftragter (Name)"
                    hint="optional"
                    type="text"
                    value={orgDsbName}
                    onChange={(e) => setOrgDsbName(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="Vor- und Nachname oder Organisation"
                  />
                  <Input
                    label="DSB Kontakt"
                    hint="optional"
                    type="text"
                    value={orgDsbContact}
                    onChange={(e) => setOrgDsbContact(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="E-Mail oder Telefon"
                  />
                </div>
              </div>
            </div>

            {/* Block: Funktionsträger & Versorgungsprofil */}
            <div>
              <BlockHeader
                title={<>Funktionsträger &amp; Versorgungsprofil</>}
                pillFields={[org.qmb_name, org.hygiene_beauftragter, org.stellv_leitung_name, org.versorgungsgebiet]}
              />
              <p className="text-xs text-gray-500 mb-3">
                Diese Angaben fließen direkt in generierte Dokumente (Organigramm,
                Notfallplan, Hygiene-, QM- und Datenschutzunterlagen) ein und erhöhen
                deren Prüfungstauglichkeit.
              </p>
              <div className="space-y-3">
                <Input
                  label="Träger / Geschäftsführung"
                  hint="optional"
                  type="text"
                  value={orgTraegerName}
                  onChange={(e) => setOrgTraegerName(e.target.value)}
                  disabled={!isInhaber}
                  placeholder="Trägername oder Geschäftsführung"
                />
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <Input
                    label="Stellv. Leitung (Name)"
                    hint="optional"
                    type="text"
                    value={orgStellvName}
                    onChange={(e) => setOrgStellvName(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="Vor- und Nachname"
                  />
                  <Input
                    label="Qualifikation Stellv."
                    hint="optional"
                    type="text"
                    value={orgStellvQual}
                    onChange={(e) => setOrgStellvQual(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="z. B. Examinierte Pflegefachkraft"
                  />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <Input
                    label="Leitung — Mobil/Notfall"
                    hint="optional"
                    type="tel"
                    value={orgLeitungMobil}
                    onChange={(e) => setOrgLeitungMobil(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="+49 …"
                  />
                  <Input
                    label="Hygienebeauftragte/r"
                    hint="optional"
                    type="text"
                    value={orgHygieneBeauftragter}
                    onChange={(e) => setOrgHygieneBeauftragter(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="Vor- und Nachname"
                  />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <Input
                    label="Qualitätsbeauftragte/r (QMB)"
                    hint="optional"
                    type="text"
                    value={orgQmbName}
                    onChange={(e) => setOrgQmbName(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="Vor- und Nachname"
                  />
                  <Input
                    label="Pflegesoftware"
                    hint="optional"
                    type="text"
                    value={orgPflegesoftware}
                    onChange={(e) => setOrgPflegesoftware(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="z. B. MediFox, DAN, Vivendi"
                  />
                </div>
                <Input
                  label="Versorgungsgebiet"
                  hint="optional"
                  type="text"
                  value={orgVersorgungsgebiet}
                  onChange={(e) => setOrgVersorgungsgebiet(e.target.value)}
                  disabled={!isInhaber}
                  placeholder="z. B. Stadtteile / Landkreis"
                />
                <Textarea
                  label="Leistungsspektrum"
                  hint="optional"
                  value={orgLeistungsspektrum}
                  onChange={(e) => setOrgLeistungsspektrum(e.target.value)}
                  disabled={!isInhaber}
                  rows={2}
                  placeholder="z. B. Grundpflege, Behandlungspflege (HKP), Hauswirtschaft, §45b-Betreuung"
                />

                {org.pruefteil === "1a" && (
                  <div className="rounded-lg border border-gray-200 p-3 space-y-2">
                    <p className="text-sm font-medium text-gray-700">Spezialleistungen</p>
                    <p className="text-xs text-gray-500">
                      Steuert, ob die zugehörigen Spezial-Prüffragen (QB3) im Readiness-Check
                      erscheinen. Die meisten Dienste lassen beides aus.
                    </p>
                    <label className="flex items-start gap-2 text-sm text-gray-800">
                      <input
                        type="checkbox"
                        checked={orgOffersAki}
                        onChange={(e) => setOrgOffersAki(e.target.checked)}
                        disabled={!isInhaber}
                        className="mt-0.5 h-4 w-4 rounded border-gray-300 text-cta focus:ring-cta"
                      />
                      <span>Wir bieten <strong>außerklinische Intensivpflege (AKI)</strong> an (§ 37c SGB V)</span>
                    </label>
                    <label className="flex items-start gap-2 text-sm text-gray-800">
                      <input
                        type="checkbox"
                        checked={orgOffersPhkp}
                        onChange={(e) => setOrgOffersPhkp(e.target.checked)}
                        disabled={!isInhaber}
                        className="mt-0.5 h-4 w-4 rounded border-gray-300 text-cta focus:ring-cta"
                      />
                      <span>Wir bieten <strong>psychiatrische häusliche Krankenpflege (pHKP)</strong> an</span>
                    </label>
                  </div>
                )}
              </div>
            </div>

            {/* Block: Kontakt & Abrechnung */}
            <div>
              <BlockHeader
                title={<>Kontakt &amp; Abrechnung</>}
                pillFields={[org.phone, org.website, org.contact_email, org.billing_email]}
              />
              <div className="space-y-3">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <Input
                    label="Telefon"
                    hint="optional"
                    type="tel"
                    value={orgPhone}
                    onChange={(e) => setOrgPhone(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="+49 30 …"
                  />
                  <Input
                    label="Website"
                    hint="optional"
                    type="url"
                    value={orgWebsite}
                    onChange={(e) => setOrgWebsite(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="https://…"
                  />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <Input
                    label="Kontakt-E-Mail"
                    hint="optional"
                    type="email"
                    value={orgContactEmail}
                    onChange={(e) => setOrgContactEmail(e.target.value)}
                    disabled={!isInhaber}
                  />
                  <Input
                    label="Rechnungs-E-Mail"
                    hint="optional"
                    type="email"
                    value={orgBillingEmail}
                    onChange={(e) => setOrgBillingEmail(e.target.value)}
                    disabled={!isInhaber}
                  />
                </div>
                <Textarea
                  label="Rechnungsadresse"
                  hint="optional"
                  value={orgBillingAddress}
                  onChange={(e) => setOrgBillingAddress(e.target.value)}
                  disabled={!isInhaber}
                  rows={3}
                  className="resize-none"
                  placeholder="Straße, PLZ Ort (falls abweichend)"
                />
              </div>
            </div>

            {/* Nur Inhaber kann speichern */}
            {isInhaber ? (
              <div className="flex flex-wrap items-center gap-3 pt-1">
                <Button type="submit" loading={orgSaving}>
                  {orgSaving ? "Wird gespeichert …" : "Speichern"}
                </Button>
                <SaveMsg msg={orgMsg} />
              </div>
            ) : (
              <p className="text-xs text-gray-400 pt-1">
                Nur Inhaber/innen können Organisationsdaten bearbeiten.
              </p>
            )}
          </form>
        </Section>
      )}

      {/* ── Stammdaten-Import (Pflegesoftware) — #56: unter "Organisation", nicht "Recht" ── */}
      {tab === "organisation" && isInhaber && (
        <Section title="Stammdaten-Import (Pflegesoftware)">
          {hasCapability(org, "integration") ? (
            <StammdatenImportSection
              onApplied={(updated) => {
                setOrg(updated);
                populateOrgForm(updated);
              }}
            />
          ) : (
            <UpgradeHint
              cap="integration"
              title="Stammdaten-Import aus Ihrer Pflegesoftware"
              description="Importieren Sie Betriebsstammdaten per CSV-Export direkt aus Ihrer Pflegesoftware. Diese Zusatzfunktion ist nicht im Standard-Vollzugang enthalten — sprechen Sie uns an."
            />
          )}
        </Section>
      )}

      {/* ── Abo & Abrechnung ── */}
      {tab === "abo" && (
      <Section id="abo" title="Abo & Abrechnung">
        <BillingSection isInhaber={isInhaber} />
      </Section>
      )}

      {/* ── E-Mail-Benachrichtigungen (Lifecycle-Funnel) ── */}
      {tab === "abo" && !loadingOrg && org && (
        <Section title="Lifecycle-E-Mails">
          <EmailPrefsToggle initialOptOut={org.lifecycle_opt_out ?? false} />
        </Section>
      )}

      {/* ── Benachrichtigungen / QM-Routine (P5) ── */}
      {tab === "benachrichtigungen" && (
        <Section
          title="QM-Routine & Benachrichtigungen"
          description="Automatische E-Mail-Digests halten Sie wöchentlich und monatlich über Fristen, Fortbildungen und Ereignisse auf dem Laufenden — ohne dass Sie aktiv ins Tool schauen müssen."
        >
          <DigestSettings isInhaberOrQmb={canManageMembers} />
        </Section>
      )}

      {/* ── Tarif & Funktionen ── */}
      {tab === "abo" && !loadingOrg && org && (
        <Section title="Tarif & Funktionen">
          <TarifMatrix org={org} />
        </Section>
      )}


      {/* ── Öffentliches Siegel-Verzeichnis (Issue #230) ── */}
      {tab === "siegel" && (
        <Section
          title="QM-Siegel im öffentlichen Verzeichnis"
          description="Backlink-/Trust-Asset für Ihren Dienst — wir veröffentlichen nichts ungefragt."
        >
          <SealOptInSection isInhaber={isInhaber} />
        </Section>
      )}

      {/* ── Rechtliche Vereinbarungen ── */}
      {tab === "recht" && (
      <Section id="vereinbarungen" title="Rechtliche Vereinbarungen">
        <p className="text-sm text-gray-500 mb-4">
          Für den rechtskonformen Betrieb sind die folgenden Vereinbarungen erforderlich.
          {!isInhaber && (
            <span className="ml-1">
              Die Akzeptanz kann nur durch Inhaber/innen erfolgen.
            </span>
          )}
        </p>
        <AgreementsSection isInhaber={isInhaber} />
      </Section>
      )}

      {/* ── Mitglieder ── */}
      {tab === "team" && canManageMembers && (
        <Section title="Mitglieder">
          {members.length === 0 ? (
            <p className="text-sm text-gray-500 mb-5">Keine weiteren Mitglieder.</p>
          ) : (
            <div className="overflow-x-auto mb-6">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-100">
                    <th className="text-left py-2 pr-4 font-medium text-gray-600">Name</th>
                    <th className="text-left py-2 pr-4 font-medium text-gray-600">E-Mail</th>
                    <th className="text-left py-2 font-medium text-gray-600">Rolle</th>
                  </tr>
                </thead>
                <tbody>
                  {members.map((m) => (
                    <tr key={m.id} className="border-b border-gray-50 last:border-0">
                      <td className="py-2 pr-4 text-gray-800">
                        {m.first_name} {m.last_name}
                      </td>
                      <td className="py-2 pr-4 text-gray-600">{m.email}</td>
                      <td className="py-2">
                        <Badge tone="gray">{roleLabel(m.role)}</Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="border-t border-gray-100 pt-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-4">Mitglied einladen</h3>
            <form onSubmit={handleInvite} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <Input
                  label="Vorname"
                  type="text"
                  value={inviteFirstName}
                  onChange={(e) => setInviteFirstName(e.target.value)}
                  required
                />
                <Input
                  label="Nachname"
                  type="text"
                  value={inviteLastName}
                  onChange={(e) => setInviteLastName(e.target.value)}
                  required
                />
              </div>
              <Input
                label="E-Mail-Adresse"
                type="email"
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                required
              />
              <Alert tone="info">
                Kein Passwort erforderlich — die Person kann sich über „Passwort vergessen" auf der
                Login-Seite ein Passwort setzen.
              </Alert>
              <Select
                label="Rolle"
                value={inviteRole}
                onChange={(e) => setInviteRole(e.target.value as UserRole)}
                required
              >
                {invitableRoles.map((r) => (
                  <option key={r} value={r}>
                    {roleLabel(r)}
                  </option>
                ))}
              </Select>
              <div className="flex flex-wrap items-center gap-3">
                <Button type="submit" loading={inviteSaving}>
                  {inviteSaving ? "Wird eingeladen …" : "Mitglied einladen"}
                </Button>
                {inviteMsg && (
                  <span
                    className={`text-sm ${inviteMsg.type === "success" ? "text-green-700" : "text-ampel-rot"}`}
                    role="status"
                    aria-live="polite"
                  >
                    {inviteMsg.text}
                  </span>
                )}
              </div>
            </form>
          </div>
        </Section>
      )}

      {/* ── Passwort ändern ── */}
      {tab === "profil" && (
      <Section title="Passwort ändern">
        <PasswordChangeSection />
      </Section>
      )}

      {/* ── Datenschutz ── */}
      {tab === "recht" && (
      <Section title="Datenschutz">
        <div className="space-y-5">
          <div>
            <p className="text-sm text-gray-700 font-medium mb-1">Meine Daten exportieren</p>
            <p className="text-xs text-gray-500 mb-3">
              Laden Sie alle Daten Ihrer Organisation als JSON-Datei herunter (DSGVO Art. 20).
            </p>
            <Button
              type="button"
              variant="secondary"
              onClick={handleExport}
              loading={exporting}
              leftIcon={
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              }
            >
              Daten herunterladen
            </Button>
            {exportError && (
              <Alert tone="error" className="mt-2">{exportError}</Alert>
            )}
          </div>

          {isInhaber && (
            <div className="border-t border-gray-100 pt-5">
              <button
                type="button"
                onClick={() => setDeleteExpanded((v) => !v)}
                className="flex items-center gap-2 text-sm font-medium text-red-700 hover:text-red-800 transition-colors"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
                Organisation unwiderruflich löschen
                <svg
                  className={`w-4 h-4 ml-auto transition-transform ${deleteExpanded ? "rotate-180" : ""}`}
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  strokeWidth={2}
                >
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
                </svg>
              </button>

              {deleteExpanded && (
                <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg space-y-3">
                  <p className="text-sm text-red-800 font-semibold">
                    Achtung: Diese Aktion ist unwiderruflich.
                  </p>
                  <p className="text-xs text-red-700">
                    Alle Daten Ihrer Organisation — Assessments, Dokumente, Ereignisse und
                    Mitglieder — werden dauerhaft gelöscht. Dieser Vorgang kann nicht rückgängig
                    gemacht werden.
                  </p>
                  <form onSubmit={handleDeleteOrg} className="space-y-3">
                    <div>
                      <label className="block text-xs font-medium text-red-800 mb-1">
                        Geben Sie{" "}
                        <span className="font-mono font-bold">LÖSCHEN</span> ein, um zu bestätigen:
                      </label>
                      <input
                        type="text"
                        value={deleteConfirmInput}
                        onChange={(e) => setDeleteConfirmInput(e.target.value)}
                        placeholder="LÖSCHEN"
                        className="w-full border border-red-300 rounded-md px-3 py-2 text-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-ampel-rot/40 focus:border-ampel-rot bg-white"
                      />
                    </div>
                    {deleteError && (
                      <p className="text-xs text-red-700" role="alert">{deleteError}</p>
                    )}
                    <Button
                      type="submit"
                      variant="danger"
                      disabled={deleteConfirmInput !== "LÖSCHEN"}
                      loading={deleting}
                    >
                      {deleting ? "Wird gelöscht …" : "Organisation endgültig löschen"}
                    </Button>
                  </form>
                </div>
              )}
            </div>
          )}
        </div>
      </Section>
      )}
      </div>
    </div>
  );
}
