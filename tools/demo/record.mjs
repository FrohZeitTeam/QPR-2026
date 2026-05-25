// Nimmt das QPR-2026-Demovideo gegen Prod auf.
//  1) seedet per API eine Wegwerf-Demo-Org + ausgefüllte Bestandsaufnahme (alle grün/gelb)
//  2) verifiziert die Demo-E-Mail (SSH→Container), damit kein Hinweis-Banner stört
//  3) zeichnet einen beschrifteten Rundgang auf (Intro/Outro-Karten, Wasserzeichen,
//     Fortschrittsbalken) — getaktet auf eine vorhandene Voiceover-Spur
//  4) räumt die Demo-Org wieder auf
//
// SINGLE_AUDIO=<pfad>  → Schritt-Timing proportional zur Satzlänge, skaliert auf die
//                        Gesamtlänge dieser Audiodatei (Overlay bei t=0 im Mux).
// Ohne SINGLE_AUDIO     → feste Schrittdauer (MIN_STEP_MS).

import { chromium, request as pwRequest } from "playwright";
import { execSync } from "node:child_process";
import { mkdirSync, writeFileSync, existsSync } from "node:fs";
import { BASE, STEPS, MIN_STEP_MS } from "./steps.mjs";

const OUT = new URL("./output/", import.meta.url).pathname;
mkdirSync(OUT, { recursive: true });

const TS = Date.now();
const EMAIL = `demo+${TS}@example.com`;
const PASSWORD = "demoqpr12345";
const ORG = "Sonnenschein Pflege (Demo)";
const log = (...a) => console.log("[demo]", ...a);

// ── Audio-getaktetes Schritt-Timing (proportional zur Satzlänge) ────────────────
const SINGLE_AUDIO = process.env.SINGLE_AUDIO || "";
let startsMs = null, totalMs = null;
if (SINGLE_AUDIO) {
  const dur = parseFloat(
    execSync(`ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "${SINGLE_AUDIO}"`, { encoding: "utf8" }).trim()
  );
  totalMs = Math.round(dur * 1000);
  const w = STEPS.map((s) => s.narration.length);
  const sum = w.reduce((a, b) => a + b, 0);
  let acc = 0;
  startsMs = STEPS.map((s, i) => { const st = Math.round((acc / sum) * totalMs); acc += w[i]; return st; });
  log(`single-audio ${dur.toFixed(1)}s → starts(s):`, startsMs.map((m) => (m / 1000).toFixed(1)).join(" "));
}

// ── Markup: Fortschrittsbalken (oben) + Untertitel-Band + Wasserzeichen (unten) ──
function decorateJs(captionText, idx, total) {
  return `(() => {
    const C=${JSON.stringify(captionText)}, P=${((idx + 1) / total * 100).toFixed(1)};
    document.querySelectorAll('#__demo_bar,#__demo_cap,#__demo_wm').forEach(e=>e.remove());
    const bar=document.createElement('div'); bar.id='__demo_bar';
    bar.style.cssText='position:fixed;top:0;left:0;height:4px;z-index:2147483647;width:'+P+'%;background:linear-gradient(90deg,#2ECC71,#F4C20D,#E67E22,#E74C3C);transition:width .5s ease';
    document.body.appendChild(bar);
    const cap=document.createElement('div'); cap.id='__demo_cap';
    cap.style.cssText='position:fixed;left:0;right:0;bottom:0;z-index:2147483647;padding:18px 28px;background:linear-gradient(0deg,rgba(26,82,118,.97),rgba(26,82,118,.80));color:#fff;font:600 23px/1.35 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;box-shadow:0 -8px 30px rgba(0,0,0,.28);display:flex;align-items:center;gap:14px';
    cap.innerHTML='<span style="display:inline-grid;grid-template-columns:1fr 1fr;gap:2px;width:22px;height:22px;flex:none"><span style="background:#2ECC71;border-radius:3px"></span><span style="background:#F4C20D;border-radius:3px"></span><span style="background:#E67E22;border-radius:3px"></span><span style="background:#E74C3C;border-radius:3px"></span></span><span>'+C+'</span>';
    document.body.appendChild(cap);
    const wm=document.createElement('div'); wm.id='__demo_wm';
    wm.style.cssText='position:fixed;top:14px;right:16px;z-index:2147483647;display:flex;align-items:center;gap:7px;padding:5px 10px;border-radius:8px;background:rgba(255,255,255,.85);box-shadow:0 2px 10px rgba(0,0,0,.12);font:700 13px system-ui,sans-serif;color:#1A5276';
    wm.innerHTML='<span style="display:inline-grid;grid-template-columns:1fr 1fr;gap:1.5px;width:16px;height:16px"><span style="background:#2ECC71;border-radius:2px"></span><span style="background:#F4C20D;border-radius:2px"></span><span style="background:#E67E22;border-radius:2px"></span><span style="background:#E74C3C;border-radius:2px"></span></span>QPR-2026';
    document.body.appendChild(wm);
  })()`;
}

