// Renders an AnalysisResponse. All server strings go through textContent (never innerHTML).
// Charts are plain SVG/CSS. render() runs while #result-view is still display:none, so every
// animation is a CSS @keyframes that restarts on show; final values sit in the base style
// (reduced motion and screenshots therefore always show the real numbers).
import { reveal, countUp, tilt, t, LANG, shopLogo, thumbChain } from './pastel.js';

const LABELS = JSON.parse(document.getElementById('labels').textContent);
export const TYPE_COLORS = {  // keep in sync with app/service.py
  blackhead: '#475569', whitehead: '#0ea5e9', papule: '#f97316', pustule: '#eab308', nodule: '#dc2626',
};
const SEVERITY = Object.fromEntries(['ringan', 'sedang', 'parah', 'sangat_parah'].map((k) => [k, t(`js.analisis.sev.${k}`)]));
const SEV_ZONES = [['ringan', '#a8e6cf'], ['sedang', '#ffe38a'], ['parah', '#ffc4ad'], ['sangat_parah', '#ffb3cb']];
const CATEGORY = Object.fromEntries(['jenis', 'keparahan', 'kondisi', 'tindakan'].map((k) => [k, t(`js.analisis.cat.${k}`)]));
const CAT_TONE = { jenis: 'bg-peach-100 text-peach-700', keparahan: 'bg-butter-100 text-butter-700', kondisi: 'bg-sky-100 text-sky-700', tindakan: 'bg-bubble-100 text-bubble-700' };
const CAT_RING = { jenis: '#ff9a7a', keparahan: '#e0b400', kondisi: '#5bb4f5', tindakan: '#e05a87' };
const $ = (id) => document.getElementById(id);
const typeName = (k) => LABELS.types[k] ?? k;
const zoneName = (z) => LABELS.zones[z] ?? z;
const pct = (x) => `${(x * 100).toFixed(0)}%`;
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

function el(tag, cls = '', text = null, attrs = {}) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== null && text !== undefined) e.textContent = String(text);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  return e;
}
function svg(tag, attrs = {}, text = null) {
  const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== null) e.textContent = String(text);
  return e;
}
const safeUrl = (u) => (typeof u === 'string' && /^https?:\/\//i.test(u) ? u : null);
const fill = (node, children) => node.replaceChildren(...children);
// Enter / Space on a tabindex=0 role=button SVG part acts like a click.
const pressable = (node, fn) => {
  node.addEventListener('click', fn);
  node.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); fn(); } });
};

const K = '/static/img/konsep/';
const I = '/static/img/ikon/';
// small sticker icon in front of a text (removed when the file is missing)
const ico = (name, cls = 'ico mr-1') => { const img = el('img', cls, null, { src: `${I}${name}.webp`, alt: '', width: 24, height: 24 }); img.onerror = () => img.remove(); return img; };
// Decorative illustration: a missing file falls back or disappears.
function pic(src, cls, size, fallback = null) {
  const img = el('img', cls, null, { src, alt: '', width: size, height: size, decoding: 'async' });
  img.onerror = () => {
    img.onerror = null;
    if (fallback && fallback.startsWith('/')) img.src = fallback;
    else if (fallback) img.replaceWith(el('span', `${cls} grid place-items-center text-3xl`, fallback, { 'aria-hidden': 'true' }));
    else img.remove();
  };
  return img;
}
const typePic = (t, cls = 'h-10 w-10 shrink-0 object-contain', size = 40) => pic(`${K}jenis-${t}.webp`, cls, size);
const SEVERITY_PIC = { ringan: 'ringan', sedang: 'sedang', parah: 'parah', sangat_parah: 'parah' };
const CAT_PIC = (cat) => `${K}kat-${String(cat).toLowerCase()}.webp`;

function miniBar(value01, color) {
  const b = el('div', 'bar bar-sm', null, { role: 'presentation' });
  const f = el('span');
  f.style.width = `${Math.max(2, value01 * 100)}%`;
  f.style.background = color;
  b.append(f);
  return b;
}

// ---------------------------------------------------------------- summary

function sumCard(tone, title, icon, ...body) {
  const outer = el('div', `sum-card ${tone}`);
  const inner = el('div', 'flex h-full flex-col', null, { 'data-tilt': '' });
  const head = el('div', 'flex items-start justify-between gap-3');
  head.append(el('p', 'text-sm font-extrabold uppercase tracking-wide text-soft', title), icon);
  inner.append(head, ...body);
  outer.append(inner);
  return outer;
}

// five acne stickers with their count, bottom of the "total" card
function typeStrip(v) {
  const ul = el('ul', 'mt-auto grid grid-cols-5 gap-1 pt-4');
  Object.keys(TYPE_COLORS).forEach((k) => {
    const n = v.counts_by_type?.[k] ?? 0;
    const li = el('li', `flex flex-col items-center rounded-2xl border-2 border-ink/15 bg-white/70 py-1${n ? '' : ' opacity-50'}`, null, { title: typeName(k) });
    li.append(typePic(k, 'h-9 w-9 object-contain', 36), el('span', 'font-display text-sm font-bold tabular-nums', n), el('span', 'sr-only', typeName(k)));
    ul.append(li);
  });
  return ul;
}

