/**
 * TypeScript types derived from backend Pydantic schemas.
 * Keep in sync with: apps/backend/app/schemas/*.py
 */

// ─── Auth / User ──────────────────────────────────────────────────────────────

export type UserRole = "inhaber" | "qmb" | "pflegekraft";

export interface User {
  id: number;
  email: string;
  phone: string | null;
  first_name: string;
  last_name: string;
  org_id: number;
  role: UserRole;
  is_active: boolean;
  created_at: string; // ISO datetime
  /** E-Mail-Eigentum bestätigt? Gate fürs Hochladen echter Patientendaten. */
  verified_email?: boolean;
  /** Onboarding-Coach #232: wenn true, blendet das Frontend den Walkthrough aus. */
  onboarding_coach_dismissed?: boolean;
  /** R&D-Admin-Flag — entkoppelt von role=inhaber. Whitelist via ADMIN_EMAILS-ENV. */
  is_admin?: boolean;
}

export interface UserUpdateMe {
  phone?: string | null;
  first_name?: string;
  last_name?: string;
}

// ─── Organisation ─────────────────────────────────────────────────────────────

export type Pruefteil = "1a" | "1b";

// ── Multi-Zugang / Portfolio (#100) ──────────────────────────────────────────

export interface PortfolioItem {
  org_id: number;
  name: string;
  pruefteil: Pruefteil | null;
  role: string;
  is_primary: boolean;
  is_standort: boolean;
  has_check: boolean;
  overall_ampel: string;        // gruen | gelb | rot | grau | n/a
  overall_score: number | null;
  bereiche_rot: number;
  last_updated: string | null;
}

export interface PortfolioResponse {
  orgs: PortfolioItem[];
  anzahl: number;
}

export interface StandortCreateRequest {
  name: string;
  pruefteil: Pruefteil;
  ik_number?: string | null;
  street?: string | null;
  postal_code?: string | null;
  city?: string | null;
}

export interface Org {
  id: number;
  name: string;
  pruefteil: Pruefteil;
  ik_number: string | null;
  street: string | null;
  postal_code: string | null;
  city: string | null;
  country: string;
  contact_email: string | null;
  subscription_tier: string;
  is_active: boolean;
  created_at: string;
  // Neue Stammdaten-Felder (Backend v2)
  legal_name: string | null;
  rechtsform: string | null;
  ust_id: string | null;
  register_no: string | null;
  manager_name: string | null;
  dsb_name: string | null;
  dsb_contact: string | null;
  leitung_name: string | null;
  leitung_qualifikation: string | null;
  phone: string | null;
  website: string | null;
  billing_email: string | null;
  billing_address: string | null;
  // Funktionsträger & Versorgungsprofil (Backend v5)
  traeger_name: string | null;
  leitung_mobil: string | null;
  stellv_leitung_name: string | null;
  stellv_leitung_qualifikation: string | null;
  hygiene_beauftragter: string | null;
  qmb_name: string | null;
  versorgungsgebiet: string | null;
  leistungsspektrum: string | null;
  pflegesoftware: string | null;
  avv_accepted: boolean;
  has_logo?: boolean;
  offers_aki?: boolean;
  offers_phkp?: boolean;
  lifecycle_opt_out?: boolean;
  // Demo/Trial fields (Backend v3 — defensive: may be absent)
  trial_ends_at?: string | null;
  trial_active?: boolean;
  trial_days_left?: number;
  // Backend v4 — defensiv: kann fehlen
  is_demo?: boolean;
  // Tarif/Pricing (Backend v5 / Phase 5) — defensiv: kann fehlen
  tier?: TierKey;
  tier_label?: string;
  capabilities?: string[];
}

/** Tarif-Schlüssel (Phase 5). Trial zeigt die Pro-Vorschau. */
export type TierKey = "free" | "basis" | "pro" | "multi" | "integration" | "trial";

