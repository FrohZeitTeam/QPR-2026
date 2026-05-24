/**
 * shoot.mjs — Frontend-Screenshots für visuelle Tests (authentifiziert).
 *
 * Loggt sich via API ein (Cookie-Jar des Browser-Kontexts), navigiert die
 * angegebenen Pfade und legt Full-Page-PNGs ab. Die Tester lesen die PNGs dann
 * mit dem Read-Tool VISUELL (Schönheit, Layout, Verzerrung, Konsistenz).
 *
 * Aufruf:
 *   node scripts/shoot.mjs <email> <password> <outdir> <pfad1> [pfad2 ...]
 * Optional: QPR_BASE (Default Live), QPR_VIEWPORT=mobile|desktop (Default desktop).
 *
 * Beispiel:
 *   node scripts/shoot.mjs t@x.de PW /tmp/shots /dashboard /readiness /dokumente /konto
 */
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import path from "node:path";

const [email, password, outdir, ...paths] = process.argv.slice(2);
const BASE = process.env.QPR_BASE || "https://qpr.froehlichdienste.de";
const MOBILE = (process.env.QPR_VIEWPORT || "desktop") === "mobile";

if (!email || !password || !outdir || paths.length === 0) {
  console.error("Usage: node shoot.mjs <email> <password> <outdir> <path...>");
  process.exit(2);
}
mkdirSync(outdir, { recursive: true });

const viewport = MOBILE ? { width: 390, height: 844 } : { width: 1366, height: 900 };

const browser = await chromium.launch();
const ctx = await browser.newContext({
  viewport,
  deviceScaleFactor: 2,
  ignoreHTTPSErrors: true,
});

// Login über den geteilten Cookie-Jar des Kontexts.
const login = await ctx.request.post(`${BASE}/auth/login`, {
  data: { email, password },
  headers: { "Content-Type": "application/json" },
});
console.log("login", login.status());

const page = await ctx.newPage();
for (const p of paths) {
  const url = `${BASE}${p}`;
  const file = path.join(outdir, (p.replace(/[^a-z0-9]+/gi, "_") || "root") + (MOBILE ? "_m" : "") + ".png");
  try {
    await page.goto(url, { waitUntil: "networkidle", timeout: 30000 });
    await page.waitForTimeout(1200); // Client-Render abwarten
    await page.screenshot({ path: file, fullPage: true });
    console.log("shot", p, "->", file);
  } catch (e) {
    console.log("FEHLER", p, String(e).slice(0, 120));
  }
}
await browser.close();
