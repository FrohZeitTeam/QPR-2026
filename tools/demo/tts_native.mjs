// Voiceover via macOS-eigenes `say` (kostenlos, nativ) — Fallback, wenn ElevenLabs
// (Free-Plan) keine API-Stimme erlaubt. Ausgabe wie tts.mjs: audio/<id>.mp3 + durations.json.
// Stimme per SAY_VOICE überschreibbar (Default Anna, de_DE).

import { mkdirSync, writeFileSync, rmSync } from "node:fs";
import { execSync } from "node:child_process";
import { STEPS } from "./steps.mjs";

const VOICE = process.env.SAY_VOICE || "Anna";
const RATE = process.env.SAY_RATE || "180"; // Wörter/Minute
const AUDIO = new URL("./audio/", import.meta.url).pathname;
mkdirSync(AUDIO, { recursive: true });

function ffprobeDuration(file) {
  return parseFloat(
    execSync(`ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "${file}"`, {
      encoding: "utf8",
    }).trim()
  );
}

const durations = {};
for (const step of STEPS) {
  const aiff = AUDIO + step.id + ".aiff";
  const mp3 = AUDIO + step.id + ".mp3";
  execSync(`say -v ${VOICE} -r ${RATE} -o "${aiff}" ${JSON.stringify(step.narration)}`);
  execSync(`ffmpeg -y -v error -i "${aiff}" -ac 2 -ar 44100 -b:a 160k "${mp3}"`);
  rmSync(aiff, { force: true });
  durations[step.id] = ffprobeDuration(mp3);
  console.log(`[say] ${step.id}: ${durations[step.id].toFixed(1)}s`);
}
writeFileSync(AUDIO + "durations.json", JSON.stringify(durations, null, 2));
console.log("[say] fertig →", AUDIO + "durations.json (Stimme:", VOICE + ")");
