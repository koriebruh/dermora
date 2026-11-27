// Single source of truth for both cuts. Pure data (no imports) so scripts/video/timeline.mjs can print it.
// Times: `from`/`to` are seconds in the source clip (video/raw, see video/SHOTLIST.md); caption `at` is
// seconds from the start of the scene (output time). Every number on screen comes from README / docs/laporan / results.

export type Zoom = { x: number; y: number; s: number; at?: number; until?: number };
export type Scene = {
  kind: string; // slide kind, or "clip"
  part: string; // section for the timeline table
  label: string; // chip top-left
  dur?: number; // slides
  src?: string; from?: number; to?: number; rate?: number; base?: number; zoom?: Zoom; // clips
  p?: Record<string, unknown>;
  sticker?: { art: string; at: number; text: string }; // mascot pop-in on a clip
  lines?: Line[]; // filled by plan()
  cues?: number[]; // first-word time of each line, drives slide animations
};

export const FPS = 30;
export type Word = [number, number, string];
/** A narration line placed in its scene: audio file starts at `at`, speech ends at `end` (scene seconds). */
export type Line = { file: string; at: number; end: number; cap: string; words: Word[] };
export type NLine = { say: string; cap?: string; pause?: number };
export type VLine = { file: string; dur: number; words: Word[] };
export const sceneFrames = (s: Scene) =>
  Math.round((s.dur ?? ((s.to as number) - (s.from as number)) / (s.rate ?? 1)) * FPS);

export type Trans = { kind: "fade" | "slide" | "wipe"; dir: "from-right" | "from-bottom" | "from-left"; frames: number; whoosh: boolean };

/** Transition into scene i: soft dissolve inside a clip, rotating slide/wipe between clips, slide between slides, fade between sections. */
export const transInto = (scenes: Scene[], i: number): Trans | null => {
  if (i === 0) return null;
  const a = scenes[i - 1];
  const b = scenes[i];
  if (a.part !== b.part) return { kind: "fade", dir: "from-right", frames: 18, whoosh: true };
  if (a.src && b.src && a.src === b.src) return { kind: "fade", dir: "from-right", frames: 8, whoosh: false };
  if (a.src && b.src) {
    const v = (["slide", "slide", "wipe"] as const)[i % 3];
    const dir = (["from-right", "from-bottom", "from-left"] as const)[i % 3];
    return { kind: v, dir, frames: 18, whoosh: true };
  }
  return { kind: "slide", dir: "from-right", frames: 16, whoosh: true };
};

/** Start frame of every scene (transitions overlap scenes). */
export const sceneStarts = (scenes: Scene[]) => {
  let f = 0;
  return scenes.map((s, i) => {
    f -= transInto(scenes, i)?.frames ?? 0;
    const at = f;
    f += sceneFrames(s);
    return at;
  });
};

// Cursor clicks in the raw clips (seconds), from video/raw/*.json marks and video/SHOTLIST.md.
const CLICKS: Record<string, number[]> = {
  "01_beranda.mp4": [14.32, 17.84, 20.77, 23.85, 27.53],
  "02_analisis_upload.mp4": [2.2, 4.74, 47.98, 49.69],
  "03_hasil.mp4": [7.63, 12.11, 15.78, 28.13, 50.0],
  "04_kamera.mp4": [0.02, 2.02],
  "05_skincare.mp4": [17.9, 23.77, 40.72],
  "06_kamus_bahan.mp4": [5.5],
  "07_konsultasi.mp4": [13.3, 49.1],
  "08_tentang.mp4": [5.73, 9.34, 12.6, 15.85],
  "09a_bahasa.mp4": [2.21, 16.89],
  "09b_mobile.mp4": [12.01],
};

export type Sfx = [number, "pop" | "click" | "chime" | "tickroll", number];