function gauge(grade, label) {
  const g = Math.max(0, Math.min(3, grade | 0));
  const s = svg('svg', { viewBox: '0 0 200 112', class: 'gauge', role: 'img', 'aria-label': t('js.analisis.gauge', { g, label: SEVERITY[label] ?? label }) });
  const pt = (a, r) => [100 + r * Math.cos(a), 102 - r * Math.sin(a)].map((n) => n.toFixed(2));
  const arc = (a0, a1, r) => { const [x0, y0] = pt(a0, r), [x1, y1] = pt(a1, r); return `M${x0} ${y0}A${r} ${r} 0 0 1 ${x1} ${y1}`; };
  s.append(svg('path', { d: arc(Math.PI, 0, 78), stroke: '#2d2a32', 'stroke-width': 26, fill: 'none' }));
  SEV_ZONES.forEach(([, c], i) => {
    s.append(svg('path', { d: arc(Math.PI - (i * Math.PI) / 4, Math.PI - ((i + 1) * Math.PI) / 4, 78), stroke: c, 'stroke-width': 22, fill: 'none' }));
  });
  for (let i = 1; i < 4; i++) {
    const a = Math.PI - (i * Math.PI) / 4, [x0, y0] = pt(a, 66), [x1, y1] = pt(a, 90);
    s.append(svg('line', { x1: x0, y1: y0, x2: x1, y2: y1, stroke: '#2d2a32', 'stroke-width': 2 }));
  }
  const needle = svg('g', { class: 'needle', style: `--to:${-67.5 + g * 45}deg` });
  needle.append(svg('path', { d: 'M95.5 102 L100 34 L104.5 102 Z', fill: '#2d2a32' }), svg('circle', { cx: 100, cy: 102, r: 9, fill: '#fff', stroke: '#2d2a32', 'stroke-width': 3 }));
  s.append(needle);
  return s;
}

function cfRing(percent, color, size = 64) {
  const wrap = el('div', 'cf-ring shrink-0', null, { style: `width:${size}px;height:${size}px` });
  const s = svg('svg', { viewBox: '0 0 64 64', 'aria-hidden': 'true' });
  s.append(svg('circle', { cx: 32, cy: 32, r: 26, fill: '#fff', stroke: '#2d2a32', 'stroke-width': 2 }),
    svg('circle', { cx: 32, cy: 32, r: 22, fill: 'none', stroke: 'rgb(45 42 50 / .1)', 'stroke-width': 7 }),
    svg('circle', { cx: 32, cy: 32, r: 22, fill: 'none', stroke: color, 'stroke-width': 7, 'stroke-linecap': 'round', pathLength: 100,
      'stroke-dasharray': `${Math.max(0.01, Math.min(100, percent))} 100`, transform: 'rotate(-90 32 32)', class: 'ring-arc' }));
  wrap.append(s, el('span', 'cf-num', `${Math.round(percent)}%`));
  return wrap;
}

function renderSummary(v, e) {
  const zonesHit = Object.values(v.counts_by_zone ?? {}).filter((n) => n > 0).length;
  const typesHit = Object.values(v.counts_by_type ?? {}).filter((n) => n > 0).length;
  const big = el('p', 'mt-2 font-display text-6xl font-bold leading-none tabular-nums', v.total, { 'data-count': v.total });
  const totalCard = sumCard('bg-mint-100 tilt-l', t('js.analisis.sum.total'),
    v.total ? pic(`${K}maskot-cowo.webp`, 'sum-pic', 72) : pic(`${K}kosong.webp`, 'sum-pic', 72, `${K}maskot-cowo.webp`),
    big, el('p', 'mt-1 text-sm font-bold text-soft', v.total ? t('js.analisis.sum.hits', { types: typesHit, zones: zonesHit }) : t('js.analisis.sum.none')), typeStrip(v));

  const chips = el('div', 'mt-1 flex flex-wrap justify-center gap-1');
  SEV_ZONES.forEach(([k]) => chips.append(el('span', `sev-chip${k === v.severity_label ? ' on' : ''}`, SEVERITY[k])));
  const sevCard = sumCard('bg-peach-100 tilt-r', t('js.analisis.sum.sev'),
    pic(`${K}${SEVERITY_PIC[v.severity_label] ?? 'sedang'}.webp`, 'sum-pic', 72, `${K}maskot-cewe.webp`),
    gauge(v.severity_grade, v.severity_label),
    el('p', 'text-center font-display text-3xl font-bold leading-tight', SEVERITY[v.severity_label] ?? v.severity_label), chips,
    el('p', 'mt-auto pt-2 text-center text-xs text-soft', t('js.analisis.sum.hayashi', { g: v.severity_grade })));

  const p = e.primary;
  const row = el('div', 'mt-3 flex items-center gap-3');
  if (p) row.append(cfRing(p.percent, CAT_RING[p.category] ?? '#3dbf95', 72));
  row.append(el('p', 'min-w-0 font-display text-2xl font-bold leading-tight', p ? p.name : t('js.analisis.sum.nothing')));
  const primCard = sumCard('bg-sky-100 tilt-l', t('js.analisis.sum.primary'), pic(`${K}maskot-cewe.webp`, 'sum-pic', 72), row,
    el('p', 'mt-auto pt-3 text-sm font-bold text-soft', p ? t('js.analisis.sum.cf', { p: p.percent.toFixed(0), cat: CATEGORY[p.category] ?? p.category }) : t('js.analisis.sum.norules')));
  fill($('r-cards'), [totalCard, sevCard, primCard]);
}

