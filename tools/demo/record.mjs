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
import { mkdirSync, writeFileSync, readFileSync, existsSync } from "node:fs";
import { BASE, STEPS, MIN_STEP_MS } from "./steps.mjs";

const OUT = new URL("./output/", import.meta.url).pathname;
mkdirSync(OUT, { recursive: true });

// Aufnahme in Full-HD; 2× Device-Scale → gestochen scharfer Text (Supersampling).
const VW = Number(process.env.DEMO_W || 1920);
const VH = Number(process.env.DEMO_H || 1080);
const S = VW / 1280; // Skalierung der Overlays ggü. der 1280er-Basis

const TS = Date.now();
const EMAIL = `demo+${TS}@example.com`;
const PASSWORD = "demoqpr12345";
const ORG = "Sonnenschein Pflege (Demo)";
const log = (...a) => console.log("[demo]", ...a);

// ── Audio-getaktetes Schritt-Timing ─────────────────────────────────────────────
// SINGLE_AUDIO=<datei>: Schritt-Starts proportional zur Satzlänge (für eine fremde
//   Gesamt-Tonspur, deren Segmentgrenzen unbekannt sind).
// USE_DURATIONS=1 + audio/durations.json: exakte Starts aus den realen Clip-Dauern
//   (perfekt synchron — für die zusammengesetzte Eigen-Preview-Spur).
const SINGLE_AUDIO = process.env.SINGLE_AUDIO || "";
const AUDIO = new URL("./audio/", import.meta.url).pathname;
let startsMs = null, totalMs = null;
if (SINGLE_AUDIO) {
  const durPath = AUDIO + "durations.json";
  if (process.env.USE_DURATIONS === "1" && existsSync(durPath)) {
    const d = JSON.parse(readFileSync(durPath, "utf8"));
    let acc = 0;
    startsMs = STEPS.map((s) => { const st = Math.round(acc * 1000); acc += d[s.id] || 0; return st; });
    totalMs = Math.round(acc * 1000);
    log("starts aus durations.json (exakt):", startsMs.map((m) => (m / 1000).toFixed(1)).join(" "));
  } else {
    totalMs = Math.round(parseFloat(
      execSync(`ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "${SINGLE_AUDIO}"`, { encoding: "utf8" }).trim()
    ) * 1000);
    const w = STEPS.map((s) => s.narration.length);
    const sum = w.reduce((a, b) => a + b, 0);
    let acc = 0;
    startsMs = STEPS.map((s, i) => { const st = Math.round((acc / sum) * totalMs); acc += w[i]; return st; });
    log(`single-audio ${(totalMs / 1000).toFixed(1)}s → starts(s):`, startsMs.map((m) => (m / 1000).toFixed(1)).join(" "));
  }
}

// ── Markup: Fortschrittsbalken (oben) + Untertitel-Band + Wasserzeichen (unten) ──
function decorateJs(captionText, idx, total) {
  const px = (n) => Math.round(n * S); // auf Aufnahme-Auflösung skaliert
  return `(() => {
    const C=${JSON.stringify(captionText)}, P=${((idx + 1) / total * 100).toFixed(1)};
    document.querySelectorAll('#__demo_bar,#__demo_cap,#__demo_wm').forEach(e=>e.remove());
    const bar=document.createElement('div'); bar.id='__demo_bar';
    bar.style.cssText='position:fixed;top:0;left:0;height:${px(5)}px;z-index:2147483647;width:'+P+'%;background:linear-gradient(90deg,#2ECC71,#F4C20D,#E67E22,#E74C3C);transition:width .5s ease';
    document.body.appendChild(bar);
    const cap=document.createElement('div'); cap.id='__demo_cap';
    cap.style.cssText='position:fixed;left:0;right:0;bottom:0;z-index:2147483647;padding:${px(20)}px ${px(34)}px;background:linear-gradient(0deg,rgba(26,82,118,.97),rgba(26,82,118,.80));color:#fff;font:600 ${px(24)}px/1.35 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;box-shadow:0 -8px 30px rgba(0,0,0,.28);display:flex;align-items:center;gap:${px(16)}px';
    cap.innerHTML='<span style="display:inline-grid;grid-template-columns:1fr 1fr;gap:${px(2)}px;width:${px(26)}px;height:${px(26)}px;flex:none"><span style="background:#2ECC71;border-radius:${px(4)}px"></span><span style="background:#F4C20D;border-radius:${px(4)}px"></span><span style="background:#E67E22;border-radius:${px(4)}px"></span><span style="background:#E74C3C;border-radius:${px(4)}px"></span></span><span>'+C+'</span>';
    document.body.appendChild(cap);
    const wm=document.createElement('div'); wm.id='__demo_wm';
    wm.style.cssText='position:fixed;top:${px(16)}px;right:${px(18)}px;z-index:2147483647;display:flex;align-items:center;gap:${px(8)}px;padding:${px(6)}px ${px(12)}px;border-radius:${px(9)}px;background:rgba(255,255,255,.88);box-shadow:0 2px 12px rgba(0,0,0,.14);font:700 ${px(15)}px system-ui,sans-serif;color:#1A5276';
    wm.innerHTML='<span style="display:inline-grid;grid-template-columns:1fr 1fr;gap:${px(2)}px;width:${px(18)}px;height:${px(18)}px"><span style="background:#2ECC71;border-radius:${px(2)}px"></span><span style="background:#F4C20D;border-radius:${px(2)}px"></span><span style="background:#E67E22;border-radius:${px(2)}px"></span><span style="background:#E74C3C;border-radius:${px(2)}px"></span></span>QPR-2026';
    document.body.appendChild(wm);
  })()`;
}

