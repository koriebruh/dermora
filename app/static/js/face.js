// MediaPipe FaceLandmarker + ImageSegmenter (run in the browser) + face-guide quality checks.
const MP_VERSION = '0.10.14';
const MP_BASE = `https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@${MP_VERSION}`;
// Models are served by our own server (scripts/download_web_models.py puts them in app/static/models);
// Google's copy is the fallback when the local file is missing.
const MODEL_URLS = ['/static/models/face_landmarker.task',
  'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task'];
// Classes: 0 background, 1 hair, 2 body skin, 3 face skin, 4 clothes, 5 others (accessories).
const SEG_URLS = ['/static/models/selfie_multiclass_256x256.tflite',
  'https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite'];

/** Create a MediaPipe task trying each model URL (local first) and each delegate (GPU, then CPU). */
async function createTask(Task, fileset, urls, extra) {
  let last;
  for (const url of urls) {
    for (const delegate of ['GPU', 'CPU']) {
      try { return await Task.createFromOptions(fileset, { baseOptions: { modelAssetPath: url, delegate }, ...extra }); }
      catch (e) { last = e; }
    }
  }
  throw last;
}
export const HAIR = 1;
// The forehead as a polygon of mesh points (top of the mesh, brows' upper edge). If hair covers much
// of it, lesions there are hidden and the detector can mistake hair for acne. Measured on 40 faces
// (scripts/eval_skin_filter.py's set + two generated faces): with bangs 0.30 and 0.37, all others <= 0.09.
const FOREHEAD = [10, 338, 297, 332, 284, 300, 293, 334, 296, 336, 9, 107, 66, 105, 63, 70, 54, 103, 67, 109];
export const HAIR_MAX = 0.15;      // max share of the forehead's pixels labelled hair
const SEG_SIDE = 512;              // long side of the mask sent to the server

export const MAX_SIDE = 2560;  // longest side sent to the server (keeps the JPEG well under 10 MB)

// Calibration knobs for the auto-capture checks (tune on real webcams). Tight on purpose: the face
// must fill the oval, centred and frontal, so the photo looks like the close-up training photos.
export const LIMITS = {
  sizeMin: 0.78, sizeMax: 1.02,      // face-mesh height / oval height
  centerX: 0.14, centerY: 0.12,      // allowed offset, as a fraction of the oval radii
  yaw: 0.09, pitchMin: 0.32, pitchMax: 0.58, rollDeg: 6,
  lumaMin: 70, lumaMax: 210,         // mean luminance 0..255 of the face crop
  sharpMin: 35,                      // variance of Laplacian on a 128 px grayscale face crop
};

let mpPromise = null;
const landmarkers = {};
const segmenters = {};

async function loadMp() {
  mpPromise ??= (async () => {
    const mp = await import(`${MP_BASE}/vision_bundle.mjs`);
    const fileset = await mp.FilesetResolver.forVisionTasks(`${MP_BASE}/wasm`);
    return { mp, fileset };
  })();
  try { return await mpPromise; } catch (e) { mpPromise = null; throw e; }
}

/** mode: 'IMAGE' | 'VIDEO'. numFaces 2 so the "exactly one face" check can fail. */
export async function getLandmarker(mode) {
  if (landmarkers[mode]) return landmarkers[mode];
  const { mp, fileset } = await loadMp();
  landmarkers[mode] = await createTask(mp.FaceLandmarker, fileset, MODEL_URLS, { runningMode: mode, numFaces: 2 });
  return landmarkers[mode];
}

/** mode: 'IMAGE' | 'VIDEO'. Category mask only (no per-class confidence maps). */
export async function getSegmenter(mode) {
  if (segmenters[mode]) return segmenters[mode];
  const { mp, fileset } = await loadMp();
  segmenters[mode] = await createTask(mp.ImageSegmenter, fileset, SEG_URLS,
    { runningMode: mode, outputCategoryMask: true, outputConfidenceMasks: false });
  return segmenters[mode];
}

/** Copy a MediaPipe result's category mask to {w, h, data: Uint8Array} and free the result. */
function takeMask(res) {
  const m = res.categoryMask;
  const out = { w: m.width, h: m.height, data: m.getAsUint8Array().slice() };
  res.close();
  return out;
}

export async function segmentStill(source) {
  return takeMask((await getSegmenter('IMAGE')).segment(source));
}