// ---------------------------------------------------------------- photo + charts (shared highlight / filter state)

const view = { typeOn: {}, zone: null };
function applyFilter() {
  $('r-stage').querySelectorAll('.lesion').forEach((b) => {
    b.hidden = !view.typeOn[b.dataset.type] || (view.zone !== null && b.dataset.zone !== view.zone);
  });
  document.querySelectorAll('#r-by-zone [data-zone]').forEach((z) => {
    const on = z.dataset.zone === view.zone;
    z.classList.toggle('is-sel', on);
    if (z.tagName === 'BUTTON') z.setAttribute('aria-pressed', String(z.dataset.zone === 'all' ? view.zone === null : on));
    else z.setAttribute('aria-pressed', String(on));
  });
}
function highlight(type) {
  $('r-stage').classList.toggle('hl-on', !!type);
  $('r-stage').querySelectorAll('.lesion').forEach((b) => b.classList.toggle('hl', b.dataset.type === type));
  document.querySelectorAll('#r-by-type [data-type]').forEach((s) => s.classList.toggle('is-hl', s.dataset.type === type));
  document.querySelector('#r-by-type .donut')?.classList.toggle('has-hl', !!type);
}

function renderDonut(v) {
  const types = Object.keys(TYPE_COLORS);
  const counts = types.map((k) => v.counts_by_type?.[k] ?? 0);
  const total = counts.reduce((a, b) => a + b, 0);
  const wrap = el('div', 'grid items-center gap-5 sm:grid-cols-[auto_minmax(0,1fr)]');
  const fig = el('div', 'donut-fig');
  const s = svg('svg', { viewBox: '0 0 120 120', class: 'donut', role: 'group', 'aria-label': t('js.analisis.donut', { n: total }) });
  s.append(svg('circle', { cx: 60, cy: 60, r: 44, fill: 'none', stroke: '#fff', 'stroke-width': 20 }));
  let acc = 0;
  types.forEach((k, i) => {
    const n = counts[i];
    if (!n) return;
    const len = (n / total) * 100;
    const c = svg('circle', { cx: 60, cy: 60, r: 44, fill: 'none', stroke: TYPE_COLORS[k], 'stroke-width': 20, pathLength: 100,
      'stroke-dasharray': `${len} ${100 - len}`, 'stroke-dashoffset': -acc, transform: 'rotate(-90 60 60)',
      class: 'slice', tabindex: 0, role: 'button', 'data-type': k, style: `--d:${0.25 + acc / 100}s`,
      'aria-label': t('js.analisis.donut.slice', { name: typeName(k), n, p: Math.round(len) }) });
    c.addEventListener('mouseenter', () => highlight(k));
    c.addEventListener('mouseleave', () => highlight(null));
    c.addEventListener('focus', () => highlight(k));
    c.addEventListener('blur', () => highlight(null));
    pressable(c, () => highlight(k));
    s.append(c);
    acc += len;
  });
  s.append(svg('circle', { cx: 60, cy: 60, r: 54, fill: 'none', stroke: '#2d2a32', 'stroke-width': 2, 'pointer-events': 'none' }),
    svg('circle', { cx: 60, cy: 60, r: 34, fill: '#fff', stroke: '#2d2a32', 'stroke-width': 2, 'pointer-events': 'none' }));
  const mid = el('div', 'donut-mid');
  if (total) mid.append(el('span', 'font-display text-3xl font-bold leading-none tabular-nums', total), el('span', 'text-xs font-bold text-soft', t('js.analisis.donut.unit')));
  else mid.append(pic(`${K}kosong.webp`, 'h-14 w-14 object-contain', 56, `${I}kilau.webp`), el('span', 'text-xs font-bold text-soft', t('js.analisis.donut.zero')));
  fig.append(s, mid);

  const list = el('ul', 'space-y-1.5');
  types.forEach((k, i) => {
    const n = counts[i];
    const li = el('li', `type-row${n ? '' : ' is-zero'}`, null, { 'data-type': k });
    const sw = el('span', 'swatch-dot'); sw.style.background = TYPE_COLORS[k];
    const name = el('span', 'min-w-0 flex-1');
    name.append(el('span', 'block truncate text-sm font-bold', typeName(k)), miniBar(total ? n / total : 0, TYPE_COLORS[k]));
    li.append(typePic(k, 'h-10 w-10 shrink-0 object-contain', 40), name, sw,
      el('span', 'w-14 shrink-0 text-right font-display font-semibold tabular-nums', total ? `${n} · ${Math.round((n / total) * 100)}%` : '0'));
    if (n) {
      li.addEventListener('mouseenter', () => highlight(k));
      li.addEventListener('mouseleave', () => highlight(null));
    }
    list.append(li);
  });
  wrap.append(fig, list);
  fill($('r-by-type'), [wrap]);
}

