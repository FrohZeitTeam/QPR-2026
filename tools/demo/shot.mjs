// Persona-Test-Helfer (R15+): loggt sich mit einer Test-Org ein und macht
// Full-Page-Screenshots beliebiger App-Routen gegen Prod.
//
// Aufruf:
//   EMAIL=... PASSWORD=... OUT=/tmp/r15-1 SHOTS="/dashboard,/cockpit/atlas" \
//   VIEWPORT=1440x900 node shot.mjs
//
// VIEWPORT=390x844 für Mobile-Personas (iPhone-ähnlich, touch).
// Dateinamen: <out>/<pfad-mit-_-statt-/>.png

import { chromium, request as pwRequest } from "playwright";
import { mkdirSync } from "node:fs";

const BASE = process.env.DEMO_BASE || "https://qpr.froehlichdienste.de";
const EMAIL = process.env.EMAIL;
const PASSWORD = process.env.PASSWORD;
const OUT = process.env.OUT || "/tmp/persona-shots";
const SHOTS = (process.env.SHOTS || "/dashboard").split(",").map((s) => s.trim()).filter(Boolean);
const [VW, VH] = (process.env.VIEWPORT || "1440x900").split("x").map(Number);

if (!EMAIL || !PASSWORD) {
  console.error("EMAIL und PASSWORD als ENV setzen.");
  process.exit(2);
}
mkdirSync(OUT, { recursive: true });

// Login per API (HttpOnly-Cookies) und Session in den Browser uebernehmen —
// robuster als UI-Fill; den UI-Login-Flow bewerten die Personas separat.
const api = await pwRequest.newContext({ baseURL: BASE });
const lr = await api.post("/auth/login", { data: { email: EMAIL, password: PASSWORD } });
if (!lr.ok()) {
  console.error("API-LOGIN FEHLGESCHLAGEN:", lr.status(), (await lr.text()).slice(0, 200));
  process.exit(3);
}
const storageState = await api.storageState();

const browser = await chromium.launch();
const ctx = await browser.newContext({
  viewport: { width: VW, height: VH },
  deviceScaleFactor: 2,
  isMobile: VW < 600,
  hasTouch: VW < 600,
  storageState,
});
const page = await ctx.newPage();
await page.goto(BASE + "/dashboard", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(1500);

for (const path of SHOTS) {
  const file = `${OUT}/${path.replace(/^\//, "").replace(/[/?&=]/g, "_") || "root"}.png`;
  try {
    await page.goto(BASE + path, { waitUntil: "networkidle", timeout: 25000 });
  } catch {
    await page.waitForTimeout(2500); // networkidle-Timeout: Stand trotzdem festhalten
  }
  await page.waitForTimeout(900);
  await page.screenshot({ path: file, fullPage: true });
  console.log("shot", path, "→", file);
}

await browser.close();
