// Kamus Bahan Aktif: concern filter (driven by the recommender rules embedded in the page) + search.
// Cards are server-rendered; this only highlights, reorders, hides and explains. Texts: js.bahan.* in app/locales.
import { t, LANG } from '/static/js/pastel.js';

const rules = Object.fromEntries(JSON.parse(document.getElementById('kb-rules').textContent).map((r) => [r.id, r]));
const grid = document.getElementById('ing-grid');
const original = [...grid.children];
const items = [...document.querySelectorAll('[data-ing]')];
const nameOf = (id) => document.getElementById(`h-${id}`)?.textContent.trim() ?? id;
const chips = [...document.querySelectorAll('[data-concern]')];
const q = document.getElementById('ing-q');
const count = document.getElementById('ing-count');
const empty = document.getElementById('ing-empty');
const panel = Object.fromEntries([...document.querySelectorAll('#concern-panel [data-p]')].map((el) => [el.dataset.p, el]));
const DEFAULT = { title: panel.title.textContent, body: panel.body.textContent, pic: panel.pic.src };
const num = (w) => w.toLocaleString(LANG === 'en' ? 'en-US' : 'id-ID', { minimumFractionDigits: 1, maximumFractionDigits: 2 });
let active = null;

function render() {
  const rule = active && rules[active.dataset.concern];
  const good = rule?.recommend ?? {};
  const bad = new Set([...(rule?.avoid ?? []).map((a) => a.id), ...(rule?.remove ?? [])]);

  for (const li of items) {
    const id = li.dataset.ing, w = good[id], isBad = bad.has(id), badge = li.querySelector('[data-badge]');
    li.classList.toggle('is-match', !!rule && w != null && !isBad);
    li.classList.toggle('is-avoid', !!rule && isBad);
    li.classList.toggle('is-dim', !!rule && w == null && !isBad);
    badge.hidden = !rule || (w == null && !isBad);
    badge.textContent = isBad ? t('js.bahan.avoid') : w != null ? t('js.bahan.match', { w: num(w) }) : '';
  }
  // matches first (highest weight first), then avoid, then the rest; DOM order so tab order follows what you see
  const rank = (li) => (bad.has(li.dataset.ing) ? 1 : good[li.dataset.ing] != null ? -good[li.dataset.ing] : 2);
  (rule ? [...original].sort((a, b) => rank(a) - rank(b)) : original).forEach((li) => grid.append(li));

  const term = q.value.trim().toLowerCase();
  let shown = 0;
  for (const li of items) {
    li.hidden = !!term && !li.dataset.search.includes(term);
    if (!li.hidden && grid.contains(li)) shown++;
  }
  empty.hidden = shown > 0;
  count.textContent = term ? t('js.bahan.count_q', { n: shown, q: q.value.trim() }) : t('js.bahan.count', { n: shown });

  // explain the selected concern with the rule's own data (weights, avoid list, notes)
  panel.notes.replaceChildren();
  if (!rule) {
    panel.title.textContent = DEFAULT.title; panel.body.textContent = DEFAULT.body; panel.pic.src = DEFAULT.pic;
    return;
  }
  const label = active.dataset.label;
  const goodIds = Object.keys(good).filter((id) => !bad.has(id)).sort((a, b) => good[b] - good[a]);
  panel.title.textContent = label;
  panel.pic.src = '/static/img/konsep/maskot-cewe.webp';
  panel.body.textContent = [
    goodIds.length ? t('js.bahan.suggested', { list: goodIds.map(nameOf).join(', ') }) : t('js.bahan.none'),
    bad.size ? t('js.bahan.avoid_list', { list: [...bad].map(nameOf).join(', ') }) : '',
  ].join(' ');
  for (const n of rule.notes ?? []) {
    const li = document.createElement('li');
    li.className = 'flex items-start gap-2 rounded-2xl border-2 border-ink bg-butter-100 p-3';
    const ico = Object.assign(document.createElement('img'), { src: '/static/img/ikon/kilau.webp', alt: '', width: 20, height: 20, className: 'h-5 w-5 shrink-0' });
    ico.onerror = () => ico.remove();
    li.append(ico, Object.assign(document.createElement('span'), { textContent: n }));
    panel.notes.append(li);
  }
}

for (const chip of chips) {
  chip.addEventListener('click', () => {
    active = active === chip ? null : chip;
    chips.forEach((c) => c.setAttribute('aria-pressed', String(c === active)));
    render();
  });
}
q.addEventListener('input', render);
