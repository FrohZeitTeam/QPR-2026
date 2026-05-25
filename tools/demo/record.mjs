// Nimmt das QPR-2026-Demovideo gegen Prod auf:
//  1) Seedet per API eine Wegwerf-Demo-Org + ausgefüllte Bestandsaufnahme (alle grün/gelb)
//  2) verifiziert die Demo-E-Mail (SSH→Container), damit kein Hinweis-Banner stört
//  3) zeichnet einen beschrifteten Rundgang auf (Untertitel + Schritt-Zeitstempel)
//  4) räumt die Demo-Org wieder auf
//
// Voraussetzung: `npm install` + `npx playwright install chromium`.
// Mit DEMO_BASE überschreibbar (Default Prod). SSH-Schritt optional (try/catch).

import { chromium, request as pwRequest } from "playwright";
import { execSync } from "node:child_process";
import { mkdirSync, writeFileSync, readFileSync, existsSync, rmSync } from "node:fs";
import { BASE, STEPS, MIN_STEP_MS, GAP_MS } from "./steps.mjs";

const OUT = new URL("./output/", import.meta.url).pathname;
const AUDIO = new URL("./audio/", import.meta.url).pathname;
mkdirSync(OUT, { recursive: true });

const TS = Date.now();
const EMAIL = `demo+${TS}@example.com`;
const PASSWORD = "demoqpr12345";
const ORG = "Sonnenschein Pflege (Demo)";

// Audio-Dauern (aus tts.mjs), falls vorhanden → Schrittlänge an Voiceover koppeln.
let durations = {};
const durPath = AUDIO + "durations.json";
if (existsSync(durPath)) durations = JSON.parse(readFileSync(durPath, "utf8"));
const stepMs = (id) =>
  Math.max(MIN_STEP_MS, durations[id] ? Math.round(durations[id] * 1000) + GAP_MS : MIN_STEP_MS);

const log = (...a) => console.log("[demo]", ...a);

// ─── 1) Seed via API ──────────────────────────────────────────────────────────
async function seed() {
  const api = await pwRequest.newContext({ baseURL: BASE });
  let r = await api.post("/api/org/onboard", {
    data: {
      org_name: ORG, pruefteil: "1a", email: EMAIL, password: PASSWORD,
      first_name: "Sandra", last_name: "Sonnenschein",
      street: "Musterweg 3", postal_code: "12047", city: "Berlin", ik_number: "461234567",
    },
  });
  if (!r.ok()) throw new Error("onboard fehlgeschlagen: " + r.status() + " " + (await r.text()));
  log("onboard ok", EMAIL);

  // E-Mail im Container verifizieren (kein Nag-Banner). Nicht-fatal.
  try {
    execSync(
      `ssh famora-prod -o BatchMode=yes 'docker exec -e E=${EMAIL} -i qpr_backend_prod python3 -W ignore -c "
import os; from datetime import datetime
from app.db.session import SessionLocal; from app.models.user import User
db=SessionLocal(); u=db.query(User).filter(User.email==os.environ[\\"E\\"]).first()
u.verified_email_at=datetime.utcnow(); db.add(u); db.commit()"'`,
      { stdio: "pipe", timeout: 30000 }
    );
    log("e-mail verifiziert (container)");
  } catch (e) {
    log("WARN e-mail-verify übersprungen:", String(e).slice(0, 120));
  }

  r = await api.post("/api/readiness/assessments", { data: { title: "Readiness-Check Demo", pruefjahr: new Date().getFullYear() } });
  const assessment = await r.json();
  const ref = assessment.public_token;
  log("assessment", ref);

  const cat = await (await api.get("/api/catalog/active")).json();
  let n = 0;
  for (const asp of cat.aspects) {
    const typ = asp.bewertungstyp || "ABCD";
    for (const item of asp.items) {
      // Nur grün/gelb (keine roten) → Siegel wird eligible.
      let status;
      if (typ === "binaer") status = "ja";
      else if (typ === "freitext") status = "erfuellt";
      else status = n % 4 === 0 ? "B" : "A"; // etwas Gelb für Realismus
      const rr = await api.put(`/api/readiness/assessments/${ref}/answers/${item.id}`, { data: { status } });
      if (rr.ok()) n++;
    }
  }
  log("antworten gesetzt:", n);

  await api.post(`/api/readiness/assessments/${ref}/complete`);
  let code = null;
  try {
    const seal = await (await api.get("/api/seal")).json();
    code = seal.code || null;
    log("seal", seal.eligible ? "eligible" : "nicht eligible", code);
  } catch { /* optional */ }

  return { api, ref, code };
}

