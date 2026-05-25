/**
 * Tarif-Capabilities für QPR-2026 (Phase 5 Pricing/Tarif-UI).
 *
 * Backend liefert in GET /api/org:
 *   - tier: "free" | "basis" | "pro" | "integration" | "trial"
 *   - tier_label: menschenlesbares Label
 *   - capabilities: string[] (effektive Freischaltungen für die Org)
 *
 * Diese Datei kapselt die Frontend-Logik:
 *   - hasCapability(org, cap): prüft die effektiven Capabilities der Org
 *   - CAPABILITY_TIER: ab welchem Tarif eine Capability erstmals freigeschaltet ist
 *     (für „ab Pro"/„ab Integration"-Hinweise)
 *   - tierBadgeStyle(tier): Tailwind-Klassen für das Tarif-Badge
 *
 * WICHTIG: Quelle der Wahrheit sind die vom Backend gelieferten `capabilities`.
 * Während eines aktiven Trials enthält dieses Array die Pro-Caps, sodass
 * hasCapability() im Trial automatisch true für Pro-Features liefert — ohne
 * Sonderfall. Die Tier→Capability-Tabelle hier ist nur Fallback/Referenz.
 */

import type { Org } from "./types";

// ─── Capability-Konstanten ─────────────────────────────────────────────────────

export type Capability =
  | "diagnose"
  | "mappe"
  | "events"
  | "generator"
  | "word_export"
  | "dual_use"
  | "versioning"
  | "integration"
  | "multi_site";

export const CAPABILITY = {
  DIAGNOSE: "diagnose",
  MAPPE: "mappe",
  EVENTS: "events",
  GENERATOR: "generator",
  WORD_EXPORT: "word_export",
  DUAL_USE: "dual_use",
  VERSIONING: "versioning",
  INTEGRATION: "integration",
  MULTI_SITE: "multi_site",
} as const satisfies Record<string, Capability>;

// ─── Tarife ────────────────────────────────────────────────────────────────────

export type Tier = "free" | "basis" | "pro" | "multi" | "integration" | "trial";

/** Die kaufbaren Tarife (Trial ist kein eigener Kauf-Tarif). */
export const PURCHASABLE_TIERS: Exclude<Tier, "trial">[] = [
  "free",
  "basis",
  "pro",
  "multi",
  "integration",
];

/**
 * Tarif → erstmals freigeschaltete Capabilities (monoton, additiv).
 * Referenz / Fallback, falls `org.capabilities` fehlt.
 */
export const TIER_CAPABILITIES: Record<Exclude<Tier, "trial">, Capability[]> = {
  free: ["diagnose"],
  basis: ["diagnose", "mappe", "events"],
  pro: [
    "diagnose",
    "mappe",
    "events",
    "generator",
    "word_export",
    "dual_use",
    "versioning",
  ],
  // Multi-Zugang (199 €, Träger-Bündel #100): voller Pro-Umfang + Mehr-Standort.
  multi: [
    "diagnose",
    "mappe",
    "events",
    "generator",
    "word_export",
    "dual_use",
    "versioning",
    "multi_site",
  ],
  integration: [
    "diagnose",
    "mappe",
    "events",
    "generator",
    "word_export",
    "dual_use",
    "versioning",
    "integration",
    "multi_site",
  ],
};

/**
 * Welcher (kaufbare) Tarif schaltet eine Capability ERSTMALS frei?
 * Genutzt für „ab Basis/Pro/Integration"-Hinweise.
 */
export const CAPABILITY_TIER: Record<Capability, Exclude<Tier, "trial">> = {
  diagnose: "free",
  mappe: "basis",
  events: "basis",
  generator: "pro",
  word_export: "pro",
  dual_use: "pro",
  versioning: "pro",
  integration: "integration",
  multi_site: "multi",
};

// ─── Tarif-Labels & Reihenfolge ────────────────────────────────────────────────

/** Anzeige-Reihenfolge / Rang eines Tarifs (Trial ~ Pro-Vorschau). */
export const TIER_RANK: Record<Tier, number> = {
  free: 0,
  basis: 1,
  pro: 2,
  trial: 2,
  multi: 3,
  integration: 4,
};

export const TIER_LABEL: Record<Exclude<Tier, "trial">, string> = {
  free: "Free / Diagnose",
  basis: "Basis",
  pro: "Pro",
  multi: "Multi-Zugang",
  integration: "Integration",
};

// ─── hasCapability ─────────────────────────────────────────────────────────────

