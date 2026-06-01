#!/usr/bin/env node
// Generiert app/_generated/tokens.css aus packages/design-tokens, FALLS verfuegbar.
// Im Docker-Build-Container ist packages/design-tokens nicht erreichbar (Build-Context
// ist apps/web). Wir versuchen die Generation; bei Fehler skippen wir mit Hinweis,
// vorausgesetzt die committed _generated/tokens.css existiert bereits.
import { existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const root = resolve(__dirname, "../../..");
const tokensScript = resolve(root, "packages/design-tokens/scripts/build-tokens.mjs");
const generated = resolve(__dirname, "../app/_generated/tokens.css");

if (existsSync(tokensScript)) {
  const r = spawnSync("node", [tokensScript], { stdio: "inherit" });
  process.exit(r.status ?? 0);
}

if (existsSync(generated)) {
  console.warn("[design-tokens] Source missing, using committed _generated/tokens.css.");
  process.exit(0);
}

console.error("[design-tokens] Neither source script nor generated tokens found.");
process.exit(1);