// Zone hit areas over wajah-zona.webp (720 x 733, front-facing). left_cheek = SUBJECT's left = IMAGE right.
const ZONE_GEO = {
  forehead: { cx: 362, cy: 330, rx: 118, ry: 46 },
  nose: { cx: 360, cy: 476, rx: 38, ry: 66 },
  right_cheek: { cx: 248, cy: 578, rx: 56, ry: 46 },
  left_cheek: { cx: 474, cy: 578, rx: 56, ry: 46 },
  chin: { cx: 362, cy: 631, rx: 56, ry: 28 },
};
function renderZones(v) {
  const counts = v.counts_by_zone ?? {};
  const max = Math.max(1, ...Object.values(counts));
  const map = el('div', 'zone-map');
  const img = el('img', 'zone-img', null, { src: `${K}wajah-zona.webp`, alt: '', width: 720, height: 733, decoding: 'async' });
  const s = svg('svg', { viewBox: '0 0 720 733', class: 'zone-svg', role: 'group', 'aria-label': t('js.analisis.zones') });
  // plain face drawn only when the illustration is missing
  const art = svg('g', { class: 'face-art', 'aria-hidden': 'true' });
  art.append(svg('ellipse', { cx: 362, cy: 470, rx: 215, ry: 240, fill: '#ffe9dc', stroke: '#2d2a32', 'stroke-width': 6 }),
    svg('circle', { cx: 285, cy: 470, r: 22, fill: '#2d2a32' }), svg('circle', { cx: 440, cy: 470, r: 22, fill: '#2d2a32' }));
  s.append(art);
  img.onerror = () => { img.remove(); map.classList.add('no-img'); };
  Object.entries(ZONE_GEO).forEach(([z, g]) => {
    const n = counts[z] ?? 0;
    const k = n / max;
    const grp = svg('g', { class: 'zone', tabindex: 0, role: 'button', 'data-zone': z, 'aria-pressed': 'false',
      'aria-label': t('js.analisis.zones.one', { zone: zoneName(z), n }) });
    grp.append(svg('ellipse', { ...g, class: 'zone-area', fill: n ? `rgb(255 122 92 / ${(0.25 + 0.6 * k).toFixed(2)})` : 'rgb(255 255 255 / .15)' }));
    const bx = g.cx, by = g.cy;
    grp.append(svg('circle', { cx: bx, cy: by, r: 30, class: 'zone-bubble', fill: n ? '#ff9a7a' : '#fff', stroke: '#2d2a32', 'stroke-width': 5 }),
      svg('text', { x: bx, y: by + 12, 'text-anchor': 'middle', class: 'zone-num' }, n));
    pressable(grp, () => { view.zone = view.zone === z ? null : z; applyFilter(); });
    s.append(grp);
  });
  map.append(img, s);

  const chips = el('div', 'mt-4 flex flex-wrap gap-2', null, { role: 'group', 'aria-label': t('js.analisis.zones.filter') });
  const chip = (key, label, n) => {
    const b = el('button', 'zone-chip', null, { type: 'button', 'data-zone': key, 'aria-pressed': 'false' });
    b.append(el('span', '', label));
    if (n !== null) b.append(el('span', 'zone-chip-n', n));
    b.addEventListener('click', () => { view.zone = key === 'all' || view.zone === key ? null : key; applyFilter(); });
    return b;
  };
  chips.append(chip('all', t('js.analisis.zones.all'), null));
  Object.keys(LABELS.zones).forEach((z) => { if (ZONE_GEO[z] || (counts[z] ?? 0) > 0) chips.append(chip(z, zoneName(z), counts[z] ?? 0)); });
  fill($('r-by-zone'), [map, chips, el('p', 'mt-3 text-xs text-soft', t('js.analisis.zones.note'))]);
}

