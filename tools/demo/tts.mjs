// Erzeugt je Schritt eine deutsche Voiceover-Spur via ElevenLabs.
// Key NUR aus der Umgebung (ELEVENLABS_API_KEY) — wird nirgends gespeichert.
// Ausgabe: audio/<id>.mp3 + audio/durations.json (Sekunden je id, via ffprobe).

import { mkdirSync, writeFileSync, existsSync } from "node:fs";
import { execSync } from "node:child_process";
import { STEPS } from "./steps.mjs";

const KEY = process.env.ELEVENLABS_API_KEY;
if (!KEY) {
  console.error("ELEVENLABS_API_KEY fehlt (nur als Umgebungsvariable übergeben, nicht committen).");
  process.exit(1);
}
// Mehrsprachiges Modell spricht Deutsch; Stimme per ELEVEN_VOICE_ID überschreibbar.
const VOICE = process.env.ELEVEN_VOICE_ID || "21m00Tcm4TlvDq8ikWAM"; // Rachel (multilingual)
const MODEL = process.env.ELEVEN_MODEL || "eleven_multilingual_v2";

const AUDIO = new URL("./audio/", import.meta.url).pathname;
mkdirSync(AUDIO, { recursive: true });

function ffprobeDuration(file) {
  const out = execSync(
    `ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "${file}"`,
    { encoding: "utf8" }
  );
  return parseFloat(out.trim());
}

const durations = {};
for (const step of STEPS) {
  const file = AUDIO + step.id + ".mp3";
  const res = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${VOICE}`, {
    method: "POST",
    headers: { "xi-api-key": KEY, "content-type": "application/json", accept: "audio/mpeg" },
    body: JSON.stringify({
      text: step.narration,
      model_id: MODEL,
      voice_settings: { stability: 0.5, similarity_boost: 0.75, style: 0.0, use_speaker_boost: true },
    }),
  });
  if (!res.ok) {
    console.error(`TTS-Fehler bei "${step.id}": ${res.status} ${(await res.text()).slice(0, 200)}`);
    process.exit(1);
  }
  const buf = Buffer.from(await res.arrayBuffer());
  writeFileSync(file, buf);
  durations[step.id] = ffprobeDuration(file);
  console.log(`[tts] ${step.id}: ${buf.length} bytes, ${durations[step.id].toFixed(1)}s`);
}
writeFileSync(AUDIO + "durations.json", JSON.stringify(durations, null, 2));
console.log("[tts] fertig →", AUDIO + "durations.json");
