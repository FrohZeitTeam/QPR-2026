/**
 * Hinweis (#22): Tailwind v4 wird in dieser App CSS-first konfiguriert
 * (`@import "tailwindcss"` + `@theme` in app/globals.css). Diese Datei ist
 * deshalb KEIN aktiver Tailwind-Config — sie existiert, um die kanonischen
 * Tokens als typisierte TS-Werte für Konsumenten außerhalb des CSS-Pipelines
 * (z.B. Chart-Libs, dynamisch generierte SVGs, JS-Mail-Templates) bereit zu
 * stellen. Quelle bleibt packages/design-tokens/src/tokens.ts.
 *
 * Wenn die App jemals zu einem klassischen tailwind.config.ts-Setup zurück
 * migriert, lässt sich `theme.extend` direkt aus den hier re-exportierten
 * Objekten zusammenbauen.
 */

import {
  palette,
  spacing,
  radii,
  shadows,
  typography,
} from "../../packages/design-tokens/src/tokens";

const colors = Object.fromEntries(
  Object.entries(palette).map(([k, v]) => [k, v as string]),
);

const config = {
  theme: {
    extend: {
      colors,
      spacing: spacing as Record<string, string>,
      borderRadius: radii as Record<string, string>,
      boxShadow: shadows as Record<string, string>,
      fontFamily: {
        sans: (typography.sans as string).split(",").map((s) => s.trim().replace(/^"|"$/g, "")),
        mono: (typography.mono as string).split(",").map((s) => s.trim().replace(/^"|"$/g, "")),
      },
    },
  },
} as const;

export default config;
