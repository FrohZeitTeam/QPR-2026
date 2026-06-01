/**
 * QPR-2026 Design Tokens — runtime-Werte (ESM, ohne Build-Step lesbar).
 *
 * Hintergrund: Der Generator (scripts/build-tokens.mjs) läuft in beiden Apps
 * als prebuild-Schritt. Ein Import einer `.ts`-Datei würde dort ts-node oder
 * tsx als Dev-Dep erfordern und den Bootstrap fragiler machen. Stattdessen
 * leben die Werte hier in einer reinen `.mjs`, und `tokens.ts` re-exportiert
 * sie mit Typen für TS-Konsumenten.
 *
 * REGEL: Werte werden NUR hier geändert. `tokens.ts` ist eine reine Typ-Hülle.
 */

export const palette = {
  "petrol-900": "#0E3A4F",
  "petrol-700": "#1A5276",
  "petrol-500": "#1F6E9C",
  "petrol-200": "#AED6F1",
  "petrol-100": "#D6EAF8",
  "petrol-050": "#EBF5FB",

  "action-700": "#1A5276",
  "action-600": "#2471A3",
  "action-400": "#5DADE2",

  "ampel-a":    "#1E8449",
  "ampel-b":    "#B7950B",
  "ampel-c":    "#CA6F1E",
  "ampel-d":    "#A93226",
  "ampel-a-bg": "#E9F7EF",
  "ampel-b-bg": "#FEF9E7",
  "ampel-c-bg": "#FEF0E7",
  "ampel-d-bg": "#FDEAEA",
  "ampel-b-text": "#8a5a12",
  "ampel-c-text": "#b5510e",

  "urgent-bg":     "#FEF3C7",
  "urgent-border": "#FCD34D",
  "urgent-text":   "#92400E",

  "neutral-900": "#1C1C1E",
  "neutral-700": "#3A3A40",
  "neutral-600": "#4A4A52",
  "neutral-400": "#8E8E93",
  "neutral-300": "#C7C7CC",
  "neutral-200": "#E5E5EA",
  "neutral-100": "#F5F5F7",
  "white":       "#FFFFFF",
};

export const semanticAliases = {
  "primary":      "petrol-700",
  "primary-dark": "petrol-900",
  "primary-soft": "petrol-100",
  "accent":       "action-600",
  "surface":      "white",
  "surface-alt":  "neutral-100",
  "surface-dark": "petrol-050",
  "ink-900":      "neutral-900",
  "ink-600":      "neutral-600",
  "ink-300":      "neutral-400",
  "green":        "ampel-a",
  "green-soft":   "ampel-a-bg",
  "yellow":       "ampel-b",
  "yellow-soft":  "ampel-b-bg",
  "orange":       "ampel-c",
  "orange-soft":  "ampel-c-bg",
  "red":          "ampel-d",
  "red-soft":     "ampel-d-bg",
  "outline":      "neutral-200",
};

export const spacing = {
  "1":   "4px",
  "2":   "8px",
  "3":  "12px",
  "4":  "16px",
  "5":  "20px",
  "6":  "24px",
  "8":  "32px",
  "10": "40px",
  "12": "48px",
  "16": "64px",
  "20": "80px",
  "24": "96px",
};

export const radii = {
  "sm":   "6px",
  "md":  "10px",
  "lg":  "14px",
  "pill": "100px",
};

export const shadows = {
  "sm":  "0 1px 4px rgba(0,0,0,0.08)",
  "md":  "0 4px 16px rgba(0,0,0,0.10)",
  "lg":  "0 8px 32px rgba(0,0,0,0.12)",
  "cta": "0 4px 14px rgba(36,113,163,0.32)",
};

export const typography = {
  "sans": '"Inter", "Segoe UI", system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif',
  "mono": '"Courier New", Courier, monospace',
};

export const breakpoints = {
  "sm":  "640px",
  "md":  "768px",
  "lg": "1024px",
  "xl": "1280px",
};

export const tokens = {
  palette,
  semanticAliases,
  spacing,
  radii,
  shadows,
  typography,
  breakpoints,
};

export default tokens;