/** Sound effects for a planned scene, in seconds from the scene start (cues = narration line starts). */
export const sfxFor = (s: Scene): Sfx[] => {
  const c = (k: number, d = 0) => (s.cues?.[Math.min(k, (s.cues?.length ?? 1) - 1)] ?? 0) + d;
  const after = (k: number) => (s.lines?.[Math.min(k, (s.lines?.length ?? 1) - 1)]?.end ?? 0) + 0.05; // chimes after the key words
  const pops = (ts: number[], v = 0.22): Sfx[] => ts.map((t) => [Math.max(0, t - 0.12), "pop", v]);
  if (s.kind === "clip") {
    const r = s.rate ?? 1;
    const out: Sfx[] = (CLICKS[s.src as string] ?? [])
      .filter((t) => t >= (s.from as number) && t < (s.to as number))
      .map((t) => [(t - (s.from as number)) / r, "click", 0.35]);
    if (s.sticker) out.push([s.sticker.at, "pop", 0.25]);
    return out;
  }
  const steps = ((s.p?.steps ?? []) as { line: number }[]).filter((x) => x.line > 0).map((x) => c(x.line, 1.1));
  const table: Record<string, Sfx[]> = {
    title: pops([0.1], 0.35),
    problem: pops([c(0), c(1), c(2), c(3)]),
    goals: pops([c(1), c(2), c(3)]),
    arch: pops(steps, 0.18),
    flow: pops([c(1), c(2), c(2, 3)], 0.18),
    counters: [[c(0, 0.3), "tickroll", 0.15], ...pops([c(1)], 0.18)],
    formula: [...pops([c(0), c(1), c(2), c(3)], 0.18), [after(4), "chime", 0.25]],
    code: (s.cues ?? []).slice(1).map((t) => [t - 0.1, "click", 0.22] as Sfx),
    resultsDet: [[0.6, "tickroll", 0.25], [after(3), "chime", 0.25]],
    resultsTiles: [...pops([c(0), c(2)], 0.2), [after(1), "chime", 0.28]],
    limits: pops([c(0), c(1), c(2)]),
    thanks: [[after(2), "chime", 0.32], ...pops([c(0)], 0.2)],
  };
  return table[s.kind] ?? [];
};

export const totalFrames = (scenes: Scene[]) =>
  scenes.reduce((n, s, i) => n + sceneFrames(s) - (transInto(scenes, i)?.frames ?? 0), 0);

const clip = (src: string, label: string, from: number, to: number, rate: number, extra: Partial<Scene> = {}): Scene => ({
  kind: "clip", part: "", label, src, from, to, rate, ...extra,
});
const inPart = (part: string, scenes: Omit<Scene, "part">[]): Scene[] => scenes.map((s) => ({ ...s, part }));

const ARCH_FULL = [
  { line: 0, rect: [0, 0, 2756, 2786], title: "Gambaran besar", body: "Browser, server FastAPI, sistem pakar, dan basis data produk." },
  { line: 1, rect: [560, 40, 2700, 400], title: "MediaPipe di browser", body: "478 titik wajah dan segmentasi kulit dihitung di perangkat, jadi server lebih ringan." },
  { line: 2, rect: [70, 860, 1900, 1530], title: "YOLO11s + EfficientNet-B0", body: "Detektor satu tahap yang cepat (ukuran small muat di GPU 4 GB), lalu classifier kecil tapi akurat lewat transfer learning." },
  { line: 4, rect: [400, 1590, 1850, 1930], title: "Forward chaining + CF", body: "Semua fakta tersedia di awal; CF menampung keyakinan model dan jawaban pengguna." },
  { line: 5, rect: [1060, 1970, 1790, 2310], title: "Rekomendasi", body: "Kesimpulan dipetakan ke bahan aktif bersitasi, rutinitas pagi/malam, dan produk." },
  { line: 6, rect: [1900, 480, 2690, 1545], title: "Dr. Lumi", body: "Asisten LLM pelengkap yang hanya membaca data aplikasi lewat 5 tool hanya-baca." },
];

