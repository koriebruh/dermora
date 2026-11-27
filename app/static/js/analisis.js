// /analisis page: photo input (camera scan or upload), questionnaire, submit, result.
import {
  HAIR_MAX, detectStill, evaluate, foreheadHair, getLandmarker, getSegmenter, maskToPng, ovalFor,
  segmentFrame, segmentStill, toCanvas,
} from './face.js';
import { render } from './result.js';
import { t, LANG } from './pastel.js';

const $ = (id) => document.getElementById(id);
const MAX_BYTES = 10 * 1024 * 1024;  // original file; what is uploaded is the re-encoded JPEG below
const MIN_SIDE = 256;
const UPLOAD_SIDE = 1600;  // long side of the uploaded JPEG: keeps it far under Vercel's 4.5 MB request limit
const UPLOAD_QUALITY = 0.85;
const TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const BOOL_FIELDS = ['sensitive', 'pain', 'itchy', 'uniform_small_bumps', 'dark_marks', 'scars', 'menstrual_flare',
  'pregnant_or_breastfeeding', 'avoid_fragrance', 'avoid_alcohol'];

const state = { blob: null, landmarks: null, seg: null, photoUrl: null, result: null };

// face.js (shared, Indonesian) returns chip labels by key and hint sentences; show them in the page language.
const FACE_HINTS = {
  'Pastikan hanya ada satu wajah di kamera': 'one', 'Wajah belum terdeteksi': 'noface', 'Dekatkan wajah ke kamera': 'closer',
  'Jauhkan wajah sedikit': 'farther', 'Posisikan wajah di tengah oval': 'center', 'Rapikan rambut agar dahi terlihat': 'hair',
  'Tegakkan kepala': 'roll', 'Hadapkan wajah lurus ke kamera': 'yaw', 'Turunkan dagu sedikit': 'chin_down',
  'Angkat dagu sedikit': 'chin_up', 'Cahaya kurang, cari tempat lebih terang': 'dark',
  'Terlalu terang, hindari cahaya langsung': 'bright', 'Gambar buram, tahan kamera tetap diam': 'blur',
};
const hintText = (h) => (h === 'Tahan posisi...' ? t('js.analisis.cam.hold') : FACE_HINTS[h] ? t(`js.analisis.hint.${FACE_HINTS[h]}`) : h);
const checkLabel = (c) => { const k = `js.analisis.check.${c.key}`, v = t(k); return v === k ? c.label : v; };

// ---------------------------------------------------------------- tabs

const tabs = [$('tab-camera'), $('tab-upload')];
function selectTab(tab) {
  for (const t of tabs) {
    const on = t === tab;
    t.setAttribute('aria-selected', String(on));
    t.tabIndex = on ? 0 : -1;
    $(t.getAttribute('aria-controls')).classList.toggle('hidden', !on);
  }
  if (tab !== tabs[0]) stopCamera();
}
tabs.forEach((t, i) => {
  t.addEventListener('click', () => selectTab(t));
  t.addEventListener('keydown', (e) => {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    const next = tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
    selectTab(next); next.focus();
  });
});

// ---------------------------------------------------------------- photo state

function setPhoto(blob, landmarks, note, warn = false, seg = null) {
  if (state.photoUrl) URL.revokeObjectURL(state.photoUrl);
  state.blob = blob; state.landmarks = landmarks; state.seg = seg;
  state.photoUrl = blob ? URL.createObjectURL(blob) : null;
  $('preview-wrap').classList.toggle('hidden', !blob);
  if (blob) $('preview').src = state.photoUrl;
  $('preview-note').textContent = note;
  $('preview-note').className = `mt-2 rounded-2xl px-3 py-2 text-sm font-bold ${warn ? 'bg-butter-100 text-butter-700' : 'bg-mint-100 text-mint-700'}`;
  updateSteps();
}

/** Downscale so the long side <= UPLOAD_SIDE (short side never below MIN_SIDE). Same canvas for landmarks,
 * mask and the JPEG, so the normalized points still line up. */