function detailCard(l) {
  const head = el('div', 'flex items-center gap-3');
  const name = el('div', 'min-w-0');
  const tag = el('span', 'inline-flex items-center gap-1.5 rounded-full border-2 border-ink bg-white px-2 py-0.5 text-xs font-bold');
  const dot = el('span', 'swatch-dot'); dot.style.background = TYPE_COLORS[l.type];
  tag.append(dot, t('js.analisis.lesion', { id: l.id }));
  name.append(tag, el('p', 'mt-1 font-display text-xl font-semibold leading-tight', typeName(l.type)),
    el('p', 'text-sm font-bold text-soft', t('js.analisis.lesion.zone', { zone: zoneName(l.zone) })));
  head.append(typePic(l.type, 'detail-pic', 96), name);
  const probs = el('ul', 'mt-4 space-y-2');
  Object.entries(l.type_probs).sort((a, b) => b[1] - a[1]).forEach(([k, p]) => {
    const li = el('li');
    const top = el('div', 'flex justify-between gap-2 text-sm');
    top.append(el('span', k === l.type ? 'font-extrabold' : 'font-semibold text-soft', typeName(k)), el('span', 'font-display font-semibold tabular-nums', pct(p)));
    li.append(top, miniBar(p, TYPE_COLORS[k] ?? '#3dbf95'));
    probs.append(li);
  });
  const conf = el('div', 'mt-4 grid grid-cols-2 gap-2 text-center');
  for (const [k, val] of [[t('js.analisis.lesion.type_conf'), l.type_conf], [t('js.analisis.lesion.det_conf'), l.det_conf]]) {
    const c = el('div', 'rounded-2xl border-2 border-ink bg-white p-2');
    c.append(el('p', 'font-display text-xl font-bold tabular-nums', pct(val)), el('p', 'text-xs font-bold text-soft', k));
    conf.append(c);
  }
  return [head, el('p', 'mt-3 text-xs font-extrabold uppercase tracking-wide text-soft', t('js.analisis.lesion.probs')), probs, conf];
}

function renderOverlay(v, photoUrl) {
  const stage = $('r-stage');
  stage.querySelectorAll('.lesion').forEach((b) => b.remove());
  stage.classList.remove('hl-on');
  const photo = $('r-photo');
  photo.src = photoUrl;
  if (v.image_width && v.image_height) { photo.width = v.image_width; photo.height = v.image_height; }
  const detail = $('r-detail');
  const idle = () => fill(detail, [v.lesions.length ? pic(`${K}maskot-cewe.webp`, 'detail-pic mx-auto', 96) : pic(`${K}kosong.webp`, 'detail-pic mx-auto', 96, `${K}maskot-cewe.webp`),
    el('p', 'mt-2 text-center font-display text-lg font-semibold', t(v.lesions.length ? 'js.analisis.idle.pick' : 'js.analisis.idle.none')),
    el('p', 'text-center text-sm text-soft', t(v.lesions.length ? 'js.analisis.idle.pick_sub' : 'js.analisis.idle.none_sub'))]);
  idle();

  const show = (btn, l) => {
    stage.querySelectorAll('.lesion.active').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    fill(detail, detailCard(l));
    detail.classList.remove('pop'); void detail.offsetWidth; detail.classList.add('pop');
  };
  v.lesions.forEach((l, i) => {
    const [x1, y1, x2, y2] = l.box;
    const b = el('button', 'lesion', null, { type: 'button', 'data-type': l.type, 'data-zone': l.zone, 'aria-label': t('js.analisis.lesion.aria', { id: l.id, type: typeName(l.type), zone: zoneName(l.zone) }) });
    Object.assign(b.style, { left: `${x1 * 100}%`, top: `${y1 * 100}%`, width: `${(x2 - x1) * 100}%`, height: `${(y2 - y1) * 100}%`, borderColor: TYPE_COLORS[l.type] });
    b.style.setProperty('--i', i);  // stagger for the pop-in
    b.title = `${typeName(l.type)} (${pct(l.type_conf)}) · ${zoneName(l.zone)}`;
    b.addEventListener('click', () => show(b, l));
    b.addEventListener('focus', () => show(b, l));
    b.addEventListener('mouseenter', () => { show(b, l); highlight(l.type); });
    b.addEventListener('mouseleave', () => highlight(null));
    stage.append(b);
  });

  view.typeOn = Object.fromEntries(Object.keys(TYPE_COLORS).map((k) => [k, true]));
  view.zone = null;
  fill($('r-legend'), Object.keys(TYPE_COLORS).map((k) => {
    const n = v.counts_by_type?.[k] ?? 0;
    const btn = el('button', 'legend-btn', null, { type: 'button', 'aria-pressed': 'true' });
    const sw = el('span', 'swatch'); sw.style.borderColor = TYPE_COLORS[k];
    btn.append(typePic(k), sw, el('span', 'legend-name', `${typeName(k)} (${n})`));
    btn.addEventListener('click', () => {
      const on = btn.getAttribute('aria-pressed') !== 'true';
      btn.setAttribute('aria-pressed', String(on));
      view.typeOn[k] = on;
      applyFilter();
    });
    return btn;
  }));
}

// ---------------------------------------------------------------- expert system

// Conclusions under this certainty are folded away: "severe 32%" next to "mild 76%" reads as a contradiction.
const STRONG_CF = 50;