export interface OrgUpdateRequest {
  name?: string;
  pruefteil?: Pruefteil;
  ik_number?: string | null;
  street?: string | null;
  postal_code?: string | null;
  city?: string | null;
  country?: string;
  contact_email?: string | null;
  // Neue Felder
  legal_name?: string | null;
  rechtsform?: string | null;
  ust_id?: string | null;
  register_no?: string | null;
  manager_name?: string | null;
  dsb_name?: string | null;
  dsb_contact?: string | null;
  leitung_name?: string | null;
  leitung_qualifikation?: string | null;
  phone?: string | null;
  website?: string | null;
  billing_email?: string | null;
  billing_address?: string | null;
  // Funktionsträger & Versorgungsprofil
  traeger_name?: string | null;
  leitung_mobil?: string | null;
  stellv_leitung_name?: string | null;
  stellv_leitung_qualifikation?: string | null;
  hygiene_beauftragter?: string | null;
  qmb_name?: string | null;
  versorgungsgebiet?: string | null;
  leistungsspektrum?: string | null;
  pflegesoftware?: string | null;
  offers_aki?: boolean;
  offers_phkp?: boolean;
}

// ─── Stammdaten-Import (Pflegesoftware) ───────────────────────────────────────

export type ImportVendor =
  | "snap"
  | "medifox"
  | "vivendi"
  | "myneva"
  | "generic";

export interface StammdatenImportUnmapped {
  column: string;
  value: string;
}

export interface StammdatenImportResult {
  vendor: string;
  mapped: Record<string, string>;
  unmapped: StammdatenImportUnmapped[];
  applied: boolean;
}

// ─── Rechtliche Vereinbarungen ────────────────────────────────────────────────

export type AgreementDocType = "avv" | "agb" | "datenschutz";

export interface AgreementStatus {
  doc_type: AgreementDocType;
  current_version: string;
  accepted_version: string | null;
  accepted_at: string | null;
  up_to_date: boolean;
}

export interface AgreementAcceptRequest {
  doc_type: AgreementDocType;
  version: string;
}

export interface MemberInviteRequest {
  email: string;
  /** Optional: fehlt es, generiert der Server ein sicheres Zufallspasswort. */
  password?: string | null;
  first_name: string;
  last_name: string;
  role: UserRole;
  phone?: string | null;
}

export interface MemberRoleUpdateRequest {
  role: UserRole;
}

// ─── Onboarding ───────────────────────────────────────────────────────────────

export interface OrgOnboardRequest {
  org_name: string;
  pruefteil: Pruefteil;
  email: string;
  password: string;
  first_name: string;
  last_name: string;
  phone?: string | null;
  ik_number?: string | null;
  street?: string | null;
  postal_code?: string | null;
  city?: string | null;
  agb_accepted: boolean;
  avv_accepted: boolean;
}

// ─── Catalog ──────────────────────────────────────────────────────────────────

export interface CatalogItem {
  id: number;
  item_code: string;
  text: string;
  help_text: string | null;
  evidence_hint: string | null;
  sort_order: number;
}

/** Eingabeart eines Aspekts (QPR-Feinschliff). */
export type Bewertungstyp = "ABCD" | "binaer" | "freitext";

export interface CatalogAspect {
  id: number;
  qb_key: string;
  qb_title: string;
  aspect_code: string;
  aspect_title: string;
  sort_order: number;
  // QPR-Feinschliff: steuert die Eingabeart im Wizard
  bewertungstyp: Bewertungstyp;
  auftragsabhaengig: boolean;
  filter_hinweis: string | null;
  items: CatalogItem[];
}

export interface CatalogVersionMeta {
  id: number;
  pruefteil: string;
  version: string;
  valid_from: string; // ISO date
  is_active: boolean;
  created_at: string;
}

export interface CatalogTree {
  version: CatalogVersionMeta;
  aspects: CatalogAspect[];
  total_items: number;
}

// ─── Readiness ────────────────────────────────────────────────────────────────

// QPR-Feinschliff: A/B/C/D (personenbezogen), ja/nein/tnz (binär), entfaellt/offen
// + Altwerte (erfuellt/teilweise/nicht_zutreffend) für Alt-Assessments.
export type AnswerStatus =
  | "erfuellt"
  | "teilweise"
  | "offen"
  | "nicht_zutreffend"
  | "A"
  | "B"
  | "C"
  | "D"
  | "entfaellt"
  | "ja"
  | "nein"
  | "tnz";
