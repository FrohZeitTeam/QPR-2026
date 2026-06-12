// R17b-Live-Verify: Wegwerf-Org → WENN-Box (konkrete Kriterien) + Drawer-CTA
// → Editor befüllt. Org wird am Ende NICHT gelöscht (kein Self-Delete-Endpoint
// für frische Orgs ohne Admin) — Cleanup separat via Admin.
import { chromium, request as pwRequest } from "playwright";
import { mkdirSync } from "node:fs";

const BASE = "https://qpr.froehlichdienste.de";
const OUT = process.env.OUT || "/tmp/r17b-verify";
const EMAIL = process.env.EMAIL;
const PASSWORD = process.env.PASSWORD;
const ONBOARD = process.env.ONBOARD === "1";
mkdirSync(OUT, { recursive: true });

const api = await pwRequest.newContext({ baseURL: BASE });

if (ONBOARD) {
  const or = await api.post("/api/org/onboard", {
    data: {
      org_name: "ZZ-Verify R17b (loeschen)",
      pruefteil: "1a",
      email: EMAIL,
      password: PASSWORD,
      first_name: "Verify",
      last_name: "Bot",
      agb_accepted: true,
      avv_accepted: true,
    },
  });
  console.log("onboard:", or.status());
  if (!or.ok() && or.status() !== 409) {
    console.error(await or.text());
    process.exit(2);
  }
}

// Login mit 429-Retry (Prod-Rate-Limit)
let storageState = null;
for (let i = 0; i < 5; i++) {
  const lr = await api.post("/auth/login", { data: { email: EMAIL, password: PASSWORD } });
  if (lr.ok()) { storageState = await api.storageState(); break; }
  console.log("login", lr.status(), "retry in 20s");
  await new Promise((r) => setTimeout(r, 20000));
}
if (!storageState) process.exit(3);

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 2, storageState });
const page = await ctx.newPage();

await page.goto(BASE + "/dashboard", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(1500);
for (const label of ["Später erinnern", "Überspringen", "Nicht mehr zeigen"]) {
  const skip = page.getByText(label, { exact: false }).first();
  if (await skip.isVisible().catch(() => false)) { await skip.click(); break; }
}

await page.goto(BASE + "/cockpit/atlas", { waitUntil: "networkidle" }).catch(() => {});
await page.waitForTimeout(2000);

// Pflicht mit Vorlage suchen: BtM wäre ideal, sonst Hygieneplan (sicher gemappt).
let opened = false;
for (const term of ["Betäubungsmittel", "BtM", "Hygieneplan", "Hygiene"]) {
  const search = page.locator("input[type=search], input[placeholder*=uch]").first();
  if (await search.isVisible().catch(() => false)) {
    await search.fill(term);
    await page.waitForTimeout(1200);
  }
  const card = page.locator("article[role=button]").first();
  if (await card.isVisible().catch(() => false)) {
    console.log("öffne Karte für:", term, "→", (await card.innerText()).split("\n")[0]);
    await card.click();
    await page.waitForTimeout(1500);
    opened = true;
    break;
  }
}
if (!opened) { console.error("keine Pflicht-Karte gefunden"); process.exit(4); }

await page.screenshot({ path: `${OUT}/1-drawer.png` });

// KapitelKarten sind Akkordeon-Buttons IM Drawer — über Rolle scopen,
// sonst matcht getByText die Seiten-Navigation hinter dem Backdrop.
const kapitel = (re) => page.getByRole("button", { name: re }).last();

const warum = kapitel(/Warum gilt das für Sie/i);
if (await warum.isVisible().catch(() => false)) {
  await warum.click();
  await page.waitForTimeout(800);
  await warum.scrollIntoViewIfNeeded();
  await page.screenshot({ path: `${OUT}/2-wenn-box.png` });
  console.log("WENN-Box geschossen");
}

const tplKapitel = kapitel(/Vorlagen|Templates/i);
if (await tplKapitel.isVisible().catch(() => false)) {
  await tplKapitel.click();
  await page.waitForTimeout(800);
}
const cta = page.getByRole("link", { name: /Vorlage öffnen/i }).first();
if (await cta.isVisible().catch(() => false)) {
  await cta.scrollIntoViewIfNeeded();
  await page.screenshot({ path: `${OUT}/3-cta.png` });
  await cta.click();
  await page.waitForLoadState("networkidle").catch(() => {});
  await page.waitForTimeout(3500); // start-html laden + Tiptap init
  console.log("editor-url:", page.url());
  await page.screenshot({ path: `${OUT}/4-editor.png`, fullPage: false });
  const text = await page.locator(".ProseMirror, [contenteditable=true]").first().innerText().catch(() => "");
  console.log("editor-chars:", text.length, "| anfang:", text.slice(0, 160).replace(/\n/g, " "));
} else {
  console.log("CTA 'Vorlage öffnen' nicht sichtbar (Deploy 10 noch nicht live?)");
}

await browser.close();
console.log("fertig");