function fitUpload(src) {
  const s = Math.min(1, Math.max(UPLOAD_SIDE / Math.max(src.width, src.height), MIN_SIDE / Math.min(src.width, src.height)));
  if (s === 1) return src;
  const c = document.createElement('canvas');
  c.width = Math.round(src.width * s); c.height = Math.round(src.height * s);
  c.getContext('2d').drawImage(src, 0, 0, c.width, c.height);
  return c;
}

// Show the photo at once while face detection runs (can take seconds on slow devices), never an empty frame.
function showPending(canvas) {
  $('preview').src = canvas.toDataURL('image/jpeg', 0.8);
  $('preview-note').textContent = t('js.analisis.detecting');
  $('preview-note').className = 'mt-2 rounded-2xl bg-sky-100 px-3 py-2 text-sm font-bold text-sky-700';
  $('preview-wrap').classList.remove('hidden');
}

async function finishStill(canvas) {
  canvas = fitUpload(canvas);
  let res = { faces: 0, points: null }, failed = false;
  // Landmarks (zones, face crop) and the hair/skin mask (drops boxes on hair) of the exact photo sent.
  const [lm, mask] = await Promise.allSettled([detectStill(canvas), segmentStill(canvas)]);
  if (lm.status === 'fulfilled') res = lm.value; else failed = true;
  const seg = mask.status === 'fulfilled' ? await maskToPng(mask.value) : null;
  const blob = await new Promise((ok) => canvas.toBlob(ok, 'image/jpeg', UPLOAD_QUALITY));  // canvas re-encode = no EXIF
  if (failed) setPhoto(blob, null, t('js.analisis.note.lm_fail'), true, seg);
  else if (res.faces === 1 && seg && foreheadHair(mask.value, res.points) > HAIR_MAX) {
    setPhoto(blob, res.points, t('js.analisis.note.hair'), true, seg);
  } else if (res.faces === 1) setPhoto(blob, res.points, t('js.analisis.note.ok'), false, seg);
  else setPhoto(blob, null, t(res.faces > 1 ? 'js.analisis.note.many' : 'js.analisis.note.none'), true, seg);
}

// ---------------------------------------------------------------- upload

$('file').addEventListener('change', async (e) => {
  const file = e.target.files[0];
  e.target.value = '';
  if (!file) return;
  if (!TYPES.includes(file.type)) return setPhoto(null, null, ''), showFormError(t('js.analisis.err.type'));
  if (file.size > MAX_BYTES) return setPhoto(null, null, ''), showFormError(t('js.analisis.err.size'));
  let bmp;
  try {
    // EXIF-corrected pixels, so the landmarks match what the server sees after exif_transpose.
    bmp = await createImageBitmap(file, { imageOrientation: 'from-image' });
  } catch {
    return showFormError(t('js.analisis.err.read'));
  }
  if (Math.min(bmp.width, bmp.height) < MIN_SIDE) return showFormError(t('js.analisis.err.small', { min: MIN_SIDE }));
  showFormError('');
  // Re-encode via canvas: same orientation as the landmarks, and EXIF/GPS metadata is stripped.
  const canvas = toCanvas(bmp, bmp.width, bmp.height);
  showPending(canvas);
  await finishStill(canvas);
  bmp.close();
});

// ---------------------------------------------------------------- camera scan

const video = $('cam-video');
let stream = null, raf = 0, lastTick = 0, okSince = 0, lastHint = '', capturing = false;
let segmenter = null, segPending = false, segSince = 0, mask = null, lastSeg = 0;
const SEG_EVERY_MS = 400;
const SEG_WAIT_MS = 10000;  // auto-capture waits this long for the hair check model, then goes without it
const HOLD_MS = 1500;

