/**
 * Document-Variables — Whitelist + Resolver fuer Tiptap-Variablen-Chips.
 *
 * Zentrale Quelle fuer im Editor erlaubte Variablen-Keys. Nur Keys aus dieser
 * Whitelist werden vom Resolver bedient — alles andere wirft, damit Vorlagen
 * nicht still inkonsistent gerendert werden (vgl. Issue #265 Acceptance:
 * fehlende Variablen sollen prominent erkannt werden).
 *
 * Tenant-Isolation: der ResolveContext traegt org_id immer mit. Keine ID
 * aus User-Input/Body — Aufrufer setzt sie aus dem Auth-Kontext.
 */

export const VARIABLE_WHITELIST = [
  "org.name",
  "org.adresse",
  "org.ik_nummer",
  "datum.heute",
  "datum.jahr",
  "qmb.name",
  "qmb.email",
] as const;

export type VariableKey = (typeof VARIABLE_WHITELIST)[number];

const WHITELIST_SET: ReadonlySet<string> = new Set(VARIABLE_WHITELIST);

export function isVariableKey(key: string): key is VariableKey {
  return WHITELIST_SET.has(key);
}

/**
 * Anzeige-Labels fuer den Variablen-Selector. Bewusst hier statt im UI-Layer,
 * damit Backend-/Tooling-Skripte (z.B. PDF-Render) dasselbe Mapping nutzen.
 */
export const VARIABLE_LABELS: Record<VariableKey, string> = {
  "org.name": "Organisation - Name",
  "org.adresse": "Organisation - Adresse",
  "org.ik_nummer": "Organisation - IK-Nummer",
  "datum.heute": "Datum - heute",
  "datum.jahr": "Datum - Jahr",
  "qmb.name": "QMB - Name",
  "qmb.email": "QMB - E-Mail",
};

export interface OrgVarSource {
  name?: string | null;
  adresse?: string | null;
  ik_nummer?: string | null;
}

export interface QmbVarSource {
  name?: string | null;
  email?: string | null;
}

/**
 * Resolve-Context. org_id muss aus dem Auth-Kontext kommen (NIE body/path),
 * konsistent mit dem ctx.org_id-Pattern im Backend.
 */
export interface ResolveContext {
  org_id: string;
  org?: OrgVarSource;
  qmb?: QmbVarSource;
  /** Optional: feste "Heute"-Zeit fuer deterministische PDF-Renders/Tests. */
  now?: Date;
}

const DATE_FMT = new Intl.DateTimeFormat("de-DE", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
});

/**
 * Loest einen Variablen-Key gegen den Context auf.
 *
 * @throws Error wenn `key` nicht in der Whitelist ist.
 * @returns Aufgeloester String — leerer String wenn die Quelle leer ist
 *          (fehlende Werte werden im UI als roter Chip markiert, hier
 *          bewusst kein Throw, damit der Editor nicht crasht).
 */
export function resolve(key: string, ctx: ResolveContext): string {
  if (!isVariableKey(key)) {
    throw new Error(`Unknown variable key: ${key}`);
  }
  const now = ctx.now ?? new Date();
  switch (key) {
    case "org.name":
      return ctx.org?.name ?? "";
    case "org.adresse":
      return ctx.org?.adresse ?? "";
    case "org.ik_nummer":
      return ctx.org?.ik_nummer ?? "";
    case "datum.heute":
      return DATE_FMT.format(now);
    case "datum.jahr":
      return String(now.getFullYear());
    case "qmb.name":
      return ctx.qmb?.name ?? "";
    case "qmb.email":
      return ctx.qmb?.email ?? "";
  }
}

export function isMissing(key: VariableKey, ctx: ResolveContext): boolean {
  // datum.* ist nie missing — System liefert immer einen Wert.
  if (key === "datum.heute" || key === "datum.jahr") return false;
  return resolve(key, ctx).trim() === "";
}
