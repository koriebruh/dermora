// Home page interactions: the live demo on a real result, flip cards, the severity simulator and the
// Certainty Factor calculator. Everything works by keyboard and rests under reduced motion (pastel.css).
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
import { t } from './pastel.js';
const COLOR = { blackhead: '#475569', whitehead: '#0ea5e9', papule: '#f97316', pustule: '#eab308', nodule: '#dc2626' };
const TYPE = Object.fromEntries(Object.entries(COLOR).map(([k, color]) => [k, { name: t(`js.home.type.${k}`), color }]));
const ZONE = new Proxy({}, { get: (_, z) => t(`js.home.zone.${z}`) });
const pct = (x) => `${Math.round(x * 100)}%`;

// ---------------------------------------------------------------- live demo (real pipeline output on the AI sample face)
function demo() {
  const stage = $('#demo-stage'), data = JSON.parse($('#demo-data').textContent);
  const detail = $('#demo-detail');
  const show = (l, btn) => {
    $$('.demo-box', stage).forEach((b) => b.classList.toggle('is-on', b === btn));
    const tp = TYPE[l.type];
    detail.querySelector('[data-d=img]').src = `/static/img/konsep/jenis-${l.type}.webp`;
    detail.querySelector('[data-d=name]').textContent = t('js.home.lesion', { id: l.id, type: tp.name });
    detail.querySelector('[data-d=zone]').textContent = t('js.home.zone_line', { zone: ZONE[l.zone], conf: pct(l.det) });
    detail.querySelector('[data-d=probs]').replaceChildren(...Object.entries(l.probs).sort((a, b) => b[1] - a[1]).map(([k, p]) => {
      const row = document.createElement('div'); row.className = 'grid grid-cols-[7.5rem_1fr_2.5rem] items-center gap-2 text-sm';
      row.innerHTML = '<span></span><span class="h-2.5 overflow-hidden rounded-full bg-ink/10"><i class="block h-full rounded-full transition-[width] duration-700"></i></span><b class="text-right tabular-nums"></b>';
      row.children[0].textContent = TYPE[k].name; row.children[2].textContent = pct(p);
      const bar = row.querySelector('i'); bar.style.background = TYPE[k].color; bar.style.width = '0%';
      requestAnimationFrame(() => requestAnimationFrame(() => { bar.style.width = pct(p); }));
      return row;
    }));
    detail.classList.remove('pop'); void detail.offsetWidth; detail.classList.add('pop');
  };
  data.forEach((l, i) => {
    const [x1, y1, x2, y2] = l.box, b = document.createElement('button');
    b.type = 'button'; b.className = 'demo-box'; b.dataset.type = l.type;
    b.setAttribute('aria-label', t('js.home.box_aria', { id: l.id, type: TYPE[l.type].name, zone: ZONE[l.zone] }));
    Object.assign(b.style, { left: `${x1 * 100}%`, top: `${y1 * 100}%`, width: `${(x2 - x1) * 100}%`, height: `${(y2 - y1) * 100}%` });
    b.style.setProperty('--c', TYPE[l.type].color); b.style.setProperty('--i', i);
    b.innerHTML = `<span>${l.id}</span>`;
    b.addEventListener('click', () => show(l, b)); b.addEventListener('mouseenter', () => show(l, b));
    stage.append(b);
  });
  $$('[data-filter]').forEach((chip) => chip.addEventListener('click', () => {
    const t = chip.dataset.filter;
    $$('[data-filter]').forEach((c) => c.setAttribute('aria-pressed', String(c === chip)));
    $$('.demo-box', stage).forEach((b) => { b.hidden = t !== 'all' && b.dataset.type !== t; });
  }));
  show(data[0], $('.demo-box', stage));
}

// ---------------------------------------------------------------- flip cards
function flips() {
  $$('.flip').forEach((card) => card.addEventListener('click', () => {
    const on = card.getAttribute('aria-pressed') !== 'true';
    card.setAttribute('aria-pressed', String(on));
  }));
}

// ---------------------------------------------------------------- severity simulator (Hayashi on a half face)
function severity() {
  const range = $('#sev-range'), out = $('#sev-count');
  const grades = [
    { max: 5, grade: 0, img: 'ringan', bg: 'bg-mint-300' }, { max: 20, grade: 1, img: 'sedang', bg: 'bg-butter-300' },
    { max: 50, grade: 2, img: 'parah', bg: 'bg-peach-300' }, { max: Infinity, grade: 3, img: 'parah', bg: 'bg-bubble-300' },
  ].map((g) => ({ ...g, label: t(`js.home.sev.${g.grade}`), text: t(`js.home.sev_text.${g.grade}`) }));
  const upd = () => {
    const n = +range.value, g = grades.find((x) => n <= x.max);
    out.textContent = n;
    $('#sev-label').textContent = `${g.label} · grade ${g.grade}`;
    $('#sev-text').textContent = g.text;
    const img = $('#sev-img'); if (!img.src.endsWith(`${g.img}.webp`)) { img.src = `/static/img/konsep/${g.img}.webp`; img.classList.remove('pop'); void img.offsetWidth; img.classList.add('pop'); }
    $('#sev-badge').className = `inline-block rounded-full border-2 border-ink px-4 py-1 font-display text-lg font-semibold ${g.bg}`;
    range.style.setProperty('--p', `${(n / +range.max) * 100}%`);
    range.setAttribute('aria-valuetext', t('js.home.sev_valuetext', { n, label: g.label }));
  };
  range.addEventListener('input', upd); upd();
}

// ---------------------------------------------------------------- Certainty Factor calculator
function cf() {
  const a = $('#cf1'), b = $('#cf2'), ring = $('#cf-ring'), C = 2 * Math.PI * 52;
  ring.style.strokeDasharray = `${C}`;
  const upd = () => {
    const x = a.value / 100, y = b.value / 100, z = x + y * (1 - x);
    $('#cf1-out').textContent = x.toFixed(2); $('#cf2-out').textContent = y.toFixed(2);
    $('#cf-formula').textContent = `${x.toFixed(2)} + ${y.toFixed(2)} × (1 − ${x.toFixed(2)}) = ${z.toFixed(2)}`;
    $('#cf-out').textContent = `${Math.round(z * 100)}%`;
    ring.style.strokeDashoffset = `${C * (1 - z)}`;
    [a, b].forEach((r) => r.style.setProperty('--p', `${r.value}%`));
  };
  a.addEventListener('input', upd); b.addEventListener('input', upd); upd();
}

demo(); flips(); severity(); cf();
