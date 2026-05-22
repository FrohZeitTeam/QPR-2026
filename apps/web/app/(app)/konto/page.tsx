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
import { friendlyError } from "@/lib/errors";
import { roleLabel } from "@/lib/qb-labels";
import { AvvGateBanner } from "@/components/ui/AvvGateBanner";
import { TarifMatrix } from "@/components/ui/TarifMatrix";
import { UpgradeHint } from "@/components/ui/UpgradeHint";
import { hasCapability } from "@/lib/capabilities";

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

// ─── Section wrapper ──────────────────────────────────────────────────────────

function Section({
  id,
  title,
  children,
}: {
  id?: string;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div
      id={id}
      className="bg-white rounded-xl border border-gray-200 overflow-hidden scroll-mt-6"
    >
      <div className="px-6 py-4 border-b border-gray-100">
        <h2 className="font-semibold text-gray-800 text-base">{title}</h2>
      </div>
      <div className="px-6 py-5">{children}</div>
    </div>
  );
}

// ─── Formularfeld-Hilfskomponente ─────────────────────────────────────────────

function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: React.ReactNode;
}) {
  return (
    <div>
      <label className="block text-sm font-medium text-gray-700 mb-1">
        {label}
        {hint && (
          <span className="ml-1 font-normal text-gray-400 text-xs">({hint})</span>
        )}
      </label>
      {children}
    </div>
  );
}

const inputCls =
  "w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent disabled:bg-gray-50 disabled:text-gray-500";

// ─── Statusanzeige für gespeicherte Meldungen ─────────────────────────────────