/**
 * Prüft, ob die Organisation eine bestimmte Capability nutzen darf.
 *
 * Bevorzugt das vom Backend gelieferte `org.capabilities`-Array (Quelle der
 * Wahrheit, deckt auch Trial = Pro-Vorschau korrekt ab). Fehlt das Array,
 * wird defensiv aus `tier` bzw. `subscription_tier` abgeleitet.
 */
export function hasCapability(
  org: Org | null | undefined,
  cap: Capability
): boolean {
  if (!org) return false;

  // Bevorzugt: explizite Capabilities vom Backend (inkl. Trial-Vorschau).
  if (Array.isArray(org.capabilities)) {
    return org.capabilities.includes(cap);
  }

  // Fallback: aus tier ableiten.
  const tier = resolveTier(org);
  if (tier === "trial") {
    // Trial = Pro-Vorschau (alle Pro-Caps, aber kein integration/multi_site).
    return TIER_CAPABILITIES.pro.includes(cap);
  }
  return TIER_CAPABILITIES[tier].includes(cap);
}

/** Liefert den effektiven Tarif einer Org (defensiv normalisiert). */
export function resolveTier(org: Org | null | undefined): Tier {
  if (!org) return "free";
  const raw = (org.tier ?? org.subscription_tier ?? "free").toLowerCase();
  if (
    raw === "free" ||
    raw === "basis" ||
    raw === "pro" ||
    raw === "multi" ||
    raw === "integration" ||
    raw === "trial"
  ) {
    return raw;
  }
  // Träger-Standort: subscription_tier="standort", Backend liefert tier="multi"
  // (normalize_tier). Falls nur der Rohwert ankommt, defensiv als multi behandeln.
  if (raw === "standort") return "multi";
  // Unbekannter Wert (z. B. „demo") → defensiv free.
  return "free";
}

/** Menschenlesbares Tarif-Label (bevorzugt Backend-`tier_label`). */
export function tierLabel(org: Org | null | undefined): string {
  // Kundenfreundliche Labels — interne Tier-Namen (Basis/Pro/Integration) werden
  // NICHT nach außen kommuniziert, da es kundenseitig nur einen Tarif gibt.
  const tier = resolveTier(org);
  if (tier === "trial") return "Testphase";
  if (tier === "free") return "Kostenlose Diagnose";
  if (tier === "multi") return "Multi-Zugang"; // Träger-Bündel (kundenseitig kommuniziert)
  return "Vollzugang"; // basis/pro/integration → Vollzugang
}

/**
 * Hat die Org einen aktiven bezahlten Vollzugang? Defensiv: alles außer
 * free/trial gilt als bezahlt (zukunftssicher, falls Backend einen neuen
 * Tier-Wert wie "vollzugang" sendet).
 */
export function isPaidTier(org: Org | null | undefined): boolean {
  const tier = resolveTier(org);
  return tier !== "free" && tier !== "trial";
}

/**
 * Hinweis-Text „ab <Tarif>" für eine fehlende Capability.
 * Beispiel: lockHint("generator") → "ab Pro".
 */
export function lockHint(cap: Capability): string {
  // Es gibt kundenseitig nur EINEN bezahlten Tarif (Vollzugang). Zusatzmodule
  // (integration/multi_site) werden separat angefragt, kein Tarif-Upgrade.
  if (cap === "integration" || cap === "multi_site") {
    return "Zusatzmodul";
  }
  return "im Vollzugang";
}

// ─── tierBadgeStyle ────────────────────────────────────────────────────────────

/**
 * Tailwind-Klassen (bg/text/border) für ein Tarif-Badge je Tarif.
 * Trial nutzt die Petrol-Akzentfarbe wie der TrialBanner.
 */
export function tierBadgeStyle(tier: Tier): string {
  switch (tier) {
    case "free":
      return "bg-gray-100 text-gray-600 border-gray-300";
    case "basis":
      return "bg-emerald-50 text-emerald-700 border-emerald-300";
    case "pro":
      return "bg-[#eaf4fb] text-[#1A5276] border-[#2E86C1]/40";
    case "multi":
      return "bg-indigo-50 text-indigo-700 border-indigo-300";
    case "integration":
      return "bg-violet-50 text-violet-700 border-violet-300";
    case "trial":
      return "bg-[#eaf4fb] text-[#1A5276] border-[#2E86C1]/40";
    default:
      return "bg-gray-100 text-gray-600 border-gray-300";
  }
}