export type AssessmentStatus = "in_progress" | "completed" | "archived";
export type AmpelValue = "gruen" | "gelb" | "rot" | "n/a";

export interface AssessmentListItem {
  id: number;
  public_token: string;
  org_id: number;
  version_id: number;
  title: string | null;
  /** Prüfjahr (#Versionierung) — ordnet den Check einem Jahr zu. */
  pruefjahr: number;
  status: AssessmentStatus;
  created_by_user_id: number | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AnswerResponse {
  id: number;
  org_id: number;
  assessment_id: number;
  item_id: number;
  status: AnswerStatus;
  note: string | null;
  // QPR-Feinschliff: bei C/D-Einstufung — bereits negative Folgen eingetreten?
  negative_folgen: boolean | null;
  answered_by_user_id: number | null;
  answered_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface QbScoreDetail {
  score: number | null;
  ampel: AmpelValue;
  items_total: number;
  items_answered: number;
  items_excluded: number;
  // QPR-Feinschliff (Welle 2): typ-bewusste Bewertung
  bewertungstyp: Bewertungstyp;
  /** Verteilung der Status, z. B. {"A":3,"C":1,"offen":2}. */
  counts: Record<string, number>;
  /** Schlechtester Status (handlungsleitend), z. B. "C"|"D"|"nein"|null. */
  worst: string | null;
  /** Keine offenen Aspekte. */
  vollstaendig: boolean;
  /** Nur binär: alle mit „ja" beantwortet. */
  alle_ja: boolean | null;
}

export interface AssessmentDetail {
  id: number;
  public_token: string;
  org_id: number;
  version_id: number;
  title: string | null;
  pruefjahr: number;
  status: AssessmentStatus;
  created_by_user_id: number | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
  // scores
  overall_score: number | null;
  overall_ampel: AmpelValue;
  total_items: number;
  total_answered: number;
  total_excluded: number;
  qb_scores: Record<string, QbScoreDetail>;
  // answers
  answers: AnswerResponse[];
}

export interface GapItem {
  item_id: number;
  item_code: string;
  text: string;
  evidence_hint: string | null;
  status: AnswerStatus;
  note: string | null;
  aspect_code: string;
  aspect_title: string;
  // QPR-Feinschliff: typ-bewusste Lückenliste
  bewertungstyp: Bewertungstyp;
  negative_folgen: boolean | null;
  answer_id: number | null;
}

export interface GapsResponse {
  assessment_id: number;
  gaps_by_qb: Record<string, GapItem[]>;
  total_gaps: number;
}

/** KI-Maßnahme zu einer Readiness-Lücke (Issue #228). */
export interface KiAction {
  title: string;
  detail: string;
  effort_estimate: "gering" | "mittel" | "hoch";
  links_to_template?: string | null;
}

/** Antwort von GET /api/readiness/assessments/{ref}/gaps/{gap_id}/ai-actions. */
export interface KiActionsResponse {
  item_code: string;
  actions: KiAction[];
  cached: boolean;
  ki_enabled: boolean;
  hint: string | null;
}

export interface AssessmentCreateRequest {
  title?: string;
  pruefteil?: string;
  /** Prüfjahr (#Versionierung) — optional; ohne Angabe setzt der Server das aktuelle Jahr. */
  pruefjahr?: number;
}

// ── Jahres-Verlauf (#Versionierung) ──────────────────────────────────────────

export interface VerlaufJahr {
  pruefjahr: number;
  assessment_id: number;
  public_token: string;
  title: string | null;
  completed_at: string | null;
  overall_score: number | null;
  overall_ampel: string;
  qb_ampeln: Record<string, string>;
  /** Veränderung des Bearbeitungsstands ggü. Vorjahr (null beim ersten Jahr). */
  score_delta: number | null;
  /** qb_key → "besser" | "schlechter" | "gleich" (ggü. Vorjahr). */
  qb_changes: Record<string, string>;
}

export interface VerlaufResponse {
  jahre: VerlaufJahr[];
  anzahl_jahre: number;
}

export interface AnswerUpsertRequest {
  status: AnswerStatus;
  note?: string | null;
  // Bei C/D-Einstufung: bereits negative Folgen eingetreten? (→ D statt C)
  negative_folgen?: boolean | null;
}

// ─── Documents ───────────────────────────────────────────────────────────────

/** Lebenszyklus-Status eines Dokuments (Phase 2). */
export type DocStatus =
  | "entwurf"
  | "in_pruefung"
  | "freigegeben"
  | "abgelaufen"
  | "archiviert";

export interface Document {
  id: number;
  org_id: number;
  qb_key: string | null;
  doc_type: string;
  title: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  sha256: string;
  valid_from: string | null; // ISO date
  valid_until: string | null;
  uploaded_by_user_id: number | null;
  created_at: string;
  updated_at: string;
  // Backend v4 — defensiv: kann fehlen
  is_generated?: boolean;
  // Verknüpfung zur Generator-Vorlage (für Dual-Use-Varianten) — defensiv: kann fehlen
  generator_template_id?: string | null;
  // Mappen-Soll-Slot-Modell (Phase 1) — defensiv: kann fehlen
  slot_key?: string | null;
  // Dokument-Lebenszyklus (Phase 2)
  status: DocStatus;
  version: number;
  is_released: boolean;
  review_date: string | null; // ISO date
  released_at: string | null; // ISO datetime
  reviewed_at: string | null; // ISO date
  document_group_id: number | null;
  bound_template_id: string | null;
  change_note: string | null;
}

export interface DocumentUpdateRequest {
  qb_key?: string | null;
  doc_type?: string | null;
  title?: string | null;
  valid_from?: string | null;
  valid_until?: string | null;
  // Metadaten (immer erlaubt)
  slot_key?: string | null;
  bound_template_id?: string | null;
  responsible_user_id?: number | null;
  review_date?: string | null;
}

// ─── Dokument-Workflow (Phase 2) ───────────────────────────────────────────────

export interface DocumentReleaseRequest {
  valid_from?: string | null;
  valid_until?: string | null;
  review_date?: string | null;
  change_note?: string | null;
}

export interface DocumentRejectRequest {
  reason: string;
}

export interface DocumentNewVersionRequest {
  change_note?: string | null;
}

// ─── Generator ────────────────────────────────────────────────────────────────

export interface GeneratorTemplateExtraField {
  key: string;
  label: string;
  multiline?: boolean;
}

/**
 * Dual-Use-Variante einer generierten Vorlage (z. B. Aushang/Notfallkarte/Formular).
 * Backend liefert pro Template `variants` (leer, wenn keine).
 */
export interface GeneratorTemplateVariant {
  key: string;        // z. B. "aushang", "karte", "formular"
  label: string;      // z. B. "Aushang (A3)"
  fillable: boolean;
  docx: boolean;
}

export interface GeneratorTemplate {
  id: string;
  title: string;
  doc_type: string;
  qb_key: string | null;
  classification: string;
  description: string;
  extra_fields: GeneratorTemplateExtraField[];
  // Dual-Use-Varianten (Backend-Erweiterung) — defensiv: kann fehlen
  variants?: GeneratorTemplateVariant[];
}

export interface MappeRequest {
  qb_filter?: string[] | null;
}

// ─── Mappen-Soll-Slot-Modell (Phase 1) ────────────────────────────────────────

/** Status eines Slots in der Mappen-Soll-Ansicht. */
export type SlotStatus =
  | "leer"
  | "entwurf"
  | "eigendokument"
  | "freigegeben"
  | "laeuft_ab"
  | "abgelaufen"
  | "nicht_erforderlich";

/** Art eines Slots. */
export type SlotKind = "dokument" | "praxisnachweis";

/** Knapp gehaltene Dokument-Referenz innerhalb eines Slots. */
export interface SlotDocument {
  id: number;
  title: string;
  is_generated: boolean;
  released_at: string | null;
  valid_until: string | null;
  doc_status: string;
}

export interface MappeSlot {
  slot_key: string;
  qb_key: string;
  title: string;
  kind: SlotKind;
  status: SlotStatus;
  required: boolean;
  expiry_relevant: boolean;
  generator_template_id: string | null;
  can_generate: boolean;
  upload_hint?: string;
  accepts_doc_types: string[];
  item_codes: string[];
  requirements?: DocRequirement[];
  documents: SlotDocument[];
}

export interface DocRequirement {
  text: string;
  pn: boolean;          // nur per Praxisnachweis (echte Daten) erfüllbar
  norm?: string | null;
}

export interface MappeSlotsResponse {
  pruefteil: string;
  slots: MappeSlot[];
}

export interface CoverageOverall {
  slots_required: number;
  slots_fulfilled: number;
  slots_in_progress: number;
  coverage_percent: number;
  draft_coverage_percent: number;
}

export interface CoverageByQb {
  qb_key: string;
  slots_required: number;
  slots_fulfilled: number;
  coverage_percent: number;
  status_counts: Record<string, number>;
}

export interface CoverageWarningItem {
  slot_key: string;
  qb_key: string;
  title: string;
  valid_until?: string | null;
}

export interface MappeCoverage {
  pruefteil: string;
  overall: CoverageOverall;
  by_qb: CoverageByQb[];
  warnings: {
    expiring_soon: CoverageWarningItem[];
    expired: CoverageWarningItem[];
  };
}

// ─── Events ───────────────────────────────────────────────────────────────────

export type EventType =
  | "sturz"
  | "beschwerde"
  | "gewalt_vernachlaessigung"
  | "medikationsfehler"
  | "dekubitus"
  | "infektion"
  | "beinahe_ereignis"
  | "sonstiges";

export type SeverityType = "niedrig" | "mittel" | "hoch" | "kritisch";
export type EventStatusType = "offen" | "in_bearbeitung" | "erledigt";
export type QbKeyType = "QB1" | "QB2" | "QB3" | "QB4" | "QB5";

export interface EventAction {
  id: number;
  org_id: number;
  event_id: number;
  action_text: string;
  responsible_user_id: number | null;
  due_date: string | null; // ISO date
  done_at: string | null;
  result_text: string | null;
  created_at: string;
  updated_at: string;
}

export interface Event {
  id: number;
  org_id: number;
  event_type: EventType;
  severity: SeverityType;
  occurred_at: string; // ISO datetime
  sample_person_ref: string | null;
  qb_key: QbKeyType | null;
  title: string;
  description: string;
  status: EventStatusType;
  reported_by_user_id: number | null;
  closed_at: string | null;
  created_at: string;
  updated_at: string;
  actions: EventAction[];
}

export interface EventCreateRequest {
  event_type: EventType;
  severity: SeverityType;
  occurred_at: string;
  title: string;
  description: string;
  sample_person_ref?: string | null;
  qb_key?: QbKeyType | null;
}

export interface EventUpdateRequest {
  event_type?: EventType;
  severity?: SeverityType;
  occurred_at?: string;
  title?: string;
  description?: string;
  sample_person_ref?: string | null;
  qb_key?: QbKeyType | null;
  status?: EventStatusType;
}

export interface EventActionCreateRequest {
  action_text: string;
  responsible_user_id?: number | null;
  due_date?: string | null;
}

export interface EventActionUpdateRequest {
  action_text?: string;
  responsible_user_id?: number | null;
  due_date?: string | null;
  done_at?: string | null;
  result_text?: string | null;
}

// ─── Config ───────────────────────────────────────────────────────────────────

export interface ConfigResponse {
  pruefteil_options: string[];
  roles: string[];
}

// ─── API Error ────────────────────────────────────────────────────────────────

export interface ApiError {
  status: number;
  detail: string;
}

// ─── Personalstamm (Mitarbeiter & Qualifikationen) ────────────────────────────

export interface StaffMember {
  id: number;
  first_name: string;
  last_name: string;
  email: string | null;
  phone: string | null;
  functions: string[];
  primary_qualification: string | null;
  qualification_date: string | null;
  weiterbildung_ue: number | null;
  additional_qualifications: Record<string, unknown>[];
  training_history: Record<string, unknown>[];
  employment_date: string | null;
  is_active: boolean;
  created_at: string;
}

export const STAFF_FUNCTIONS: { key: string; label: string }[] = [
  { key: "leitung", label: "Leitung" },
  { key: "stellv_leitung", label: "Stellv. Leitung" },
  { key: "verantwortliche_fachkraft", label: "Verantwortl. Fachkraft" },
  { key: "qmb", label: "QMB" },
  { key: "hygiene_beauftragter", label: "Hygienebeauftragte:r" },
  { key: "ersthelfer", label: "Ersthelfer:in" },
  { key: "datenschutzbeauftragter", label: "Datenschutzbeauftragte:r" },
  { key: "pflegefachkraft", label: "Pflegefachkraft" },
  { key: "pflegehilfskraft", label: "Pflegehilfskraft" },
  { key: "betreuungskraft", label: "Betreuungskraft (§ 53b)" },
  { key: "verwaltung", label: "Verwaltung" },
];

export const STAFF_FUNCTION_LABELS: Record<string, string> = Object.fromEntries(
  STAFF_FUNCTIONS.map((f) => [f.key, f.label])
);

// ─── Fristen-Wächter / „Heute"-Überblick (#14) ──────────────────────────────────
export interface CockpitDocItem {
  id: number;
  title: string;
  qb_key: string | null;
  doc_type: string;
  frist: string; // ISO date
  tage_bis: number; // negativ = überfällig
  kind: "abgelaufen" | "faellig";
}

export interface CockpitActionItem {
  id: number;
  event_id: number;
  event_title: string;
  action_text: string;
  due_date: string; // ISO date
  tage_bis: number;
  kind: "ueberfaellig" | "faellig";
}

export interface CockpitToday {
  alles_gruen: boolean;
  total: number;
  dokumente: CockpitDocItem[];
  massnahmen: CockpitActionItem[];
}

// ─── QM-Prüfsiegel (#18, Verzeichnis #230) ──────────────────────────────────────
export interface SealStatus {
  eligible: boolean;
  org_name: string;
  pruefteil: Pruefteil | null;
  ampel: string;
  completed_at: string | null;
  stand: string | null;
  code: string;
  /** Opt-In ins öffentliche /siegel-Verzeichnis (Issue #230). */
  public_listed: boolean;
}

export interface SealVerify {
  valid: boolean;
  org_name: string;
  pruefteil: Pruefteil | null;
  stand: string | null;
}

/** Mutation für PATCH /api/org/seal-optin (Issue #230). */
export interface SealOptInResponse {
  public_seal_optin: boolean;
}

// ─── Digest / Routine (P5) ────────────────────────────────────────────────────

export type DigestKind =
  | "weekly_overview"
  | "training_guard"
  | "event_routine_weekly"
  | "event_routine_monthly";

export interface DigestSubscription {
  digest_kind: DigestKind;
  enabled: boolean;
  /** 0=Mo..6=So; null = Default (Montag) */
  weekday: number | null;
  /** CSV der Rollen, z.B. 'inhaber,qmb' */
  recipients_role: string;
  updated_at: string;
}

export interface DigestSettingsResponse {
  subscriptions: DigestSubscription[];
}

export interface DigestSubscriptionIn {
  digest_kind: DigestKind;
  enabled: boolean;
  weekday: number | null;
  recipients_role: string;
}

export interface DigestSettingsUpdate {
  subscriptions: DigestSubscriptionIn[];
}

export interface DigestRow {
  category: string;
  text: string;
  extra: Record<string, unknown>;
}

export interface DigestPreviewResponse {
  kind: DigestKind;
  period_key: string;
  item_count: number;
  rows: DigestRow[];
}

// ─── Fall-/Plausibilitäts-Modul (Projekt P3, R2) ───────────────────────────────

export type CaseMobilitaet = "mobil" | "eingeschr" | "immobil";
export type CaseKognition = "unauffaellig" | "leicht_mittel" | "schwer";
export type CaseHkpAufwand = "keiner" | "gering" | "hoch";
export type CaseStatus = "aktiv" | "archiviert";
export type GliedIntern =
  | "bedarf"
  | "planung"
  | "durchfuehrung"
  | "wirksamkeit"
  | "nachsteuerung";
export type CaseSignal = "stark" | "teil" | "offen" | "nz";
export type SignalStrang = "ergebnisqualitaet" | "schutz" | "info";
export type CaseSchwere = "hinweis" | "risiko" | "schwer";

export interface CareCase {
  public_token: string;
  org_id: number;
  pruefteil: Pruefteil;
  person_ref: string;
  mobilitaet: CaseMobilitaet | null;
  kognition: CaseKognition | null;
  hkp_aufwand: CaseHkpAufwand | null;
  in_musterstichprobe: boolean;
  status: CaseStatus;
  created_at: string;
  updated_at: string;
}

export interface CaseCreateRequest {
  person_ref: string;
  pruefteil?: Pruefteil;
  mobilitaet?: CaseMobilitaet | null;
  kognition?: CaseKognition | null;
  hkp_aufwand?: CaseHkpAufwand | null;
  in_musterstichprobe?: boolean;
}

export interface ChainGlied {
  glied_intern: GliedIntern;
  kettenglied: string;
  signal: CaseSignal;
  signal_strang: SignalStrang;
  item_code: string | null;
}

export interface CaseChain {
  qb_key: string;
  aspect_code: string;
  glieder: ChainGlied[];
}

export interface CaseFinding {
  id: number | null;
  regel_code: string;
  qb_key: string;
  aspect_code: string;
  item_code: string | null;
  schwere: CaseSchwere;
  signal_strang: SignalStrang;
  begruendung: string;
  vertretbar: boolean | null;
}

export interface StrangResult {
  ampel: AmpelValue | "grau";
  schwaechste_glieder: Array<{
    qb_key: string;
    aspect_code: string;
    glied_intern: GliedIntern;
    kettenglied?: string;
    signal?: CaseSignal;
    item_code?: string | null;
    begruendung?: string;
  }>;
}

export interface CasePlausibilityDetail {
  case: {
    public_token: string;
    person_ref: string;
    mobilitaet: CaseMobilitaet | null;
    kognition: CaseKognition | null;
    hkp_aufwand: CaseHkpAufwand | null;
    pruefteil: Pruefteil;
    in_musterstichprobe: boolean;
    status: CaseStatus;
  };
  chains: CaseChain[];
  findings: CaseFinding[];
  straenge: Record<string, StrangResult>;
  disclaimer: string;
  fachabnahme_aktiv: boolean;
}

export interface ChainLinkUpdateRequest {
  qb_key: string;
  item_code?: string | null;
  signal: CaseSignal;
  signal_strang?: SignalStrang;
  belegt_durch_event_id?: number | null;
  note?: string | null;
}

export interface StichprobeVorschlag {
  vorschlag: Array<{
    public_token: string;
    person_ref: string;
    mobilitaet: CaseMobilitaet | null;
    kognition: CaseKognition | null;
    hkp_aufwand: CaseHkpAufwand | null;
    ergebnis_ampel: string | null;
  }>;
  schwaechste_glieder: Array<Record<string, unknown>>;
  ziel: number;
  disclaimer: string;
}

// ─── R&D Research-Page (Admin) ───────────────────────────────────────────────
// Mirror der Pydantic-Schemas in apps/backend/app/schemas/research_question.py

export type ResearchStatus = "offen" | "in-research" | "abgeschlossen";
export type ResearchPrioritaet = "p0" | "p1" | "p2";
export type ResearchKategorie =
  | "klinisch"
  | "regulatorisch"
  | "technisch"
  | "atlas-coverage"
  | "fachlich";

export interface ResearchQuestionListItem {
  id: string;
  titel: string;
  kategorie: ResearchKategorie | string;
  prioritaet: ResearchPrioritaet | string;
  status: ResearchStatus | string;
  upload_count: number;
  created_at: string;
  updated_at: string;
}

export interface ResearchUpload {
  id: number;
  question_id: string;
  filename: string;
  size_bytes: number;
  content_type: string;
  uploaded_by_user_id: number | null;
  uploaded_at: string;
  notiz: string | null;
}

export interface ResearchQuestionDetail {
  id: string;
  titel: string;
  kategorie: ResearchKategorie | string;
  frage: string;
  erwartete_quellen: string | null;
  akzeptanzkriterien: string | null;
  atlas_pflicht_ids: string[];
  prioritaet: ResearchPrioritaet | string;
  status: ResearchStatus | string;
  created_at: string;
  updated_at: string;
  uploads: ResearchUpload[];
}

export interface ResearchUploadResponse {
  upload_id: number;
  question_id: string;
  filename: string;
  size_bytes: number;
}