async function openCamera() {
  if (!navigator.mediaDevices?.getUserMedia) {
    $('cam-start').querySelector('p').textContent = t('js.analisis.cam.unsupported');
    return;
  }
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: 'user', width: { ideal: 1920, min: 1280 }, height: { ideal: 1080, min: 720 } }, audio: false,
    }).catch(() => navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false }));
  } catch {
    $('cam-start').querySelector('p').textContent = t('js.analisis.cam.denied');
    return;
  }
  video.srcObject = stream;
  await video.play();
  $('cam-start').classList.add('hidden');
  $('cam-live').classList.remove('hidden');
  // Match the stage to the video aspect so the oval is drawn in video coordinates.
  const W = video.videoWidth, H = video.videoHeight, o = ovalFor(W, H);
  const stage = video.parentElement;
  stage.className = 'cam-stage relative mx-auto w-full max-w-xl overflow-hidden rounded-[24px] border-2 border-ink bg-ink';
  stage.style.aspectRatio = `${W} / ${H}`;
  const ov = { cx: 50, cy: (o.cy / H) * 100, rx: (o.rx / W) * 100, ry: (o.ry / H) * 100 };
  for (const e of stage.querySelectorAll('ellipse')) for (const [k, val] of Object.entries(ov)) e.setAttribute(k, val);

  setHint(t('js.analisis.cam.loading'));
  let lm;
  try { lm = await getLandmarker('VIDEO'); } catch {
    setHint(t('js.analisis.cam.lm_fail'));
    return;
  }
  // Optional: without the segmenter the "forehead visible" check is skipped, nothing else changes.
  // Created after the landmarker: creating both MediaPipe tasks at once stalled in testing.
  segPending = true; segSince = performance.now();
  getSegmenter('VIDEO').then((s) => { segmenter = s; }).catch(() => {}).finally(() => { segPending = false; });
  const loop = (now) => {
    if (!stream) return;
    raf = requestAnimationFrame(loop);
    if (now - lastTick < 100 || video.readyState < 2 || capturing) return;  // ~10 Hz
    lastTick = now;
    if (segmenter && now - lastSeg >= SEG_EVERY_MS) {
      lastSeg = now;
      try { mask = segmentFrame(segmenter, video, now); } catch { segmenter = null; mask = null; }
    }
    const res = evaluate(video, lm.detectForVideo(video, now).faceLandmarks ?? [], mask);
    if (!mask && (segPending || segmenter) && now - segSince < SEG_WAIT_MS) {  // wait for the first mask
      res.checks.push({ key: 'hair', label: t('js.analisis.check.hair'), ok: false, hint: t('js.analisis.cam.hair_loading') });
      if (res.ok) { res.ok = false; res.hint = t('js.analisis.cam.hair_loading'); }
    }
    renderChecks(res.checks);
    $('cam-oval').setAttribute('stroke', res.ok ? '#3dbf95' : '#ffffff');
    if (!res.ok) { okSince = 0; $('cam-countdown').classList.add('hidden'); setHint(hintText(res.hint)); return; }
    okSince ||= now;
    const left = HOLD_MS - (now - okSince);
    if (left <= 0) { capture(); return; }
    const cd = $('cam-countdown'), digit = String(Math.ceil(left / 500));
    if (cd.textContent !== digit || cd.classList.contains('hidden')) {  // restart the pop animation per digit
      cd.textContent = digit; cd.classList.remove('pop'); void cd.offsetWidth; cd.classList.add('pop');
    }
    $('cam-countdown').classList.remove('hidden');
    setHint(t('js.analisis.cam.hold'));
  };
  raf = requestAnimationFrame(loop);
}

function setHint(text) {
  if (text !== lastHint) { $('cam-hint').textContent = text; lastHint = text; }
}

function renderChecks(checks) {
  // Reuse the chips so their state change can transition instead of being re-created every tick.
  const ul = $('cam-checks');
  while (ul.children.length > checks.length) ul.lastElementChild.remove();
  checks.forEach((c, i) => {
    const li = ul.children[i] ?? ul.appendChild(document.createElement('li'));
    li.className = `chip${c.ok ? ' ok' : ''}`;
    const text = `${c.ok ? '✓' : '○'} ${checkLabel(c)}`;
    if (li.textContent !== text) li.textContent = text;
  });
}