// Branded Vollbild-Karten für Intro/Outro
function cardHtml(kind) {
  const px = (n) => Math.round(n * S);
  const tile = `<span style="display:inline-grid;grid-template-columns:1fr 1fr;gap:${px(6)}px;width:${px(104)}px;height:${px(104)}px;margin:0 auto"><span style="background:#2ECC71;border-radius:${px(14)}px"></span><span style="background:#F4C20D;border-radius:${px(14)}px"></span><span style="background:#E67E22;border-radius:${px(14)}px"></span><span style="background:#E74C3C;border-radius:${px(14)}px"></span></span>`;
  const wrap = (inner) => `<!doctype html><html><head><meta charset=utf-8></head><body style="margin:0;height:100vh;display:flex;align-items:center;justify-content:center;background:radial-gradient(120% 120% at 50% 0%,#1f628f 0%,#1A5276 55%,#12405e 100%);font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#fff"><div style="text-align:center;max-width:${px(760)}px;padding:0 ${px(32)}px">${inner}</div></body></html>`;
  if (kind === "brand")
    return wrap(`${tile}<div style="font-size:${px(52)}px;font-weight:800;letter-spacing:.4px;margin-top:${px(26)}px">QPR-2026</div><div style="font-size:${px(22)}px;font-weight:600;color:rgba(255,255,255,.9);margin-top:${px(10)}px">von Fröhlich Dienste</div><div style="font-size:${px(19)}px;font-weight:400;color:rgba(255,255,255,.72);margin-top:${px(14)}px;line-height:1.45">Vorbereitung auf die MD-Qualitätsprüfung —<br>für ambulante Pflege- & Betreuungsdienste</div>`);
  if (kind === "intro")
    return wrap(`${tile}<div style="font-size:${px(46)}px;font-weight:800;letter-spacing:.3px;margin-top:${px(26)}px">Ab 1. Juli 2026: A, B, C oder D</div><div style="font-size:${px(23)}px;font-weight:500;color:rgba(255,255,255,.92);margin-top:${px(14)}px;line-height:1.45">Die MD-Qualitätsprüfung wird strenger —<br>und ihre Ergebnisse werden <b style="color:#FCD34D">öffentlich</b> sichtbar.</div>`);
  return wrap(`${tile}<div style="font-size:${px(40)}px;font-weight:800;margin-top:${px(26)}px">Jetzt kostenlos prüfen</div><div style="font-size:${px(26)}px;font-weight:600;color:#9bd4ff;margin-top:${px(14)}px">qpr.froehlichdienste.de</div><div style="font-size:${px(17)}px;color:rgba(255,255,255,.75);margin-top:${px(18)}px">14 Tage voller Zugang · ohne Kreditkarte</div>`);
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

  // Beispiel-Ereignisse (pseudonym) fürs Ereignislog
  const iso = (daysAgo) => new Date(Date.now() - daysAgo * 864e5).toISOString();
  const events = [
    { event_type: "sturz", severity: "mittel", occurred_at: iso(3), title: "Sturz im Badezimmer", description: "Sturz beim Transfer, keine Verletzung. Maßnahme: Rutschmatte ergänzt.", sample_person_ref: "Bw-014", qb_key: "QB1", status: "in_bearbeitung" },
    { event_type: "beschwerde", severity: "niedrig", occurred_at: iso(6), title: "Beschwerde zu Essenszeiten", description: "Angehörige bemängeln späte Abendkost. Maßnahme: Tourenplan angepasst.", sample_person_ref: "Bw-007", qb_key: "QB4", status: "erledigt" },
    { event_type: "beinahe_ereignis", severity: "niedrig", occurred_at: iso(9), title: "Beinahe-Sturz im Flur", description: "Stolperkante erkannt, Sturz verhindert. Maßnahme: Markierung angebracht.", sample_person_ref: "Bw-022", qb_key: "QB1", status: "offen" },
  ];
  for (const e of events) { try { await api.post("/api/events", { data: e }); } catch {} }

  let code = null;
  try { code = (await (await api.get("/api/seal")).json()).code || null; } catch {}
  log(`assessment ${ref} · ${n} antworten · seal ${code || "—"}`);
  return { api, ref, code };
}