// Branded Vollbild-Karten für Intro/Outro
function cardHtml(kind) {
  const tile = `<span style="display:inline-grid;grid-template-columns:1fr 1fr;gap:6px;width:104px;height:104px;margin:0 auto"><span style="background:#2ECC71;border-radius:14px"></span><span style="background:#F4C20D;border-radius:14px"></span><span style="background:#E67E22;border-radius:14px"></span><span style="background:#E74C3C;border-radius:14px"></span></span>`;
  const wrap = (inner) => `<!doctype html><html><head><meta charset=utf-8></head><body style="margin:0;height:100vh;display:flex;align-items:center;justify-content:center;background:radial-gradient(120% 120% at 50% 0%,#1f628f 0%,#1A5276 55%,#12405e 100%);font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#fff"><div style="text-align:center;max-width:760px;padding:0 32px">${inner}</div></body></html>`;
  if (kind === "intro")
    return wrap(`${tile}<div style="font-size:52px;font-weight:800;letter-spacing:.5px;margin-top:28px">QPR-2026</div><div style="font-size:24px;font-weight:500;color:rgba(255,255,255,.9);margin-top:12px;line-height:1.4">Sicher in die MD-Qualitätsprüfung —<br>für ambulante Pflege- & Betreuungsdienste</div>`);
  return wrap(`${tile}<div style="font-size:40px;font-weight:800;margin-top:26px">Jetzt kostenlos prüfen</div><div style="font-size:26px;font-weight:600;color:#9bd4ff;margin-top:14px">qpr.froehlichdienste.de</div><div style="font-size:17px;color:rgba(255,255,255,.75);margin-top:18px">14 Tage voller Zugang · ohne Kreditkarte</div>`);
}

// ── 1) Seed via API ──────────────────────────────────────────────────────────
async function seed() {
  const api = await pwRequest.newContext({ baseURL: BASE });
  let r = await api.post("/api/org/onboard", { data: {
    org_name: ORG, pruefteil: "1a", email: EMAIL, password: PASSWORD,
    first_name: "Sandra", last_name: "Sonnenschein",
    street: "Musterweg 3", postal_code: "12047", city: "Berlin", ik_number: "461234567",
  }});
  if (!r.ok()) throw new Error("onboard: " + r.status() + " " + (await r.text()));
  log("onboard ok", EMAIL);
  try {
    execSync(`ssh famora-prod -o BatchMode=yes 'docker exec -e E=${EMAIL} -i qpr_backend_prod python3 -W ignore -c "
import os; from datetime import datetime
from app.db.session import SessionLocal; from app.models.user import User
db=SessionLocal(); u=db.query(User).filter(User.email==os.environ[\\"E\\"]).first()
u.verified_email_at=datetime.utcnow(); db.add(u); db.commit()"'`, { stdio: "pipe", timeout: 30000 });
    log("e-mail verifiziert");
  } catch (e) { log("WARN verify übersprungen:", String(e).slice(0, 100)); }

  r = await api.post("/api/readiness/assessments", { data: { title: "Readiness-Check Demo", pruefjahr: new Date().getFullYear() } });
  const ref = (await r.json()).public_token;
  const cat = await (await api.get("/api/catalog/active")).json();
  let n = 0;
  for (const asp of cat.aspects) {
    const typ = asp.bewertungstyp || "ABCD";
    for (const item of asp.items) {
      const status = typ === "binaer" ? "ja" : typ === "freitext" ? "erfuellt" : (n % 4 === 0 ? "B" : "A");
      if ((await api.put(`/api/readiness/assessments/${ref}/answers/${item.id}`, { data: { status } })).ok()) n++;
    }
  }
  await api.post(`/api/readiness/assessments/${ref}/complete`);
  let code = null;
  try { code = (await (await api.get("/api/seal")).json()).code || null; } catch {}
  log(`assessment ${ref} · ${n} antworten · seal ${code || "—"}`);
  return { api, ref, code };
}