function stopCamera() {
  cancelAnimationFrame(raf);
  stream?.getTracks().forEach((t) => t.stop());
  stream = null; okSince = 0; lastHint = ''; mask = null; lastSeg = 0; segPending = false;
  video.srcObject = null;
  $('cam-live').classList.add('hidden');
  $('cam-start').classList.remove('hidden');
  $('cam-countdown').classList.add('hidden');
}

async function capture() {
  if (!stream || capturing) return;
  capturing = true;
  // Un-mirrored full-resolution frame; landmarks are recomputed on this exact frame (IMAGE mode).
  const canvas = toCanvas(video, video.videoWidth, video.videoHeight);
  stopCamera();
  showPending(canvas);
  await finishStill(canvas);
  capturing = false;
  $('preview-wrap').scrollIntoView({ behavior: 'smooth', block: 'center' });
}

$('cam-open').addEventListener('click', openCamera);
$('cam-stop').addEventListener('click', stopCamera);
$('cam-shot').addEventListener('click', capture);

// ---------------------------------------------------------------- questionnaire + submit

const form = $('q-form');

function showFormError(msg) {
  $('form-error').textContent = msg;
  $('form-error').classList.toggle('hidden', !msg);
}

function readForm() {
  const q = {};
  let firstBad = null;
  for (const fs of form.querySelectorAll('fieldset[data-q]')) {
    const name = fs.dataset.q;
    const checked = fs.querySelector('input:checked');
    fs.classList.toggle('invalid', !checked);
    $(`err-${name}`).classList.toggle('hidden', !!checked);
    if (!checked) { firstBad ??= fs; continue; }
    if (checked.value === '') continue;  // "Tidak tahu" / "Not sure" -> schema default
    q[name] = BOOL_FIELDS.includes(name) ? checked.value === 'true' : checked.value;
  }
  return { q, firstBad };
}

form.addEventListener('change', (e) => {
  const fs = e.target.closest('fieldset[data-q]');
  if (fs) { fs.classList.remove('invalid'); $(`err-${fs.dataset.q}`).classList.add('hidden'); }
  updateSteps();
});

// ---------------------------------------------------------------- progress (UI only: step bar, answered counter)

function updateSteps() {
  const sets = [...form.querySelectorAll('fieldset[data-q]')];
  const n = sets.filter((fs) => fs.classList.toggle('done', !!fs.querySelector('input:checked'))).length;
  const all = n === sets.length;
  $('q-count').textContent = t('js.analisis.answered', { n, total: sets.length });
  $('q-bar').style.width = `${(n / sets.length) * 100}%`;
  $('q-yay').classList.toggle('hidden', !all);
  const done = { foto: !!state.blob, kuesioner: all, hasil: !!state.result };
  let current = false;
  for (const b of document.querySelectorAll('#steps .step')) {
    const d = done[b.dataset.step];
    b.classList.toggle('done', d);
    b.classList.toggle('current', !d && !current && (current = true));
    b.querySelector('.dot').textContent = d ? '✓' : b.dataset.n;
    b.setAttribute('aria-label', t('js.analisis.step_label', { n: b.dataset.n, label: b.textContent.slice(1).trim() }) + (d ? t('js.analisis.step_done') : ''));
  }
}
document.querySelectorAll('#steps .step').forEach((b) => b.addEventListener('click', () => {
  $(b.dataset.target).scrollIntoView({ behavior: 'smooth', block: 'center' });
}));
form.addEventListener('reset', () => setTimeout(updateSteps));
$('btn-edit').addEventListener('click', () => updateSteps());
updateSteps();

