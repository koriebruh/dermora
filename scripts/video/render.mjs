// Renders the Remotion edit in video/remotion with the personal data from the gitignored
// docs/laporan/src/00_meta.local.yaml (falls back to the placeholders in 00_meta.yaml).
//
//   node scripts/video/render.mjs full             -> video/out/Dermora_UAS_Video.mp4
//   node scripts/video/render.mjs still <Comp> <frame> <out.png>
//   node scripts/video/render.mjs master           -> re-master audio of video/out/*.premaster.mp4
//   node scripts/video/render.mjs timeline         -> mm:ss table per section + video/NARASI.md
//
// Memory: refuses to start below 2 GB available; renders with concurrency 1 and a small video cache.
// Audio is mastered after rendering (two-pass ffmpeg loudnorm, -16 LUFS).
import { execFileSync, spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const PROJ = path.join(ROOT, "video/remotion");

// public/ holds symlinks only (gitignored): raw clips, report figures, app art.
const links = { raw: "video/raw", fig: "docs/laporan/gambar", konsep: "app/static/img/konsep" };
fs.mkdirSync(path.join(PROJ, "public"), { recursive: true });
for (const [name, target] of Object.entries(links)) {
  const p = path.join(PROJ, "public", name);
  if (!fs.existsSync(p)) fs.symlinkSync(path.join(ROOT, target), p);
}

// Synthesized music + SFX (scripts/video/make_audio.py), generated once into public/audio.
if (!fs.existsSync(path.join(PROJ, "public/audio/music.wav")))
  execFileSync("python3", [path.join(ROOT, "scripts/video/make_audio.py")], { stdio: "inherit" });

// Voice-over (scripts/video/make_voice.py, edge-tts): regenerated when the narration changed.
const narrFile = path.join(PROJ, "src/narration.json");
const voiceFile = path.join(PROJ, "public/voice/scenes.json");
if (!fs.existsSync(voiceFile) || fs.statSync(voiceFile).mtimeMs < fs.statSync(narrFile).mtimeMs)
  execFileSync("python3", [path.join(ROOT, "scripts/video/make_voice.py")], { stdio: "inherit" });

// Flat `key: "value"` YAML is all these files use.
const readYaml = (f) =>
  fs.existsSync(f)
    ? Object.fromEntries(
        fs.readFileSync(f, "utf8").split("\n")
          .map((l) => l.match(/^([a-z_]+):\s*(.*?)\s*$/))
          .filter(Boolean)
          .map(([, k, v]) => [k, v.replace(/^["']|["']$/g, "")]),
      )
    : {};
const y = { ...readYaml(path.join(ROOT, "docs/laporan/src/00_meta.yaml")), ...readYaml(path.join(ROOT, "docs/laporan/src/00_meta.local.yaml")) };
const meta = {
  name: y.name, nim: y.nim, kelas: y.kelas, prodi: y.prodi, dosen: y.dosen,
  mata_kuliah: y.mata_kuliah || "Kecerdasan Buatan", universitas: y.universitas || "Universitas Pamulang",
};

const [mode, ...rest] = process.argv.slice(2);

// Two-pass linear loudnorm to -16 LUFS / -1.5 dBTP; the video stream is copied untouched.
function master(raw, out) {
  const probe = spawnSync("ffmpeg", ["-hide_banner", "-i", raw, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], { encoding: "utf8" }).stderr;
  const m = JSON.parse(probe.slice(probe.lastIndexOf("{"), probe.lastIndexOf("}") + 1));
  const ln = `loudnorm=I=-16:TP=-1.5:LRA=11:measured_I=${m.input_i}:measured_TP=${m.input_tp}:measured_LRA=${m.input_lra}:measured_thresh=${m.input_thresh}:offset=${m.target_offset}:linear=true`;
  execFileSync("ffmpeg", ["-hide_banner", "-loglevel", "error", "-y", "-i", raw, "-c:v", "copy", "-af", ln, "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], { stdio: "inherit" });
  fs.rmSync(raw);
}

if (mode === "timeline") {
  // Prints the section timeline and writes video/NARASI.md (narration script with timestamps).
  const T = await import(path.join(PROJ, "src/timeline.ts"));
  const narr = JSON.parse(fs.readFileSync(narrFile, "utf8")).scenes;
  const scenes = T.plan(T.FULL, narr, JSON.parse(fs.readFileSync(voiceFile, "utf8")));
  const starts = T.sceneStarts(scenes);
  const mmss = (sec) => `${String(Math.floor(sec / 60)).padStart(2, "0")}:${(sec % 60).toFixed(1).padStart(4, "0")}`;
  const md = ["# Narasi video Dermora", "", "Dibuat otomatis oleh `node scripts/video/render.mjs timeline` dari `video/remotion/src/narration.json`.",
    "Suara: edge-tts `id-ID-GadisNeural`. Kolom *ucapan* adalah teks yang dibacakan (angka dieja), *teks layar* adalah caption.", "",
    `Durasi total: ${mmss(T.totalFrames(scenes) / 30)}`, ""];
  let part = null;
  console.log(`total ${mmss(T.totalFrames(scenes) / 30)}`);
  scenes.forEach((s, i) => {
    const t0 = starts[i] / 30;
    if (s.part !== part) {
      part = s.part;
      console.log(`  ${mmss(t0)}  ${part}`);
      md.push(`## ${mmss(t0)} · ${part}`, "");
    }
    md.push(`**${mmss(t0)}** · ${s.label}${s.src ? ` (\`${s.src}\` ${s.from}–${s.to} s, ${s.rate.toFixed(2)}×)` : ""}`, "");
    (narr[T.sceneId(s)] ?? []).forEach((n, k) => {
      const at = mmss(t0 + s.lines[k].words[0][0]);
      md.push(`- \`${at}\` ${n.cap ?? n.say}${n.cap ? `  \n  *ucapan:* ${n.say}` : ""}`);
    });
    md.push("");
  });
  fs.writeFileSync(path.join(ROOT, "video/NARASI.md"), md.join("\n"));
  process.exit(0);
}

const availMb = Math.round(os.freemem() / 2 ** 20);
const memInfo = fs.readFileSync("/proc/meminfo", "utf8").match(/MemAvailable:\s+(\d+)/);
const available = memInfo ? Math.round(Number(memInfo[1]) / 1024) : availMb;
if (available < 2000) {
  console.error(`only ${available} MB available, not starting a render`);
  process.exit(1);
}

const propsFile = path.join(os.tmpdir(), `dermora-props-${process.pid}.json`);
fs.writeFileSync(propsFile, JSON.stringify({ meta }));
const common = [`--props=${propsFile}`, "--offthreadvideo-cache-size-in-bytes=268435456", "--offthreadvideo-video-threads=1"];
const run = (args) => execFileSync("npx", ["remotion", ...args, ...common], { cwd: PROJ, stdio: "inherit" });

try {
  if (mode === "still") {
    const [comp, frame, out] = rest;
    run(["still", "src/index.ts", comp, path.resolve(out), `--frame=${frame}`, "--concurrency=1"]);
  } else if (mode === "master") {
    // re-run only the audio mastering on an existing render (video/out/*.premaster.mp4)
    master(path.join(ROOT, "video/out/Dermora_UAS_Video.premaster.mp4"), path.join(ROOT, "video/out/Dermora_UAS_Video.mp4"));
  } else if (mode === "full") {
    const [comp, file] = ["Dermora", "Dermora_UAS_Video.mp4"];
    fs.mkdirSync(path.join(ROOT, "video/out"), { recursive: true });
    const conc = process.env.CONCURRENCY || "1";
    const out = path.join(ROOT, "video/out", file);
    const raw = out.replace(/\.mp4$/, ".premaster.mp4");
    run(["render", "src/index.ts", comp, raw, "--codec=h264", "--crf=20", "--audio-codec=aac", `--concurrency=${conc}`, ...rest]);
    master(raw, out);
  } else {
    console.error("usage: render.mjs full|still <Comp> <frame> <out.png>|timeline");
    process.exit(2);
  }
} finally {
  fs.rmSync(propsFile, { force: true });
}