export function segmentFrame(segmenter, video, now) {
  return takeMask(segmenter.segmentForVideo(video, now));
}

function inPoly(poly, x, y) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi + 1e-12) + xi) inside = !inside;
  }
  return inside;
}

/** Share of the forehead polygon's mask pixels labelled hair (points: normalized [[x, y]...] mesh). */
export function foreheadHair(mask, points) {
  const poly = FOREHEAD.map((i) => [points[i][0] * mask.w, points[i][1] * mask.h]);
  const xs = poly.map((p) => p[0]), ys = poly.map((p) => p[1]);
  const x0 = Math.max(0, Math.floor(Math.min(...xs))), x1 = Math.min(mask.w - 1, Math.ceil(Math.max(...xs)));
  const y0 = Math.max(0, Math.floor(Math.min(...ys))), y1 = Math.min(mask.h - 1, Math.ceil(Math.max(...ys)));
  const step = Math.max(1, Math.round(Math.max(x1 - x0, y1 - y0) / 120));   // about 120 samples across
  let n = 0, hair = 0;
  for (let y = y0; y <= y1; y += step) {
    for (let x = x0; x <= x1; x += step) {
      if (!inPoly(poly, x + 0.5, y + 0.5)) continue;
      n++; if (mask.data[y * mask.w + x] === HAIR) hair++;
    }
  }
  if (n) return hair / n;
  // a degenerate polygon (tests, a face seen edge-on): sample the points themselves
  const hits = poly.filter(([x, y]) => mask.data[Math.min(mask.h - 1, Math.max(0, Math.round(y))) * mask.w + Math.min(mask.w - 1, Math.max(0, Math.round(x)))] === HAIR);
  return hits.length / poly.length;
}

/** Mask -> grayscale PNG (pixel value = class), long side <= SEG_SIDE, nearest-neighbour. */
export function maskToPng(mask) {
  const s = Math.min(1, SEG_SIDE / Math.max(mask.w, mask.h));
  const w = Math.max(1, Math.round(mask.w * s)), h = Math.max(1, Math.round(mask.h * s));
  const img = new ImageData(w, h);
  for (let y = 0; y < h; y++) {
    const sy = Math.min(mask.h - 1, Math.floor(y / s));
    for (let x = 0; x < w; x++) {
      const v = mask.data[sy * mask.w + Math.min(mask.w - 1, Math.floor(x / s))];
      const o = (y * w + x) * 4;
      img.data[o] = img.data[o + 1] = img.data[o + 2] = v; img.data[o + 3] = 255;
    }
  }
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  c.getContext('2d').putImageData(img, 0, 0);
  return new Promise((ok) => c.toBlob(ok, 'image/png'));
}

/** Landmarks of a still image/canvas: {faces, points: [[x,y]...478] | null}. */
export async function detectStill(source) {
  const lm = await getLandmarker('IMAGE');
  const res = lm.detect(source);
  const faces = res.faceLandmarks?.length ?? 0;
  return { faces, points: faces === 1 ? toPoints(res.faceLandmarks[0]) : null };
}

export const toPoints = (lms) => lms.slice(0, 478).map((p) => [+p.x.toFixed(5), +p.y.toFixed(5)]);

/** Draw a source (video/bitmap) to a canvas, scaled down so the long side <= MAX_SIDE. Never mirrored. */
export function toCanvas(src, w, h) {
  const s = Math.min(1, MAX_SIDE / Math.max(w, h));
  const c = document.createElement('canvas');
  c.width = Math.round(w * s); c.height = Math.round(h * s);
  c.getContext('2d').drawImage(src, 0, 0, c.width, c.height);
  return c;
}

export const canvasToJpeg = (c) => new Promise((ok) => c.toBlob(ok, 'image/jpeg', 0.92));

// ---------------------------------------------------------------- quality checks

const work = document.createElement('canvas');
work.width = work.height = 128;
const wctx = work.getContext('2d', { willReadFrequently: true });