// ── 2) Aufnahme ─────────────────────────────────────────────────────────────────
async function record(ctx) {
  const browser = await chromium.launch();
  const context = await browser.newContext({
    viewport: { width: 1280, height: 800 },
    recordVideo: { dir: OUT, size: { width: 1280, height: 800 } },
  });
  const page = await context.newPage();
  const t0 = Date.now();
  const timeline = [];

  // Aktionen je Schritt (Navigation/Interaktion); Intro/Outro = Karten.
  const actions = {
    intro: async () => { await page.setContent(cardHtml("intro")); },
    login: async () => {
      await page.goto(BASE + "/login", { waitUntil: "domcontentloaded" }).catch(() => {});
      try {
        await page.locator('input[type="email"]').first().fill(EMAIL);
        await page.locator('input[type="password"]').first().fill(PASSWORD);
      } catch {}
    },
    dashboard: async () => {
      try {
        await page.getByRole("button", { name: /anmelden|login|einloggen/i }).first().click({ timeout: 5000 });
        await page.waitForURL(/\/dashboard/, { timeout: 15000 });
      } catch { await page.goto(BASE + "/dashboard", { waitUntil: "networkidle" }).catch(() => {}); }
    },
    readiness: async () => { await page.goto(BASE + `/readiness/${ctx.ref}?klassisch=1`, { waitUntil: "networkidle" }).catch(() => {}); },
    massnahmen: async () => { await page.goto(BASE + `/readiness/${ctx.ref}/bestandsaufnahme`, { waitUntil: "networkidle" }).catch(() => {}); },
    mappe: async () => { await page.goto(BASE + "/dokumente", { waitUntil: "networkidle" }).catch(() => {}); },
    siegel: async () => { await page.goto(BASE + (ctx.code ? `/siegel/${ctx.code}` : "/"), { waitUntil: "networkidle" }).catch(() => {}); },
    outro: async () => { await page.setContent(cardHtml("outro")); },
  };

  for (let i = 0; i < STEPS.length; i++) {
    const step = STEPS[i];
    if (startsMs) { // auf Audio-Fahrplan warten (absolute Startzeit, kein Drift-Aufbau)
      const wait = startsMs[i] - (Date.now() - t0);
      if (wait > 0) await page.waitForTimeout(wait);
    }
    await actions[step.id]();
    await page.evaluate(decorateJs(step.caption, i, STEPS.length)).catch(() => {});
    timeline.push({ id: step.id, atMs: Date.now() - t0 });
    if (!startsMs) await page.waitForTimeout(MIN_STEP_MS);
  }
  // bis Audioende auslaufen lassen
  if (totalMs) { const rest = totalMs - (Date.now() - t0); if (rest > 0) await page.waitForTimeout(rest + 400); }

  const video = page.video();
  await context.close();
  await browser.close();
  const vpath = await video.path();
  writeFileSync(OUT + "timeline.json", JSON.stringify({ video: vpath, singleAudio: SINGLE_AUDIO || null, steps: timeline }, null, 2));
  log("video:", vpath);
  log("timeline:", timeline.map((t) => `${t.id}@${(t.atMs / 1000).toFixed(1)}s`).join("  "));
}

async function cleanup(api) {
  try { log("cleanup:", (await api.post("/api/org/delete", { data: { confirmation: "LÖSCHEN" } })).status()); }
  catch (e) { log("cleanup warn:", String(e).slice(0, 80)); }
}

const ctx = await seed();
try { await record(ctx); } finally { await cleanup(ctx.api); await ctx.api.dispose(); }
log("fertig.");