function SaveMsg({ msg }: { msg: string | null }) {
  if (!msg) return null;
  const isError =
    msg.toLowerCase().includes("fehler") || msg.toLowerCase().includes("error");
  return (
    <span
      className={`text-sm ${isError ? "text-red-600" : "text-green-700"}`}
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
Der Auftraggeber (die Organisation) beauftragt den Auftragnehmer (QPR-2026 / Famora GmbH) mit der Verarbeitung personenbezogener Daten im Rahmen der Qualitätsprüfungs-Vorbereitung für vollstationäre Pflegeeinrichtungen.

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
Diese AGB gelten für alle Leistungen der QPR-2026-Plattform (Famora GmbH) gegenüber Organisationen im Pflegebereich.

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
Verantwortlicher im Sinne der DSGVO ist die Famora GmbH.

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
              className="mt-0.5 h-4 w-4 rounded border-gray-300 text-[#2E86C1] focus:ring-[#2E86C1]"
            />
            <span className="text-sm text-gray-700">
              Ich akzeptiere die vorstehende Vereinbarung im Namen der Organisation und bestätige,
              dass ich dazu berechtigt bin.
            </span>
          </label>

          {err && (
            <p className="text-xs text-red-600" role="alert">
              {err}
            </p>
          )}

          <div className="flex justify-end gap-3">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-sm text-gray-600 bg-white border border-gray-300 rounded-md hover:bg-gray-50 transition-colors"
            >
              Abbrechen
            </button>
            <button
              type="button"
              onClick={handleAccept}
              disabled={!checked || saving}
              className="px-4 py-2 text-sm font-medium text-white bg-[#2E86C1] rounded-md hover:bg-[#236898] disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              {saving ? "Wird akzeptiert …" : "Verbindlich akzeptieren"}
            </button>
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
        <span className="w-4 h-4 border-2 border-gray-300 border-t-[#2E86C1] rounded-full animate-spin" />
        Vereinbarungen werden geladen …
      </p>
    );
  }

  if (error) {
    return (
      <p className="text-sm text-red-600" role="alert">
        {error}
      </p>
    );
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
                  ? "border-[#2E86C1]/40 bg-[#EBF5FB]"
                  : "border-gray-200 bg-white"
              }`}
            >
              <div className="space-y-0.5 flex-1">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-sm font-medium text-gray-800">
                    {info.title}
                  </span>
                  {isAvv && (
                    <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold bg-[#2E86C1] text-white uppercase tracking-wide">
                      Art. 28 DSGVO
                    </span>
                  )}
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
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-green-700 bg-green-50 border border-green-200 px-2.5 py-1 rounded-full">
                    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                    </svg>
                    Akzeptiert
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-amber-700 bg-amber-50 border border-amber-200 px-2.5 py-1 rounded-full">
                    Ausstehend
                  </span>
                )}

                {isInhaber && (
                  <button
                    type="button"
                    onClick={() => setModalAgreement(agr)}
                    className="px-3 py-1.5 text-xs font-medium text-[#2E86C1] border border-[#2E86C1] rounded-md hover:bg-[#2E86C1] hover:text-white transition-colors"
                  >
                    {agr.up_to_date ? "Ansehen" : "Ansehen & akzeptieren"}
                  </button>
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
      <Field label="Aktuelles Passwort">
        <input
          type="password"
          value={currentPw}
          onChange={(e) => setCurrentPw(e.target.value)}
          autoComplete="current-password"
          required
          className={inputCls}
        />
      </Field>
      <Field label="Neues Passwort" hint="mind. 10 Zeichen">
        <input
          type="password"
          value={newPw}
          onChange={(e) => setNewPw(e.target.value)}
          autoComplete="new-password"
          required
          minLength={10}
          className={inputCls}
        />
      </Field>
      <div className="flex items-center gap-3">
        <button
          type="submit"
          disabled={saving}
          className="px-4 py-2 bg-[#2E86C1] text-white text-sm font-medium rounded-md hover:bg-[#236898] disabled:opacity-50 transition-colors"
        >
          {saving ? "Wird geändert …" : "Passwort ändern"}
        </button>
        {msg && (
          <span
            className={`text-sm ${msg.type === "success" ? "text-green-700" : "text-red-600"}`}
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

const VENDOR_OPTIONS: { value: ImportVendor | ""; label: string }[] = [
  { value: "", label: "Automatisch erkennen" },
  { value: "snap", label: "snap" },
  { value: "medifox", label: "MEDIFOX DAN" },
  { value: "vivendi", label: "Vivendi" },
  { value: "myneva", label: "myneva" },
  { value: "generic", label: "Generisch (CSV)" },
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

      <div className="rounded-lg border border-[#2E86C1]/40 bg-[#EBF5FB] px-4 py-3">
        <p className="text-xs text-gray-700">
          <span className="font-semibold">Hinweis:</span> Es werden ausschließlich
          Betriebsstammdaten importiert — keine Patientendaten.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Field label="CSV-Datei">
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,text/csv"
            onChange={handleFileChange}
            className="block w-full text-sm text-gray-600 file:mr-3 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-medium file:bg-[#2E86C1] file:text-white hover:file:bg-[#236898] file:cursor-pointer"
          />
        </Field>
        <Field label="Pflegesoftware" hint="optional">
          <select
            value={vendor}
            onChange={(e) => setVendor(e.target.value as ImportVendor | "")}
            className={`${inputCls} bg-white`}
          >
            {VENDOR_OPTIONS.map((o) => (
              <option key={o.value || "auto"} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </Field>
      </div>

      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={handlePreview}
          disabled={!file || previewing}
          className="px-4 py-2 bg-white border border-[#2E86C1] text-[#2E86C1] text-sm font-medium rounded-md hover:bg-[#2E86C1] hover:text-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {previewing ? "Wird geprüft …" : "Vorschau"}
        </button>
        {successMsg && (
          <span className="text-sm text-green-700" role="status" aria-live="polite">
            {successMsg}
          </span>
        )}
      </div>

      {error && (
        <p className="text-sm text-red-600" role="alert">
          {error}
        </p>
      )}

      {preview && (
        <div className="space-y-4 border-t border-gray-100 pt-5">
          <div className="flex items-center gap-2 flex-wrap">
            <h3 className="text-sm font-semibold text-gray-700">
              Erkannte Felder
            </h3>
            <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold bg-gray-100 text-gray-600 uppercase tracking-wide">
              Quelle: {preview.vendor}
            </span>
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
            <div className="flex items-center gap-3 pt-1">
              <button
                type="button"
                onClick={handleApply}
                disabled={applying}
                className="px-4 py-2 bg-[#2E86C1] text-white text-sm font-medium rounded-md hover:bg-[#236898] disabled:opacity-50 transition-colors"
              >
                {applying ? "Wird übernommen …" : "Übernehmen"}
              </button>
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
  const [invitePassword, setInvitePassword] = useState("");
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
        password: invitePassword,
        first_name: inviteFirstName,
        last_name: inviteLastName,
        role: inviteRole,
      };
      await apiFetch("/api/org/members/invite", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setInviteMsg({
        type: "success",
        text: `${inviteFirstName} ${inviteLastName} wurde erfolgreich eingeladen.`,
      });
      setInviteEmail("");
      setInviteFirstName("");
      setInviteLastName("");
      setInvitePassword("");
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

  // Leitung-Label abhängig von pruefteil
  const leitungLabel =
    org?.pruefteil === "1b"
      ? "Betreuungsleitung (§ 53b SGB XI)"
      : "Pflegedienstleitung (§ 71 SGB XI)";

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Seitenüberschrift */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Konto</h1>
        <p className="text-sm text-gray-500 mt-1">
          Profil, Organisation, Vereinbarungen und Sicherheit verwalten
        </p>
      </div>

      {/* AVV-Gate-Banner */}
      {org && !org.avv_accepted && (
        <AvvGateBanner avvAccepted={false} anchorHref="#vereinbarungen" />
      )}

      {/* ── Profil ── */}
      <Section title="Mein Profil">
        <form onSubmit={handleProfileSave} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Field label="Vorname">
              <input
                type="text"
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                className={inputCls}
                required
              />
            </Field>
            <Field label="Nachname">
              <input
                type="text"
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                className={inputCls}
                required
              />
            </Field>
          </div>
          <Field label="Telefon" hint="optional">
            <input
              type="tel"
              value={profilePhone}
              onChange={(e) => setProfilePhone(e.target.value)}
              className={inputCls}
            />
          </Field>
          <div className="flex items-center gap-3">
            <button
              type="submit"
              disabled={profileSaving}
              className="px-4 py-2 bg-[#2E86C1] text-white text-sm font-medium rounded-md hover:bg-[#236898] disabled:opacity-50 transition-colors"
            >
              {profileSaving ? "Wird gespeichert …" : "Speichern"}
            </button>
            <SaveMsg msg={profileMsg} />
          </div>
        </form>
      </Section>

      {/* ── Organisation ── */}
      {!loadingOrg && org && (
        <Section title="Organisation">
          <form onSubmit={handleOrgSave} className="space-y-6">

            {/* Basisdaten */}
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <Field label="Name der Einrichtung">
                  <input
                    type="text"
                    value={orgName}
                    onChange={(e) => setOrgName(e.target.value)}
                    disabled={!isInhaber}
                    className={inputCls}
                    required
                  />
                </Field>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Prüfteil</label>
                  <span className="inline-flex items-center px-3 py-2 bg-gray-100 rounded-md text-sm text-gray-700 font-medium">
                    {org.pruefteil}
                  </span>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <Field label="IK-Nummer" hint="optional">
                  <input
                    type="text"
                    value={orgIkNumber}
                    onChange={(e) => setOrgIkNumber(e.target.value)}
                    disabled={!isInhaber}
                    className={inputCls}
                  />
                </Field>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Tarif
                  </label>
                  <span className="inline-flex items-center px-3 py-2 bg-gray-100 rounded-md text-sm text-gray-700 font-medium capitalize">
                    {org.subscription_tier}
                  </span>
                </div>
              </div>
            </div>

            {/* Block: Adresse */}
            <div>
              <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
                Adresse
              </h3>
              <div className="space-y-3">
                <Field label="Straße und Hausnummer" hint="optional">
                  <input
                    type="text"
                    value={orgStreet}
                    onChange={(e) => setOrgStreet(e.target.value)}
                    disabled={!isInhaber}
                    className={inputCls}
                  />
                </Field>
                <div className="grid grid-cols-3 gap-4">
                  <Field label="PLZ" hint="optional">
                    <input
                      type="text"
                      value={orgPostalCode}
                      onChange={(e) => setOrgPostalCode(e.target.value)}
                      disabled={!isInhaber}
                      className={inputCls}
                    />
                  </Field>
                  <div className="col-span-2">
                    <Field label="Ort" hint="optional">
                      <input
                        type="text"
                        value={orgCity}
                        onChange={(e) => setOrgCity(e.target.value)}
                        disabled={!isInhaber}
                        className={inputCls}
                      />
                    </Field>
                  </div>
                </div>
                <Field label="Land" hint="optional">
                  <input
                    type="text"
                    value={orgCountry}
                    onChange={(e) => setOrgCountry(e.target.value)}
                    disabled={!isInhaber}
                    className={inputCls}
                  />
                </Field>
              </div>
            </div>

            {/* Block: Rechtliche Angaben */}
            <div>
              <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
                Rechtliche Angaben
              </h3>
              <div className="space-y-3">
                <div className="grid grid-cols-2 gap-4">
                  <Field label="Rechtlicher Name" hint="optional">
                    <input
                      type="text"
                      value={orgLegalName}
                      onChange={(e) => setOrgLegalName(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="z. B. Pflege GmbH & Co. KG"
                      className={inputCls}
                    />
                  </Field>
                  <Field label="Rechtsform" hint="optional">
                    <input
                      type="text"
                      value={orgRechtsform}
                      onChange={(e) => setOrgRechtsform(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="z. B. GmbH, e.V., gGmbH"
                      className={inputCls}
                    />
                  </Field>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <Field label="USt-IdNr." hint="optional">
                    <input
                      type="text"
                      value={orgUstId}
                      onChange={(e) => setOrgUstId(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="DE123456789"
                      className={inputCls}
                    />
                  </Field>
                  <Field label="Handelsregisternummer" hint="optional">
                    <input
                      type="text"
                      value={orgRegisterNo}
                      onChange={(e) => setOrgRegisterNo(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="HRB 12345"
                      className={inputCls}
                    />
                  </Field>
                </div>
              </div>
            </div>

            {/* Block: Verantwortliche */}
            <div>
              <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
                Verantwortliche
              </h3>
              <div className="space-y-3">
                <Field label="Geschäftsführung / Trägervertretung" hint="optional">
                  <input
                    type="text"
                    value={orgManagerName}
                    onChange={(e) => setOrgManagerName(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="Vor- und Nachname"
                    className={inputCls}
                  />
                </Field>
                <div className="grid grid-cols-2 gap-4">
                  <Field label={leitungLabel} hint="optional">
                    <input
                      type="text"
                      value={orgLeitungName}
                      onChange={(e) => setOrgLeitungName(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="Vor- und Nachname"
                      className={inputCls}
                    />
                  </Field>
                  <Field label="Qualifikation Leitung" hint="optional">
                    <input
                      type="text"
                      value={orgLeitungQual}
                      onChange={(e) => setOrgLeitungQual(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="z. B. Examinierte Pflegefachkraft"
                      className={inputCls}
                    />
                  </Field>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <Field label="Datenschutzbeauftragter (Name)" hint="optional">
                    <input
                      type="text"
                      value={orgDsbName}
                      onChange={(e) => setOrgDsbName(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="Vor- und Nachname oder Organisation"
                      className={inputCls}
                    />
                  </Field>
                  <Field label="DSB Kontakt" hint="optional">
                    <input
                      type="text"
                      value={orgDsbContact}
                      onChange={(e) => setOrgDsbContact(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="E-Mail oder Telefon"
                      className={inputCls}
                    />
                  </Field>
                </div>
              </div>
            </div>

            {/* Block: Funktionsträger & Versorgungsprofil */}
            <div>
              <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
                Funktionsträger &amp; Versorgungsprofil
              </h3>
              <p className="text-xs text-gray-500 mb-3">
                Diese Angaben fließen direkt in generierte Dokumente (Organigramm,
                Notfallplan, Hygiene-, QM- und Datenschutzunterlagen) ein und erhöhen
                deren Prüfungstauglichkeit.
              </p>
              <div className="space-y-3">
                <Field label="Träger / Geschäftsführung" hint="optional">
                  <input
                    type="text"
                    value={orgTraegerName}
                    onChange={(e) => setOrgTraegerName(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="Trägername oder Geschäftsführung"
                    className={inputCls}
                  />
                </Field>
                <div className="grid grid-cols-2 gap-4">
                  <Field label="Stellv. Leitung (Name)" hint="optional">
                    <input
                      type="text"
                      value={orgStellvName}
                      onChange={(e) => setOrgStellvName(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="Vor- und Nachname"
                      className={inputCls}
                    />
                  </Field>
                  <Field label="Qualifikation Stellv." hint="optional">
                    <input
                      type="text"
                      value={orgStellvQual}
                      onChange={(e) => setOrgStellvQual(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="z. B. Examinierte Pflegefachkraft"
                      className={inputCls}
                    />
                  </Field>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <Field label="Leitung — Mobil/Notfall" hint="optional">
                    <input
                      type="tel"
                      value={orgLeitungMobil}
                      onChange={(e) => setOrgLeitungMobil(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="+49 …"
                      className={inputCls}
                    />
                  </Field>
                  <Field label="Hygienebeauftragte/r" hint="optional">
                    <input
                      type="text"
                      value={orgHygieneBeauftragter}
                      onChange={(e) => setOrgHygieneBeauftragter(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="Vor- und Nachname"
                      className={inputCls}
                    />
                  </Field>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <Field label="Qualitätsbeauftragte/r (QMB)" hint="optional">
                    <input
                      type="text"
                      value={orgQmbName}
                      onChange={(e) => setOrgQmbName(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="Vor- und Nachname"
                      className={inputCls}
                    />
                  </Field>
                  <Field label="Pflegesoftware" hint="optional">
                    <input
                      type="text"
                      value={orgPflegesoftware}
                      onChange={(e) => setOrgPflegesoftware(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="z. B. MediFox, DAN, Vivendi"
                      className={inputCls}
                    />
                  </Field>
                </div>
                <Field label="Versorgungsgebiet" hint="optional">
                  <input
                    type="text"
                    value={orgVersorgungsgebiet}
                    onChange={(e) => setOrgVersorgungsgebiet(e.target.value)}
                    disabled={!isInhaber}
                    placeholder="z. B. Stadtteile / Landkreis"
                    className={inputCls}
                  />
                </Field>
                <Field label="Leistungsspektrum" hint="optional">
                  <textarea
                    value={orgLeistungsspektrum}
                    onChange={(e) => setOrgLeistungsspektrum(e.target.value)}
                    disabled={!isInhaber}
                    rows={2}
                    placeholder="z. B. Grundpflege, Behandlungspflege (HKP), Hauswirtschaft, §45b-Betreuung"
                    className={inputCls}
                  />
                </Field>
              </div>
            </div>

            {/* Block: Kontakt & Abrechnung */}
            <div>
              <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
                Kontakt &amp; Abrechnung
              </h3>
              <div className="space-y-3">
                <div className="grid grid-cols-2 gap-4">
                  <Field label="Telefon" hint="optional">
                    <input
                      type="tel"
                      value={orgPhone}
                      onChange={(e) => setOrgPhone(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="+49 30 …"
                      className={inputCls}
                    />
                  </Field>
                  <Field label="Website" hint="optional">
                    <input
                      type="url"
                      value={orgWebsite}
                      onChange={(e) => setOrgWebsite(e.target.value)}
                      disabled={!isInhaber}
                      placeholder="https://…"
                      className={inputCls}
                    />
                  </Field>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <Field label="Kontakt-E-Mail" hint="optional">
                    <input
                      type="email"
                      value={orgContactEmail}
                      onChange={(e) => setOrgContactEmail(e.target.value)}
                      disabled={!isInhaber}
                      className={inputCls}
                    />
                  </Field>
                  <Field label="Rechnungs-E-Mail" hint="optional">
                    <input
                      type="email"
                      value={orgBillingEmail}
                      onChange={(e) => setOrgBillingEmail(e.target.value)}
                      disabled={!isInhaber}
                      className={inputCls}
                    />
                  </Field>
                </div>
                <Field label="Rechnungsadresse" hint="optional">
                  <textarea
                    value={orgBillingAddress}
                    onChange={(e) => setOrgBillingAddress(e.target.value)}
                    disabled={!isInhaber}
                    rows={3}
                    placeholder="Straße, PLZ Ort (falls abweichend)"
                    className={`${inputCls} resize-none`}
                  />
                </Field>
              </div>
            </div>

            {/* Nur Inhaber kann speichern */}
            {isInhaber ? (
              <div className="flex items-center gap-3 pt-1">
                <button
                  type="submit"
                  disabled={orgSaving}
                  className="px-4 py-2 bg-[#2E86C1] text-white text-sm font-medium rounded-md hover:bg-[#236898] disabled:opacity-50 transition-colors"
                >
                  {orgSaving ? "Wird gespeichert …" : "Speichern"}
                </button>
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

      {/* ── Tarif & Funktionen ── */}
      {!loadingOrg && org && (
        <Section title="Tarif & Funktionen">
          <TarifMatrix org={org} />
        </Section>
      )}

      {/* ── Stammdaten-Import (Pflegesoftware) — Capability: integration ── */}
      {isInhaber && (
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
              description="Importieren Sie Betriebsstammdaten per CSV-Export direkt aus Ihrer Pflegesoftware. Diese Funktion ist im Integration-Tarif verfügbar."
            />
          )}
        </Section>
      )}

      {/* ── Rechtliche Vereinbarungen ── */}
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

      {/* ── Mitglieder ── */}
      {canManageMembers && (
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
                        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-gray-600">
                          {roleLabel(m.role)}
                        </span>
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
              <div className="grid grid-cols-2 gap-4">
                <Field label="Vorname">
                  <input
                    type="text"
                    value={inviteFirstName}
                    onChange={(e) => setInviteFirstName(e.target.value)}
                    className={inputCls}
                    required
                  />
                </Field>
                <Field label="Nachname">
                  <input
                    type="text"
                    value={inviteLastName}
                    onChange={(e) => setInviteLastName(e.target.value)}
                    className={inputCls}
                    required
                  />
                </Field>
              </div>
              <Field label="E-Mail-Adresse">
                <input
                  type="email"
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  className={inputCls}
                  required
                />
              </Field>
              <Field label="Passwort">
                <input
                  type="password"
                  value={invitePassword}
                  onChange={(e) => setInvitePassword(e.target.value)}
                  autoComplete="new-password"
                  className={inputCls}
                  required
                  minLength={8}
                />
              </Field>
              <Field label="Rolle">
                <select
                  value={inviteRole}
                  onChange={(e) => setInviteRole(e.target.value as UserRole)}
                  className={`${inputCls} bg-white`}
                  required
                >
                  {invitableRoles.map((r) => (
                    <option key={r} value={r}>
                      {roleLabel(r)}
                    </option>
                  ))}
                </select>
              </Field>
              <div className="flex items-center gap-3">
                <button
                  type="submit"
                  disabled={inviteSaving}
                  className="px-4 py-2 bg-[#2E86C1] text-white text-sm font-medium rounded-md hover:bg-[#236898] disabled:opacity-50 transition-colors"
                >
                  {inviteSaving ? "Wird eingeladen …" : "Mitglied einladen"}
                </button>
                {inviteMsg && (
                  <span
                    className={`text-sm ${inviteMsg.type === "success" ? "text-green-700" : "text-red-600"}`}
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
      <Section title="Passwort ändern">
        <PasswordChangeSection />
      </Section>

      {/* ── Datenschutz ── */}
      <Section title="Datenschutz">
        <div className="space-y-5">
          <div>
            <p className="text-sm text-gray-700 font-medium mb-1">Meine Daten exportieren</p>
            <p className="text-xs text-gray-500 mb-3">
              Laden Sie alle Daten Ihrer Organisation als JSON-Datei herunter (DSGVO Art. 20).
            </p>
            <button
              type="button"
              onClick={handleExport}
              disabled={exporting}
              className="inline-flex items-center gap-2 px-4 py-2 bg-white border border-gray-300 text-gray-700 text-sm font-medium rounded-md hover:bg-gray-50 hover:border-gray-400 transition-colors disabled:opacity-50"
            >
              {exporting ? (
                <span className="w-4 h-4 border-2 border-gray-400 border-t-transparent rounded-full animate-spin" />
              ) : (
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              )}
              Daten herunterladen
            </button>
            {exportError && (
              <p className="mt-2 text-xs text-red-600" role="alert">{exportError}</p>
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
                        className="w-full border border-red-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-red-400 focus:border-transparent bg-white"
                      />
                    </div>
                    {deleteError && (
                      <p className="text-xs text-red-700" role="alert">{deleteError}</p>
                    )}
                    <button
                      type="submit"
                      disabled={deleteConfirmInput !== "LÖSCHEN" || deleting}
                      className="px-4 py-2 bg-red-700 text-white text-sm font-medium rounded-md hover:bg-red-800 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
                    >
                      {deleting ? "Wird gelöscht …" : "Organisation endgültig löschen"}
                    </button>
                  </form>
                </div>
              )}
            </div>
          )}
        </div>
      </Section>

      {/* Abmelden */}
      <div className="flex justify-end">
        <button
          onClick={handleLogout}
          className="px-4 py-2 bg-white border border-gray-300 text-gray-700 text-sm font-medium rounded-md hover:bg-gray-50 hover:border-gray-400 transition-colors"
        >
          Abmelden
        </button>
      </div>
    </div>
  );
}