function faceStats(video, box) {
  wctx.drawImage(video, box.x, box.y, box.w, box.h, 0, 0, 128, 128);
  const d = wctx.getImageData(0, 0, 128, 128).data;
  const g = new Float32Array(128 * 128);
  let sum = 0;
  for (let i = 0; i < g.length; i++) {
    g[i] = 0.299 * d[i * 4] + 0.587 * d[i * 4 + 1] + 0.114 * d[i * 4 + 2];
    sum += g[i];
  }
  let n = 0, m = 0, m2 = 0;
  for (let y = 1; y < 127; y++) {
    for (let x = 1; x < 127; x++) {
      const i = y * 128 + x;
      const lap = g[i - 1] + g[i + 1] + g[i - 128] + g[i + 128] - 4 * g[i];
      n++; const dl = lap - m; m += dl / n; m2 += dl * (lap - m);
    }
  }
  return { luma: sum / g.length, sharp: m2 / n };
}

/** Oval guide in video pixel coordinates (must match the SVG drawn in analisis.js). */
export function ovalFor(w, h) {
  const ry = 0.36 * h;
  return { cx: 0.5 * w, cy: 0.48 * h, rx: 0.75 * ry, ry };
}

/**
 * Evaluate one video frame. Returns {checks: [{key,label,ok}], hint, ok}.
 * faces: result.faceLandmarks from detectForVideo; mask: latest segmentation of the video (or null
 * when the segmenter is unavailable, then the hair check is skipped).
 */
export function evaluate(video, faces, mask = null) {
  const W = video.videoWidth, H = video.videoHeight;
  const checks = [];
  const add = (key, label, ok, hint) => checks.push({ key, label, ok, hint });
  if (faces.length !== 1) {
    add('face', 'Satu wajah', false, faces.length ? 'Pastikan hanya ada satu wajah di kamera' : 'Wajah belum terdeteksi');
    return finish(checks);
  }
  add('face', 'Satu wajah', true);
  const P = faces[0].map((p) => ({ x: p.x * W, y: p.y * H }));
  const xs = P.map((p) => p.x), ys = P.map((p) => p.y);
  const box = { x: Math.min(...xs), y: Math.min(...ys) };
  box.w = Math.max(...xs) - box.x; box.h = Math.max(...ys) - box.y;
  const o = ovalFor(W, H);
  const L = LIMITS;

  const size = box.h / (2 * o.ry);
  add('size', 'Jarak', size >= L.sizeMin && size <= L.sizeMax, size < L.sizeMin ? 'Dekatkan wajah ke kamera' : 'Jauhkan wajah sedikit');
  const dx = Math.abs(box.x + box.w / 2 - o.cx) / o.rx, dy = Math.abs(box.y + box.h / 2 - o.cy) / o.ry;
  add('center', 'Di tengah oval', dx <= L.centerX && dy <= L.centerY, 'Posisikan wajah di tengah oval');

  // Head pose from landmark geometry: 1 nose tip, 234/454 face sides, 33/263 outer eye corners, 152 chin.
  const yaw = (P[1].x - P[234].x) / (P[454].x - P[234].x) - 0.5;
  const eyeY = (P[33].y + P[263].y) / 2;
  const pitch = (P[1].y - eyeY) / (P[152].y - eyeY);
  const roll = Math.abs(Math.atan2(P[263].y - P[33].y, P[263].x - P[33].x) * 180 / Math.PI);
  const rollOk = Math.min(roll, 180 - roll) <= L.rollDeg;
  if (mask) {
    const hair = foreheadHair(mask, faces[0].map((p) => [p.x, p.y]));
    add('hair', 'Dahi terlihat', hair <= HAIR_MAX, 'Rapikan rambut agar dahi terlihat');
  }
  add('pose', 'Menghadap depan', Math.abs(yaw) <= L.yaw && pitch >= L.pitchMin && pitch <= L.pitchMax && rollOk,
    !rollOk ? 'Tegakkan kepala' : Math.abs(yaw) > L.yaw ? 'Hadapkan wajah lurus ke kamera' : pitch < L.pitchMin ? 'Turunkan dagu sedikit' : 'Angkat dagu sedikit');

  const s = faceStats(video, box);
  add('light', 'Cahaya', s.luma >= L.lumaMin && s.luma <= L.lumaMax, s.luma < L.lumaMin ? 'Cahaya kurang, cari tempat lebih terang' : 'Terlalu terang, hindari cahaya langsung');
  add('sharp', 'Tajam', s.sharp >= L.sharpMin, 'Gambar buram, tahan kamera tetap diam');
  return finish(checks);
}

function finish(checks) {
  const bad = checks.find((c) => !c.ok);
  return { checks, ok: !bad, hint: bad ? bad.hint : 'Tahan posisi...' };
}
