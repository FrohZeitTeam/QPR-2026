// E2E: (1) API — BtM-Pflicht liefert btm_bestandsblatt als Erstvorlage,
// (2) Editor-Deep-Link startet befüllt, (3) echter Drawer-Klickpfad zum CTA.
import { chromium, request as pwRequest } from "playwright";
import { mkdirSync } from "node:fs";

const BASE = "https://qpr.froehlichdienste.de";
const OUT = "/tmp/r17b-verify";
mkdirSync(OUT, { recursive: true });

const api = await pwRequest.newContext({ baseURL: BASE });
let storageState = null;
for (let i = 0; i < 5; i++) {
  const lr = await api.post("/auth/login", { data: { email: process.env.EMAIL, password: process.env.PASSWORD } });
  if (lr.ok()) { storageState = await api.storageState(); break; }
  console.log("login", lr.status(), "retry 20s");
  await new Promise((r) => setTimeout(r, 20000));
}
if (!storageState) process.exit(3);

// (1) API-Detail der BtM-Pflicht
const det = await api.get("/api/cockpit/atlas/pflichten/btm-dokumentation-haeuslich");
if (det.ok()) {
  const d = await det.json();
  const gv = (d.generator_vorlagen || []).map((v) => v.template_key);
  console.log("btm-dokumentation-haeuslich generator_vorlagen:", JSON.stringify(gv));
} else {
  console.log("detail-status:", det.status());
}

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 2, storageState });
const page = await ctx.newPage();

const killCoach = async () => {
  for (const label of ["Überspringen", "Später erinnern", "Nicht mehr zeigen"]) {
    const b = page.getByText(label, { exact: false }).first();
    if (await b.isVisible().catch(() => false)) { await b.click().catch(() => {}); await page.waitForTimeout(400); }
  }
};

// (2) Editor-Deep-Link (genau das Ziel des Drawer-CTA)
await page.goto(BASE + "/dokumente/drafts/btm_bestandsblatt", { waitUntil: "networkidle" }).catch(() => {});
await page.waitForTimeout(4000);
await killCoach();
const editorText = await page.locator(".ProseMirror, [contenteditable=true]").first().innerText().catch(() => "");
console.log("editor-chars:", editorText.length, "| anfang:", editorText.slice(0, 140).replace(/\n/g, " "));
await page.screenshot({ path: `${OUT}/5-editor-btm.png` });

// (3) Echter Klickpfad: Cockpit → "Alles zeigen" falls nötig → Karte mit Vorlage → CTA
await page.goto(BASE + "/cockpit/atlas", { waitUntil: "networkidle" }).catch(() => {});
await page.waitForTimeout(2000);
await killCoach();
const toggle = page.getByText("Alles zeigen", { exact: false }).first();
if (await toggle.isVisible().catch(() => false)) { await toggle.click(); await page.waitForTimeout(1500); }

const search = page.locator("input[type=search], input[placeholder*='uch']").first();
if (await search.isVisible().catch(() => false)) {
  await search.fill("Hygieneplan");
  await page.waitForTimeout(1500);
}
const card = page.locator("article[role=button]", { hasText: /Hygieneplan/i }).first();
const target = (await card.isVisible().catch(() => false)) ? card : page.locator("article[role=button]").first();
console.log("karte:", (await target.innerText().catch(() => "?")).split("\n").slice(0, 2).join(" / "));
await target.click();
await page.waitForTimeout(1500);

const tplKapitel = page.getByRole("button", { name: /Vorlagen|Templates/i }).last();
if (await tplKapitel.isVisible().catch(() => false)) {
  await tplKapitel.click();
  await page.waitForTimeout(800);
}
const cta = page.getByRole("link", { name: /Vorlage öffnen/i }).first();
if (await cta.isVisible().catch(() => false)) {
  await cta.scrollIntoViewIfNeeded();
  await page.screenshot({ path: `${OUT}/6-drawer-cta.png` });
  await cta.click();
  await page.waitForLoadState("networkidle").catch(() => {});
  await page.waitForTimeout(4000);
  console.log("nach CTA-Klick url:", page.url());
  const t2 = await page.locator(".ProseMirror, [contenteditable=true]").first().innerText().catch(() => "");
  console.log("editor2-chars:", t2.length);
  await page.screenshot({ path: `${OUT}/7-editor-via-cta.png` });
} else {
  await page.screenshot({ path: `${OUT}/6-kein-cta.png` });
  console.log("kein CTA — Screenshot 6-kein-cta.png");
}
await browser.close();
console.log("fertig");