function renderExpert(e) {
  const strong = e.conclusions.filter((c) => c.percent >= STRONG_CF);
  const shown = strong.length ? strong : e.conclusions, weak = strong.length ? e.conclusions.filter((c) => c.percent < STRONG_CF) : [];
  const conclCard = (c, i) => {
    const card = el('article', 'concl', null, { style: `--d:${0.15 + i * 0.08}s` });
    const top = el('div', 'flex items-start gap-3');
    const head = el('div', 'min-w-0 flex-1');
    const chips = el('div', 'flex flex-wrap items-center gap-1.5');
    chips.append(el('span', 'rounded-full border-2 border-ink bg-white px-2 py-0.5 font-mono text-xs font-bold', c.code),
      el('span', `rounded-full px-2 py-0.5 text-xs font-extrabold ${CAT_TONE[c.category] ?? 'bg-mint-100 text-mint-700'}`, CATEGORY[c.category] ?? c.category));
    head.append(chips, el('p', 'mt-1 font-display text-lg font-semibold leading-snug', c.name));
    top.append(cfRing(c.percent, CAT_RING[c.category] ?? '#3dbf95', 64), head);
    card.append(top, el('p', 'sr-only', t('js.analisis.cf_sr', { p: c.percent.toFixed(1) })));
    if (c.description) card.append(el('p', 'mt-3 text-sm text-soft', c.description));
    if (c.advice) {
      const adv = el('p', 'mt-3 flex items-start gap-2 rounded-2xl bg-cream px-3 py-2 text-sm font-bold');
      adv.append(ico('kilau', 'ico mt-0.5 shrink-0'), el('span', '', c.advice));
      card.append(adv);
    }
    return card;
  };
  fill($('r-conclusions'), shown.map(conclCard));
  if (!e.conclusions.length) fill($('r-conclusions'), [el('p', 'text-sm text-soft', t('js.analisis.noconcl'))]);
  fill($('r-concl-more'), weak.map(conclCard));
  $('r-concl-more-n').textContent = `(${weak.length})`;
  $('r-concl-more-box').hidden = !weak.length;

  fill($('r-facts'), Object.entries(e.facts).map(([code, cf]) => {
    const tr = el('tr');
    const cell = el('td', 'tabular-nums');
    const w = el('div', 'flex items-center gap-2');
    w.append(el('span', 'w-10', cf.toFixed(2)), miniBar(Math.max(0, Math.min(1, cf)), '#3dbf95'));
    w.lastChild.classList.add('w-16', 'shrink-0');
    cell.append(w);
    tr.append(el('td', 'font-mono font-bold', code), el('td', '', e.fact_names[code] ?? code), cell);
    return tr;
  }));
  fill($('r-rules'), e.fired_rules.map((f) => {
    const tr = el('tr');
    tr.append(el('td', 'font-mono font-bold', f.id), el('td', '', f.description), el('td', 'tabular-nums', f.premise_cf.toFixed(2)),
      el('td', 'tabular-nums', f.rule_cf.toFixed(2)), el('td', 'tabular-nums font-extrabold', f.result_cf.toFixed(3)), el('td', 'text-xs text-soft', f.source));
    return tr;
  }));
  // trace: un-indented lines are steps (big dot), indented lines are their details (small dot)
  fill($('r-trace'), e.trace.map((s) => el('li', /^\s/.test(s) ? 'sub' : '', s.trim())));
  $('r-trace-n').textContent = t('js.analisis.trace_n', { n: e.trace.length });
}

// ---------------------------------------------------------------- recommendation

function ingIcon(name) {
  const n = name.toLowerCase();
  if (/tabir surya|spf|uv|sunscreen/.test(n)) return 'suncare';
  if (/pelembap|ceramide|hyaluron|panthenol|moistur|barrier|glycerin|squalane/.test(n)) return 'moisturizer';
  if (/pembersih|cleanser|sabun|sampo|cuci/.test(n)) return 'cleanser';
  return 'treatment';
}
function ingItem(i, avoid) {
  const li = el('li', `ing lift ${avoid ? 'ing-avoid' : ''}`);
  const head = el('div', 'flex items-center gap-3');
  head.append(el('span', `sec-icon sec-icon-sm ${avoid ? 'bg-bubble-300' : 'bg-mint-300'}`), el('p', 'min-w-0 font-display text-lg font-semibold leading-snug', i.name));
  head.firstChild.append(avoid ? el('span', 'font-bold', '✗') : pic(CAT_PIC(ingIcon(i.name)), '', 28, '✓'));
  li.append(head, el('p', 'mt-2 text-sm', i.reason));
  if (i.caution) {
    const c = el('p', 'mt-3 flex items-start gap-1.5 rounded-xl bg-butter-100 px-2.5 py-1.5 text-sm font-bold text-butter-700');
    c.append(ico('peringatan', 'ico mt-0.5 shrink-0'), el('span', '', i.caution));
    li.append(c);
  }
  // the full citation is long: folded under "Source" so the card reads as advice first
  const src = el('details', 'mt-auto pt-3 text-xs text-soft');
  src.append(el('summary', 'cursor-pointer font-bold hover:text-ink', t('js.analisis.source_h')), el('p', 'mt-1 break-words', i.source));
  li.append(src);
  return li;
}