// ── 2) Aufnahme ─────────────────────────────────────────────────────────────────
async function record(ctx) {
  const browser = await chromium.launch({ args: ["--force-device-scale-factor=2", "--high-dpi-support=1"] });
  const context = await browser.newContext({
    viewport: { width: VW, height: VH },
    deviceScaleFactor: 2,
    recordVideo: { dir: OUT, size: { width: VW, height: VH } },
  });
  const page = await context.newPage();
  const t0 = Date.now();
  const timeline = [];

  // Einmaliger Login (kein eigener Erzähl-Beat mehr).
  async function ensureLoggedIn() {
    await page.goto(BASE + "/login", { waitUntil: "domcontentloaded" }).catch(() => {});
    try {
      await page.locator('input[type="email"]').first().fill(EMAIL);
      await page.locator('input[type="password"]').first().fill(PASSWORD);
      await page.getByRole("button", { name: /anmelden|login|einloggen/i }).first().click({ timeout: 6000 });
      await page.waitForURL(/\/dashboard/, { timeout: 15000 });
    } catch {}
  }

  // Sanftes Auto-Scrollen über das Schritt-Zeitfenster, damit Inhalt sichtbar wird.
  async function autoScroll(windowMs) {
    const t = Math.max(1200, windowMs - 500);
    await page.evaluate((dur) => new Promise((res) => {
      const max = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
      if (max < 40) return res();
      const start = performance.now();
      // Hin (0→~85%) über 70% der Zeit, kurz halten, etwas zurück.
      function ease(x) { return x < .5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2; }
      (function tick(now) {
        const p = Math.min(1, (now - start) / dur);
        const target = p < 0.8 ? ease(p / 0.8) * max * 0.85 : max * 0.85 * (1 - (p - 0.8) / 0.2 * 0.18);
        window.scrollTo(0, target);
        if (p < 1) requestAnimationFrame(tick); else res();
      })(start);
    }), t);
  }

  const actions = {
    brand: async () => { await page.setContent(cardHtml("brand")); },
    intro: async () => { await page.setContent(cardHtml("intro")); },
    dashboard: async () => { await ensureLoggedIn(); await page.goto(BASE + "/dashboard", { waitUntil: "networkidle" }).catch(() => {}); },
    bestandsaufnahme: async () => { await page.goto(BASE + `/readiness/${ctx.ref}/bestandsaufnahme`, { waitUntil: "networkidle" }).catch(() => {}); },
    ereignislog: async () => { await page.goto(BASE + "/ereignisse", { waitUntil: "networkidle" }).catch(() => {}); },
    mappe: async () => { await page.goto(BASE + "/dokumente", { waitUntil: "networkidle" }).catch(() => {}); },
    siegel: async () => { await page.goto(BASE + (ctx.code ? `/siegel/${ctx.code}` : "/"), { waitUntil: "networkidle" }).catch(() => {}); },
    outro: async () => { await page.setContent(cardHtml("outro")); },
  };

  for (let i = 0; i < STEPS.length; i++) {
    const step = STEPS[i];
    if (startsMs) {
      const wait = startsMs[i] - (Date.now() - t0);
      if (wait > 0) await page.waitForTimeout(wait);
    }
    await actions[step.id]();
    await page.evaluate(decorateJs(step.caption, i, STEPS.length)).catch(() => {});
    timeline.push({ id: step.id, atMs: Date.now() - t0 });
    // Restfenster bis zum nächsten Schritt mit Scrollen (Content-Szenen) füllen.
    const nextStart = startsMs ? (startsMs[i + 1] ?? totalMs) : null;
    const windowMs = nextStart != null ? nextStart - (Date.now() - t0) : MIN_STEP_MS;
    if (step.scroll && windowMs > 1500) await autoScroll(windowMs);
    else if (windowMs > 0) await page.waitForTimeout(windowMs);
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
