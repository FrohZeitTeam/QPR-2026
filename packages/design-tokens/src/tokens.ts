/**
 * QPR-2026 Design Tokens — Typed Public API.
 *
 * Diese Datei ist die TS-Hülle: sie re-exportiert die Werte aus `tokens.mjs`
 * (single source of truth, ESM) und versieht sie mit `as const`-Typen für
 * TS-Konsumenten (App-Charts, Style-Util-Funktionen, etc.).
 *
 * Hintergrund #22: Die App (Next 16 / Tailwind v4) und das Marketing (Astro 5
 * / Tailwind v4) hatten zwei divergente `@theme`-Blöcke. Konsolidierte Quelle
 * lebt jetzt unter packages/design-tokens; der CSS-Generator
 * (scripts/build-tokens.mjs) emittiert daraus tokens.css, das beide Apps via
 * prebuild-Schritt in ihre `_generated/`-Pfade kopieren.
 *
 * REGEL: Werte ändert man in `tokens.mjs`. `tokens.ts` ist nur die Typ-Hülle.
 */

import {
  palette as paletteRaw,
  semanticAliases as semanticAliasesRaw,
  spacing as spacingRaw,
  radii as radiiRaw,
  shadows as shadowsRaw,
  typography as typographyRaw,
  breakpoints as breakpointsRaw,
} from "./tokens.mjs";

export const palette = paletteRaw as Readonly<Record<string, string>>;
export const semanticAliases = semanticAliasesRaw as Readonly<Record<string, string>>;
export const spacing = spacingRaw as Readonly<Record<string, string>>;
export const radii = radiiRaw as Readonly<Record<string, string>>;
export const shadows = shadowsRaw as Readonly<Record<string, string>>;
export const typography = typographyRaw as Readonly<Record<string, string>>;
export const breakpoints = breakpointsRaw as Readonly<Record<string, string>>;

export const tokens = {
  palette,
  semanticAliases,
  spacing,
  radii,
  shadows,
  typography,
  breakpoints,
} as const;

export type Tokens = typeof tokens;
export default tokens;