export const FULL: Scene[] = [
  ...inPart("1. Pembuka", [
    { kind: "title", label: "Pembuka", dur: 10 },
  ]),
  ...inPart("2. Masalah & tujuan", [
    { kind: "problem", label: "Latar belakang", dur: 17 },
    { kind: "goals", label: "Tujuan", dur: 15 },
  ]),
  ...inPart("3. Metode & alasan", [
    { kind: "arch", label: "Metode · Arsitektur", dur: 39, p: { steps: ARCH_FULL } },
    { kind: "flow", label: "Metode · Alur analisis", dur: 14 },
  ]),
  ...inPart("4. Basis pengetahuan & inferensi", [
    { kind: "counters", label: "Basis pengetahuan", dur: 13 },
    { kind: "formula", label: "Inferensi · Certainty Factor", dur: 29 },
  ]),
  ...inPart("5. Walkthrough kode", [
    { kind: "code", label: "Kode · Mesin inferensi", dur: 19, p: { which: 0 } },
    { kind: "code", label: "Kode · Filter non-kulit", dur: 19, p: { which: 1 } },
  ]),
  ...inPart("6. Demo", [
    clip("01_beranda.mp4", "Demo · Beranda", 0, 3.2, 1),
    clip("01_beranda.mp4", "Demo · Beranda", 11.6, 24, 1.5, { zoom: { x: 830, y: 640, s: 1.35, at: 0.8, until: 7.8 }, sticker: { art: "maskot-cewe.webp", at: 0.8, text: "hasil asli model!" } }),
    clip("01_beranda.mp4", "Demo · Beranda", 24, 32.6, 2.4),
    clip("01_beranda.mp4", "Demo · Beranda", 46.3, 68.8, 3),
    clip("01_beranda.mp4", "Demo · Beranda", 68.8, 83.5, 2, { zoom: { x: 960, y: 400, s: 1.4, at: 1.5, until: 9.2 } }),
    clip("02_analisis_upload.mp4", "Demo · Analisis foto", 0, 4.7, 1.5),
    clip("02_analisis_upload.mp4", "Demo · Analisis foto", 4.7, 9.7, 2),
    clip("02_analisis_upload.mp4", "Demo · Analisis foto", 16.7, 22.4, 1.5, { zoom: { x: 600, y: 560, s: 1.5, at: 0.2, until: 3.6 } }),
    clip("02_analisis_upload.mp4", "Demo · Analisis foto", 22.4, 48, 3.4),
    clip("02_analisis_upload.mp4", "Demo · Analisis foto", 48, 58.4, 1.5),
    clip("03_hasil.mp4", "Demo · Hasil analisis", 0, 7.6, 1, { zoom: { x: 960, y: 550, s: 1.3, at: 0.4, until: 3.4 } }),
    clip("03_hasil.mp4", "Demo · Hasil analisis", 7.6, 20.9, 1.25, { zoom: { x: 960, y: 560, s: 1.3, at: 0.6, until: 10 } }),
    clip("03_hasil.mp4", "Demo · Hasil analisis", 20.9, 36.9, 2),
    clip("03_hasil.mp4", "Demo · Hasil analisis", 36.9, 44.6, 2),
    clip("03_hasil.mp4", "Demo · Hasil analisis", 44.6, 56.5, 1.5, { zoom: { x: 960, y: 520, s: 1.25, at: 0.5, until: 4.8 }, sticker: { art: "maskot-cewe.webp", at: 5, text: "bisa ditelusuri!" } }),
    clip("03_hasil.mp4", "Demo · Hasil analisis", 56.5, 65.6, 1.5),
    clip("04_kamera.mp4", "Demo · Scan kamera", 0, 4.4, 1.5),
    clip("04_kamera.mp4", "Demo · Scan kamera", 4.4, 28.3, 3, { zoom: { x: 730, y: 400, s: 1.6, at: 0.3, until: 99 } }),
    clip("04_kamera.mp4", "Demo · Scan kamera", 28.3, 31.6, 1, { zoom: { x: 730, y: 400, s: 1.6, at: -1, until: 2.2 } }),
    clip("04_kamera.mp4", "Demo · Scan kamera", 39.5, 45.4, 1.1),
    clip("05_skincare.mp4", "Demo · Rak Skincare", 0, 9.8, 2),
    clip("05_skincare.mp4", "Demo · Rak Skincare", 9.8, 20.2, 1.5),
    clip("05_skincare.mp4", "Demo · Rak Skincare", 20.2, 24.5, 1, { zoom: { x: 1000, y: 820, s: 1.6, at: 0.3, until: 3.3 } }),
    clip("05_skincare.mp4", "Demo · Rak Skincare", 24.5, 40.7, 1.8, { zoom: { x: 960, y: 520, s: 1.3, at: 3.5, until: 10.4 }, sticker: { art: "maskot-cewe.webp", at: 4.5, text: "data resmi BPOM" } }),
    clip("06_kamus_bahan.mp4", "Demo · Kamus Bahan", 0, 16, 2, { zoom: { x: 960, y: 760, s: 1.3, at: 2.8, until: 7.6 } }),
    clip("06_kamus_bahan.mp4", "Demo · Kamus Bahan", 25.2, 33.8, 2.3),
    clip("07_konsultasi.mp4", "Demo · Tanya Dr. Lumi", 0, 13.4, 2),
    clip("07_konsultasi.mp4", "Demo · Tanya Dr. Lumi", 13.4, 21.6, 6),
    clip("07_konsultasi.mp4", "Demo · Tanya Dr. Lumi", 21.6, 36, 1.5, { zoom: { x: 760, y: 450, s: 1.35, at: 0.5, until: 9.4 }, sticker: { art: "maskot-cewe.webp", at: 1, text: "pakai data aplikasi!" } }),
    clip("07_konsultasi.mp4", "Demo · Tanya Dr. Lumi", 42, 55.4, 4),
    clip("07_konsultasi.mp4", "Demo · Tanya Dr. Lumi", 55.4, 72, 2.4),
    clip("08_tentang.mp4", "Demo · Tentang", 3, 19.1, 2.5),
    clip("09a_bahasa.mp4", "Demo · Dua bahasa", 2.2, 16.9, 3),
    clip("09b_mobile.mp4", "Demo · Tampilan HP", 0, 26, 5, { p: { phone: true } }),
  ]),
  ...inPart("7. Hasil evaluasi", [
    { kind: "resultsDet", label: "Hasil evaluasi · Detektor", dur: 21 },
    { kind: "resultsTiles", label: "Hasil evaluasi · Ringkasan", dur: 20 },
  ]),
  ...inPart("8. Keterbatasan & penutup", [
    { kind: "limits", label: "Keterbatasan", dur: 13 },
    { kind: "thanks", label: "Penutup", dur: 12 },
  ]),
];