const STAGES = [1, 2, 3, 4, 5].map((i) => t(`js.analisis.stage${i}`));

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  showFormError('');
  if (!state.blob) {
    showFormError(t('js.analisis.err.nophoto'));
    $('h-foto').scrollIntoView({ behavior: 'smooth' });
    return;
  }
  const { q, firstBad } = readForm();
  if (firstBad) {
    showFormError(t('js.analisis.err.unanswered'));
    firstBad.querySelector('input').focus();
    return;
  }
  if (!$('consent').checked) { showFormError(t('js.analisis.err.consent')); $('consent').focus(); return; }

  const fd = new FormData();
  fd.append('image', state.blob, 'wajah.jpg');
  fd.append('questionnaire', JSON.stringify(q));
  if (state.landmarks) fd.append('landmarks', JSON.stringify(state.landmarks));
  if (state.seg) fd.append('segmentation', state.seg, 'segmentasi.png');
  fd.append('lang', LANG);  // language of the server-side texts (conclusions, advice, routine...)

  const btn = $('submit');
  btn.disabled = true;
  $('preview-wrap').classList.add('is-scanning');
  let i = 0;
  const status = $('status');
  const tick = () => { status.replaceChildren(Object.assign(document.createElement('span'), { className: 'spinner' }), ` ${STAGES[Math.min(i++, STAGES.length - 1)]}`); };
  tick();
  const timer = setInterval(tick, 1500);
  try {
    const resp = await fetch('/api/analyze', { method: 'POST', body: fd });
    const body = await resp.json().catch(() => ({}));
    if (!resp.ok) throw new Error(typeof body.detail === 'string' ? body.detail : t('js.analisis.err.http', { status: resp.status }));
    state.result = body;
    render(body, state.photoUrl);
    // a numbers-only summary (no photo, no answers) for the AI consultation page, kept in this browser only
    try {
      const v = body.vision, e = body.expert;
      localStorage.setItem('aj:last-analysis', JSON.stringify({
        total: v.total, severity_label: v.severity_label, counts_by_type: v.counts_by_type, counts_by_zone: v.counts_by_zone,
        conclusions: e.conclusions.map((c) => ({ code: c.code, name: c.name, percent: Math.round(c.percent) })),
        refer_to_doctor: e.refer_to_doctor, at: new Date().toISOString(),
      }));
    } catch { /* storage blocked: the consultation simply runs without it */ }
    $('input-view').classList.add('hidden');
    $('result-view').classList.remove('hidden');
    $('result-view').focus();
    window.scrollTo({ top: 0 });
    status.textContent = '';
  } catch (err) {
    status.textContent = '';
    showFormError(err instanceof TypeError ? t('js.analisis.err.network') : err.message);
  } finally {
    clearInterval(timer);
    $('preview-wrap').classList.remove('is-scanning');
    btn.disabled = false;
  }
});

// ---------------------------------------------------------------- result actions

$('btn-edit').addEventListener('click', () => {  // keep photo, change answers
  $('result-view').classList.add('hidden');
  $('input-view').classList.remove('hidden');
  $('h-q').scrollIntoView({ behavior: 'smooth' });
  form.querySelector('input').focus({ preventScroll: true });
});

$('btn-reset').addEventListener('click', () => {
  form.reset();
  form.querySelectorAll('fieldset').forEach((f) => f.classList.remove('invalid'));
  form.querySelectorAll('.err').forEach((p) => p.classList.add('hidden'));
  setPhoto(null, null, '');
  state.result = null;
  showFormError('');
  $('result-view').classList.add('hidden');
  $('input-view').classList.remove('hidden');
  window.scrollTo({ top: 0 });
  tabs[0].focus();
});

$('btn-download').addEventListener('click', () => {
  if (!state.result) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(state.result, null, 2)], { type: 'application/json' }));
  const a = Object.assign(document.createElement('a'), { href: url, download: `${t('js.analisis.file')}-${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.json` });
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

window.addEventListener('pagehide', stopCamera);
