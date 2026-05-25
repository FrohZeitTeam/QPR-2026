// Mischt die per-Schritt-Voiceover-Clips auf die aufgezeichnete .webm-Spur
// (jeder Clip an seinem Schritt-Zeitstempel aus timeline.json) und exportiert
// ein teilbares MP4 (H.264/AAC) → output/qpr-demo.mp4.

import { readFileSync, existsSync } from "node:fs";
import { execSync } from "node:child_process";

const OUT = new URL("./output/", import.meta.url).pathname;
const AUDIO = new URL("./audio/", import.meta.url).pathname;

const tl = JSON.parse(readFileSync(OUT + "timeline.json", "utf8"));
const video = tl.video;
if (!existsSync(video)) throw new Error("Video nicht gefunden: " + video);

const finalMp4Top = OUT + "qpr-demo.mp4";

// ── Single-Audio-Modus: eine durchgehende Voiceover-Spur bei t=0 überlagern ──
if (tl.singleAudio && existsSync(tl.singleAudio)) {
  const cmd =
    `ffmpeg -y -i "${video}" -i "${tl.singleAudio}" ` +
    `-map 0:v -map 1:a -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p ` +
    `-c:a aac -b:a 192k -movflags +faststart "${finalMp4Top}"`;
  console.log("[mux] single-audio →", tl.singleAudio);
  execSync(cmd, { stdio: "inherit" });
  console.log("[mux] fertig →", finalMp4Top);
  process.exit(0);
}

// Schritte mit vorhandenem Audio-Clip einsammeln
const clips = tl.steps
  .map((s) => ({ ...s, file: AUDIO + s.id + ".mp3" }))
  .filter((s) => existsSync(s.file));

const finalMp4 = OUT + "qpr-demo.mp4";

if (clips.length === 0) {
  // Kein Voiceover → nur stummes Transcode webm→mp4
  execSync(
    `ffmpeg -y -i "${video}" -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p -movflags +faststart "${finalMp4}"`,
    { stdio: "inherit" }
  );
  console.log("[mux] (stumm) →", finalMp4);
  process.exit(0);
}

const inputs = [`-i "${video}"`, ...clips.map((c) => `-i "${c.file}"`)].join(" ");
// Jeden Clip um seinen Zeitstempel verzögern, dann mischen.
const delays = clips
  .map((c, i) => `[${i + 1}]adelay=${c.atMs}|${c.atMs}[a${i}]`)
  .join(";");
const mixIns = clips.map((_, i) => `[a${i}]`).join("");
const filter = `${delays};${mixIns}amix=inputs=${clips.length}:normalize=0[aout]`;

const cmd =
  `ffmpeg -y ${inputs} -filter_complex "${filter}" ` +
  `-map 0:v -map "[aout]" -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p ` +
  `-c:a aac -b:a 160k -movflags +faststart "${finalMp4}"`;

console.log("[mux] clips:", clips.map((c) => `${c.id}@${(c.atMs / 1000).toFixed(1)}s`).join("  "));
execSync(cmd, { stdio: "inherit" });
console.log("[mux] fertig →", finalMp4);