export const sceneId = (s: Scene) =>
  s.kind === "clip" ? `${(s.src as string).replace(".mp4", "")}@${s.from}` : s.kind === "code" ? `code${s.p?.which}` : s.kind;

/** Fit every scene around its narration: lines are laid out back to back after the transition,
 *  slides last until the speech ends (+ a short hold), clips slow down if the speech needs longer. */
export const plan = (scenes: Scene[], narr: Record<string, NLine[]>, voice: Record<string, VLine[]>): Scene[] =>
  scenes.map((s, i) => {
    const id = sceneId(s);
    const nl = narr[id] ?? [];
    const vl = voice[id] ?? [];
    if (nl.length !== vl.length) throw new Error(`voice for ${id} is stale: run scripts/video/make_voice.py`);
    let t = (transInto(scenes, i)?.frames ?? 0) / FPS + 0.2;
    const lines: Line[] = nl.map((n, k) => {
      const w = vl[k].words;
      const start = t - w[0][0];
      const end = t + (w[w.length - 1][1] - w[0][0]);
      t = end + (n.pause ?? 250) / 1000;
      return { file: vl[k].file, at: start, end, cap: n.cap ?? n.say, words: w.map(([a, b, x]) => [a + start, b + start, x] as Word) };
    });
    const speechEnd = lines.length ? lines[lines.length - 1].end : 0;
    const cues = lines.map((l) => l.words[0][0]);
    if (s.kind !== "clip") {
      const hold = s.kind === "thanks" ? 1.8 : 0.8;
      return { ...s, dur: Math.round((speechEnd + hold) * FPS) / FPS, lines, cues };
    }
    const span = (s.to as number) - (s.from as number);
    const r0 = s.rate ?? 1;
    const tail = Math.max(0.45, (transInto(scenes, i + 1)?.frames ?? 0) / FPS + 0.25); // never leave mid-word
    const dur = Math.round(Math.max(span / r0, speechEnd + tail) * FPS) / FPS;
    const rate = span / dur;
    const k = r0 / rate; // output-time stretch for zoom / sticker times
    const zoom = s.zoom && { ...s.zoom, at: (s.zoom.at ?? 0) < 0 ? s.zoom.at : (s.zoom.at ?? 0) * k, until: (s.zoom.until ?? 99) >= 99 ? 99 : (s.zoom.until as number) * k };
    const sticker = s.sticker && { ...s.sticker, at: s.sticker.at * k };
    return { ...s, dur, rate, zoom, sticker, lines, cues };
  });