function renderRecommendation(r) {
  fill($('r-ing'), r.ingredients.length ? r.ingredients.map((i) => ingItem(i, false)) : [el('li', 'text-sm text-soft', t('js.analisis.none'))]);
  fill($('r-avoid'), r.avoid.length ? r.avoid.map((i) => ingItem(i, true))
    : [el('li', 'ing text-sm text-soft', t('js.analisis.noavoid'))]);

  fill($('r-routine'), Object.entries(r.routine).map(([when, steps]) => {
    const night = when === 'malam';
    const box = el('div', `routine ${night ? 'bg-sky-100 tilt-r' : 'bg-butter-100 tilt-l'}`);
    const head = el('div', 'flex items-center gap-3');
    const title = el('div');
    const label = t(`js.analisis.routine.${when}`);
    title.append(el('p', 'font-display text-2xl font-semibold capitalize', label.startsWith('js.') ? when : label),
      el('p', 'text-sm font-bold text-soft', t(night ? 'js.analisis.routine.steps_pm' : 'js.analisis.routine.steps_am', { n: steps.length })));
    head.append(pic(`${K}${night ? 'malam' : 'pagi'}.webp`, 'h-20 w-20 shrink-0 object-contain', 80, `${I}${night ? 'bulan' : 'matahari'}.webp`), title);
    const ol = el('ol', 'steps-list mt-4 space-y-3 text-sm');
    ol.append(...steps.map((s, i) => {
      const li = el('li');
      li.append(el('span', `step-num ${night ? 'bg-sky-300' : 'bg-butter-300'}`, i + 1, { 'aria-hidden': 'true' }), el('span', 'pt-0.5', s));
      return li;
    }));
    box.append(head, ol);
    return box;
  }));

  const cats = Object.entries(r.products).filter(([, items]) => items.length);
  const cards = cats.flatMap(([cat, items]) => items.map((p) => productCard(p, cat)));
  fill($('r-products'), cards.length ? cards : [el('p', 'text-sm text-soft', t('js.analisis.noproducts'))]);
  const chip = (key, label, n, icon) => {
    const b = el('button', 'zone-chip', null, { type: 'button', 'aria-pressed': String(key === 'all'), 'data-cat': key });
    if (icon) b.append(icon);
    b.append(el('span', '', label), el('span', 'zone-chip-n', n));
    b.addEventListener('click', () => {
      $('r-prod-filter').querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      cards.forEach((c) => { c.hidden = key !== 'all' && c.dataset.cat !== key; });
    });
    return b;
  };
  fill($('r-prod-filter'), cats.length > 1 ? [chip('all', t('js.analisis.all'), cards.length, null),
    ...cats.map(([cat, items]) => chip(cat, cat, items.length, pic(CAT_PIC(cat), 'h-7 w-7 object-contain', 28)))] : []);
  fill($('r-notes'), (r.notes ?? []).map((n) => el('li', '', n)));
  $('r-notes').classList.toggle('hidden', !(r.notes ?? []).length);
}

function productCard(p, cat) {
  const c = el('article', 'product lift', null, { 'data-cat': cat });
  const badge = el('span', 'prod-cat');
  badge.append(pic(CAT_PIC(cat), 'h-6 w-6 object-contain', 24, `${I}botol.webp`), cat);
  const img = safeUrl(p.image_url);
  const media = el('div', 'prod-media');
  if (img) {
    const [first, ...rest] = thumbChain(img);
    const photo = el('img', 'h-full w-full object-contain', null, { src: first, alt: `${p.brand} ${p.name}`, loading: 'lazy', referrerpolicy: 'no-referrer', width: 240, height: 144 });
    photo.addEventListener('error', () => { if (rest.length) photo.src = rest.shift(); });
    media.append(photo);
  }
  else media.append(pic(CAT_PIC(cat), 'h-20 w-20 object-contain', 80, `${I}botol.webp`));
  media.append(badge);
  c.append(media, el('p', 'mt-3 text-xs font-extrabold uppercase tracking-wide text-soft', p.brand), el('p', 'font-display text-lg font-semibold leading-snug', p.name));
  const chips = el('div', 'mt-2 flex flex-wrap gap-1');
  chips.append(...p.matched_ingredients.map((m) => el('span', 'rounded-full bg-mint-100 px-2 py-0.5 text-xs font-bold text-mint-700', m)),
    ...(p.flags ?? []).map((f) => el('span', 'rounded-full bg-sky-100 px-2 py-0.5 text-xs font-bold text-sky-700', f)));
  c.append(chips, el('p', 'mt-2 flex-1 text-sm text-soft', p.reason));
  const links = (p.links ?? []).filter((l) => safeUrl(l.url)).slice(0, 6);
  if (links.length) {
    const ul = el('ul', 'mt-3 flex flex-wrap gap-2');
    ul.append(...links.map(linkPill));
    const buy = el('p', 'mt-4 flex items-center text-xs font-extrabold uppercase tracking-wide text-soft');
    buy.append(ico('botol'), t('js.analisis.buy'));
    c.append(buy, ul);
    if (links.some((l) => l.price_idr != null)) c.append(el('p', 'mt-2 text-xs text-soft', t('js.analisis.price_note')));
  } else {
    const href = safeUrl(p.url);
    if (href) c.append(el('a', 'btn btn-secondary mt-4 text-sm', t('js.analisis.view'), { href, target: '_blank', rel: 'noopener noreferrer' }));
  }
  return c;
}