// ─── 2) Aufnahme ────────────────────────────────────────────────────────────────
async function record(ctx) {
  const browser = await chromium.launch();
  const context = await browser.newContext({
    viewport: { width: 1280, height: 800 },
    recordVideo: { dir: OUT, size: { width: 1280, height: 800 } },
    deviceScaleFactor: 1,
  });
  const t0 = Date.now();
  const page = await context.newPage();
  const timeline = [];

  async function caption(text) {
    await page.evaluate((t) => {
      let el = document.getElementById("__demo_cap");
      if (!el) {
        el = document.createElement("div");
        el.id = "__demo_cap";
        el.style.cssText =
          "position:fixed;left:0;right:0;bottom:0;z-index:2147483647;padding:18px 28px;" +
          "background:linear-gradient(0deg,rgba(26,82,118,.96),rgba(26,82,118,.82));color:#fff;" +
          "font:600 22px/1.35 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;" +
          "box-shadow:0 -8px 30px rgba(0,0,0,.25);display:flex;align-items:center;gap:14px";
        el.innerHTML =
          '<span style="display:inline-grid;grid-template-columns:1fr 1fr;gap:2px;width:22px;height:22px;flex:none">' +
          '<span style="background:#2ECC71;border-radius:3px"></span><span style="background:#F4C20D;border-radius:3px"></span>' +
          '<span style="background:#E67E22;border-radius:3px"></span><span style="background:#E74C3C;border-radius:3px"></span></span>' +
          '<span id="__demo_cap_t"></span>';
        document.body.appendChild(el);
      }
      document.getElementById("__demo_cap_t").textContent = t;
    }, text);
  }

  async function narrate(id) {
    const step = STEPS.find((s) => s.id === id);
    await caption(step.caption);
    timeline.push({ id, atMs: Date.now() - t0 });
    await page.waitForTimeout(stepMs(id));
  }

  const goto = async (path) => {
    try { await page.goto(BASE + path, { waitUntil: "networkidle", timeout: 30000 }); }
    catch { await page.goto(BASE + path, { waitUntil: "domcontentloaded", timeout: 30000 }); }
  };

  // intro — Landingpage
  await goto("/");
  await narrate("intro");

  // login
  await goto("/login");
  try {
    await page.locator('input[type="email"]').first().fill(EMAIL);
    await page.locator('input[type="password"]').first().fill(PASSWORD);
    await narrate("login");
    await page.getByRole("button", { name: /anmelden|login|einloggen/i }).first().click();
    await page.waitForURL(/\/dashboard/, { timeout: 20000 }).catch(() => {});
  } catch (e) { log("login-interaktion warn:", String(e).slice(0, 100)); }

  // dashboard
  await goto("/dashboard");
  await narrate("dashboard");

  // readiness — klassische Ansicht zeigt die beantworteten Bereiche
  await goto(`/readiness/${ctx.ref}?klassisch=1`);
  await narrate("readiness");

  // maßnahmenplan — Bestandsaufnahme-Seite mit Plan in der Sidebar
  await goto(`/readiness/${ctx.ref}/bestandsaufnahme`);
  await narrate("massnahmen");

  // mappe
  await goto("/dokumente");
  await narrate("mappe");

  // siegel — öffentliche Verifikationsseite, sonst Landing-SiegelBlock
  if (ctx.code) await goto(`/siegel/${ctx.code}`);
  else await goto("/");
  await narrate("siegel");

  // outro — Landing
  await goto("/");
  await page.evaluate(() => window.scrollTo({ top: 0 }));
  await narrate("outro");

  const video = page.video();
  await context.close();
  await browser.close();
  const vpath = await video.path();
  writeFileSync(OUT + "timeline.json", JSON.stringify({ video: vpath, steps: timeline }, null, 2));
  log("video:", vpath);
  log("timeline:", timeline.map((t) => `${t.id}@${(t.atMs / 1000).toFixed(1)}s`).join("  "));
  return vpath;
}

// ─── 3) Cleanup ─────────────────────────────────────────────────────────────────
async function cleanup(api) {
  try {
    const r = await api.post("/api/org/delete", { data: { confirmation: "LÖSCHEN" } });
    log("cleanup org delete:", r.status());
  } catch (e) { log("cleanup warn:", String(e).slice(0, 100)); }
}

const ctx = await seed();
try {
  await record(ctx);
} finally {
  await cleanup(ctx.api);
  await ctx.api.dispose();
}
log("fertig.");
