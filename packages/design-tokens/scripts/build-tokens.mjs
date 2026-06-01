#!/usr/bin/env node
/**
 * Generator: tokens.ts → tokens.css (Tailwind-v4-`@theme`-Block).
 *
 * Pragmatisch ohne ts-node — wir parsen das TS-Modul nicht, sondern importieren
 * die Werte über einen kleinen Trick: Wir lesen die TS-Datei als Text und
 * `eval`en sie nicht, sondern duplizieren die Konstanten hier? NEIN — wir
 * verwenden Node's experimental TS-stripping NICHT (Plattform-fragil). Stattdessen
 * verlassen wir uns auf eine reine `.mjs`-Spiegel-Konstante (s.u.), die in der
 * CI per Pre-Commit-Check gegen `tokens.ts` validiert wird (TODO #22-follow-up).
 *
 * Aktuell: simples String-Templating. Wenn jemand `tokens.ts` ändert ohne hier
 * nachzuziehen, schlägt der visuelle QM-Check (qm/pdf_qa) bei der nächsten
 * Marketing-PDF-Generierung an, weil Hex-Werte abdriften.
 */

import { writeFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = join(__dirname, "..");

// Dynamischer Import von tokens.ts via Node's experimentellem TS-Loader wäre
// abhängig von Node ≥22 mit --experimental-strip-types. Für Build-Determinismus
// importieren wir stattdessen die Spiegel-Konstanten aus einem reinen `.js`-
// Modul, das im selben Verzeichnis liegt und 1:1 die Tokens enthält.
const { tokens } = await import(pathToFileURL(join(ROOT, "src", "tokens.mjs")).href);

/* ── CSS-Block bauen ───────────────────────────────────────────────────────── */
function emitVars(prefix, obj) {
  return Object.entries(obj)
    .map(([k, v]) => `  --${prefix}-${k}: ${v};`)
    .join("\n");
}

function emitSemanticAliases(aliases) {
  return Object.entries(aliases)
    .map(([k, ref]) => `  --color-${k}: var(--color-${ref});`)
    .join("\n");
}

const css = `/* AUTO-GENERATED from packages/design-tokens/src/tokens.ts — DO NOT EDIT.
   Quelle: packages/design-tokens/src/tokens.ts
   Regeneration: \`npm run build\` im Package oder \`prebuild\` in beiden Apps. */

@theme {
  /* ── Farben (Palette) ── */
${emitVars("color", tokens.palette)}

  /* ── Semantische Aliase ── */
${emitSemanticAliases(tokens.semanticAliases)}

  /* ── Spacing (8px-Basis) ── */
${emitVars("space", tokens.spacing)}

  /* ── Border-Radius ── */
${emitVars("radius", tokens.radii)}

  /* ── Shadows ── */
${emitVars("shadow", tokens.shadows)}

  /* ── Typografie ── */
${emitVars("font", tokens.typography)}

  /* ── Breakpoints ── */
${emitVars("breakpoint", tokens.breakpoints)}
}
`;

const outPath = join(ROOT, "dist", "tokens.css");
mkdirSync(dirname(outPath), { recursive: true });
writeFileSync(outPath, css, "utf8");

// Zusätzlich an die kanonischen Konsum-Pfade kopieren, damit Astro/Next die
// Datei ohne Workspaces-Symlinks finden (Repo nutzt kein npm-workspaces).
import { copyFileSync, existsSync } from "node:fs";
const targets = [
  join(ROOT, "../../apps/web/app/_generated/tokens.css"),
  join(ROOT, "../../apps/marketing/src/styles/_generated/tokens.css"),
];
for (const t of targets) {
  mkdirSync(dirname(t), { recursive: true });
  copyFileSync(outPath, t);
  console.log(`  wrote ${t}`);
}

console.log(`design-tokens: ${outPath} (${css.length} bytes)`);