const MARKETPLACE = { shopee: 'Shopee', tokopedia: 'Tokopedia', blibli: 'Blibli', sociolla: 'Sociolla', beautyhaul: 'BeautyHaul', official: t('js.analisis.mp.official'), other: t('js.analisis.mp.other') };
const rupiah = new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 });
const shortDate = (d) => { const dt = new Date(`${d}T00:00:00`); return Number.isNaN(dt.getTime()) ? d : dt.toLocaleDateString(LANG === 'en' ? 'en-GB' : 'id-ID', { day: 'numeric', month: 'short', year: 'numeric' }); };

function linkPill(l) {  // links arrive sorted by the server: verified, trusted badge, cheapest
  const store = [l.store_name, l.store_badge].filter(Boolean).join(' · ');
  const title = [store, t(l.verified ? 'js.analisis.link.ok' : 'js.analisis.link.unverified'), l.checked_at ? t('js.analisis.link.price_at', { d: shortDate(l.checked_at) }) : ''].filter(Boolean).join(' · ');
  const a = el('a', `pill ${l.verified ? '' : 'pill-unverified'}`, null, { href: l.url, target: '_blank', rel: 'noopener noreferrer', title });
  a.append(shopLogo(l.marketplace), el('span', 'font-extrabold', MARKETPLACE[l.marketplace] ?? l.marketplace));
  if (l.price_idr != null) a.append(el('span', 'tabular-nums', rupiah.format(l.price_idr)));
  if (l.store_badge) a.append(el('span', 'pill-badge', l.store_badge));
  a.append(el('span', 'sr-only', t(l.verified ? 'js.analisis.link.ok_sr' : 'js.analisis.link.unverified_sr')), el('span', '', '↗', { 'aria-hidden': 'true' }));
  const li = el('li');
  li.append(a);
  return li;
}

// ---------------------------------------------------------------- celebration

function confetti() {
  if (still) return;
  const box = el('div', 'confetti', null, { 'aria-hidden': 'true' });
  const colors = ['#a8e6cf', '#ffc4ad', '#a8d8ff', '#ffe38a', '#ffb3cb', '#c9f27b'];
  for (let i = 0; i < 40; i++) {
    const s = el('span');
    s.style.cssText = `left:${Math.random() * 100}%;background:${colors[i % colors.length]};--x:${(Math.random() - 0.5) * 160}px;--r:${Math.random() * 720 - 360}deg;animation-delay:${Math.random() * 0.25}s;animation-duration:${1.1 + Math.random() * 0.5}s`;
    box.append(s);
  }
  document.body.append(box);
  setTimeout(() => box.remove(), 1900);
}

// ---------------------------------------------------------------- entry

export function render(data, photoUrl) {
  const { vision: v, expert: e, recommendation: r } = data;

  $('r-fake').classList.toggle('hidden', v.model_info?.mode !== 'fake');
  $('r-refer').classList.toggle('hidden', !e.refer_to_doctor);
  const warns = v.quality_warnings ?? [];
  $('r-warnings').classList.toggle('hidden', !warns.length);
  const wh = el('p', 'flex items-center font-display text-base font-semibold');
  wh.append(ico('kamera'), t('js.analisis.quality'));
  fill($('r-warnings'), [wh, ...warns.map((w) => el('p', '', `• ${w}`))]);

  renderSummary(v, e);
  renderOverlay(v, photoUrl);
  $('r-annotated').src = data.annotated_image.startsWith('data:image/') ? data.annotated_image : '';
  renderDonut(v);
  renderZones(v);
  applyFilter();
  renderExpert(e);
  renderRecommendation(r);

  $('r-disclaimer').textContent = e.disclaimer;
  $('r-model').textContent = Object.entries(v.model_info ?? {}).map(([k, val]) => `${k}: ${val}`).join(' · ') || '-';

  const root = $('result-view');
  reveal(root); countUp(root); tilt(root);
  if (v.severity_label === 'ringan' && !e.refer_to_doctor) setTimeout(confetti, 400);
}
