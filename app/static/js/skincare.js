// Skincare catalogue: filters <-> URL query string, /api/products fetch, card rendering, load more.
// One set of filter controls: a sticky sidebar from 1024px, a bottom sheet below (opened by the "Filter" button).
// Texts come from js.skincare.* in app/locales; numbers and dates follow the page language.
import { t, LANG, shopLogo, thumbChain } from '/static/js/pastel.js';

const IMG = '/static/img/konsep/';
const safeUrl = (u) => (typeof u === 'string' && /^https?:\/\//i.test(u) ? u : null);  // DB links: no javascript:/data:
const PER_PAGE = 24;
const LOCALE = LANG === 'en' ? 'en-US' : 'id-ID';
const CATS = {   // dataset category -> [icon, tile colour]; label = js.skincare.cat.<key>
  Cleanser: ['cleanser', '#e6f4ff'], Treatment: ['treatment', '#ffe8f0'], Moisturizer: ['moisturizer', '#e3f7ee'], Suncare: ['suncare', '#fff7d6'],
};
const catOf = (k) => (CATS[k] ? [t(`js.skincare.cat.${k}`), ...CATS[k]] : [t('js.skincare.cat.other'), 'treatment', '#f1fbd9']);
const SHOPS = {
  tokopedia: ['Tokopedia', '#a8e6cf'], blibli: ['Blibli', '#a8d8ff'], sociolla: ['Sociolla', '#ffb3cb'],
  beautyhaul: ['BeautyHaul', '#ffc4ad'], shopee: ['Shopee', '#ffc4ad'], official: [t('js.skincare.shop_official'), '#ffe38a'], other: [t('js.skincare.shop_other'), '#fff'],
};
const BOOLS = ['no_fragrance', 'no_alcohol', 'official_only'];
const num = new Intl.NumberFormat(LOCALE);
const rp = new Intl.NumberFormat(LOCALE, { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 });

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
// tiny DOM builder: product data only ever goes in via textContent / attributes, never innerHTML
function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'style') el.style.cssText = v;
    else if (k === 'text') el.textContent = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  el.append(...kids.flat().filter((x) => x != null && x !== false));
  return el;
}


const form = $('#sc-bar'), grid = $('#sc-grid'), count = $('#sc-count'), more = $('#sc-load');
const q = $('#sc-q'), sortSel = $('#sc-sort'), sheet = $('#sc-sheet'), openBtn = $('#sc-open'), backdrop = $('#sc-backdrop');
const apply = $('#sc-apply'), chipsRow = $('#sc-chips-row'), chips = $('#sc-chips');
const ingRadios = $$('input[name="ingredient"]');
const ingName = (id) => ingRadios.find((r) => r.value === id)?.nextElementSibling.textContent || id;
const state = { q: '', category: '', ingredient: '', no_fragrance: false, no_alcohol: false, official_only: false, sort: 'relevance' };
let page = 1, total = 0, shown = 0, ctrl = null;

// ---------- state <-> URL <-> controls
function fromURL() {
  const p = new URLSearchParams(location.search);
  state.q = (p.get('q') || '').slice(0, 100);
  state.category = CATS[p.get('category')] ? p.get('category') : '';
  state.ingredient = p.get('ingredient') || '';
  BOOLS.forEach((k) => { state[k] = p.get(k) === '1'; });
  state.sort = p.get('sort') === 'az' ? 'az' : 'relevance';
}
function toURL() {
  const p = new URLSearchParams();
  if (state.q) p.set('q', state.q);
  if (state.category) p.set('category', state.category);
  if (state.ingredient) p.set('ingredient', state.ingredient);
  BOOLS.forEach((k) => state[k] && p.set(k, '1'));
  if (state.sort !== 'relevance') p.set('sort', state.sort);
  const s = p.toString();
  history.replaceState(null, '', s ? `?${s}#katalog` : location.pathname + (location.hash || ''));
  return p;
}
const activeCount = () => [state.category, state.ingredient, ...BOOLS.map((k) => state[k])].filter(Boolean).length;

function chip(label, patch) {
  return h('li', {}, h('button', { type: 'button', class: 'sc-chip', 'aria-label': t('js.skincare.remove', { label }), 'data-patch': JSON.stringify(patch) },
    label, svgX()));
}
function svgX() {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true');
  s.innerHTML = '<path d="M7 7l10 10M17 7L7 17" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>';
  return s;
}

function syncControls() {
  q.value = state.q;
  sortSel.value = state.sort;
  $$('[data-cat]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.cat === state.category)));
  if (state.ingredient && !ingRadios.some((r) => r.value === state.ingredient)) {   // a rule id with no option (e.g. from Bahan Aktif): add one
    const input = h('input', { type: 'radio', name: 'ingredient', value: state.ingredient });
    input.addEventListener('change', () => update({ ingredient: input.value }));
    const name = state.ingredient.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase());
    $('#sc-ing-none').before(h('label', { class: 'sc-opt', 'data-name': name.toLowerCase() }, input, h('span', { text: name })));
    ingRadios.push(input);
  }
  const radio = ingRadios.find((r) => r.value === state.ingredient) || ingRadios[0];
  radio.checked = true;
  BOOLS.forEach((k) => { form.elements[k].checked = state[k]; });
  const n = activeCount(), badge = $('#sc-active');
  badge.textContent = n || '';
  badge.hidden = !n;
  // active filter chips, each removable on its own
  const list = [];
  if (state.q) list.push(chip(t('js.skincare.search_chip', { q: state.q }), { q: '' }));
  if (state.category) list.push(chip(catOf(state.category)[0], { category: '' }));
  if (state.ingredient) list.push(chip(ingName(state.ingredient), { ingredient: '' }));
  BOOLS.forEach((k) => state[k] && list.push(chip(t(`js.skincare.${k}`), { [k]: false })));
  chips.replaceChildren(...list);
  chipsRow.hidden = !list.length;
}

// ---------- rendering
function skeletons(n = 8) {
  grid.setAttribute('aria-busy', 'true');
  grid.replaceChildren(...Array.from({ length: n }, () => h('div', { class: 'card-ink sc-card sc-skel', 'aria-hidden': 'true' },
    h('div', { class: 'sc-tile' }),
    h('div', { class: 'grid gap-2 p-4' }, h('div', { class: 'sc-bone w-1/3' }), h('div', { class: 'sc-bone w-5/6' }), h('div', { class: 'sc-bone w-2/3' }),
      h('div', { class: 'sc-bone mt-3 !h-9 w-full !rounded-2xl' })))));
}

function productImage(p, cat) {
  const chain = [...thumbChain(p.image_url), `${IMG}produk-kosong.webp`, `${IMG}kat-${cat[1]}.webp`];
  let i = 0;
  const img = h('img', { src: chain[0], alt: `${p.brand} ${p.name}`, loading: 'lazy', decoding: 'async', width: 240, height: 240,
    referrerpolicy: 'no-referrer', class: p.image_url ? null : 'is-fallback' });
  img.addEventListener('error', () => {
    if (++i >= chain.length) return;
    if (!chain[i].startsWith(IMG)) { img.src = chain[i]; return; }  // the full-size photo, not a fallback yet
    img.classList.add('is-fallback');
    img.src = chain[i];
  });
  return img;
}

function linkPill(l, p) {
  const [shop, colour] = SHOPS[l.marketplace] || SHOPS.other;
  const sub = ['tokopedia', 'blibli', 'shopee'].includes(l.marketplace) ? l.store_name : (l.store_badge === 'Official site' ? t('js.badge.official_site') : (l.store_badge || ''));
  const checked = l.checked_at ? t('js.skincare.checked', { date: new Date(l.checked_at).toLocaleDateString(LOCALE, { day: 'numeric', month: 'short', year: 'numeric' }) }) : '';
  return h('a', { href: l.url, target: '_blank', rel: 'noopener noreferrer', class: 'sc-pill', style: `--c:${colour}`,
    'aria-label': `${t('js.skincare.buy', { name: p.name, shop })}${sub ? ` (${sub})` : ''}${l.price_idr ? `, ${t('js.skincare.about', { price: rp.format(l.price_idr) })}` : ''} ${t('js.skincare.new_tab')}`,
    title: l.price_idr ? t('js.skincare.price_title', { checked }) : null },
  shopLogo(l.marketplace),
  h('span', { class: 'min-w-0' }, h('span', { text: `${shop}${l.verified ? ' ✓' : ''}` }), sub ? h('small', { text: sub }) : null),
  l.price_idr ? h('span', { class: 'sc-price', text: rp.format(l.price_idr) }) : h('span', { class: 'ml-auto', 'aria-hidden': 'true', text: '↗' }));
}

// BPOM / halal marks: only when scripts/match_bpom.py found a confident match (never guessed)
function qualityBadges(q) {
  if (!q || (!q.bpom && !q.halal)) return null;
  // the official BPOM / Halal Indonesia marks (public-domain files in /static/img/mutu), shown only for a real match
  const badge = (logo, full) => h('span', { class: 'sc-q', title: full },
    h('img', { src: `/static/img/mutu/${logo}.webp`, alt: '', width: 30, height: 30 }), h('span', { class: 'sr-only', text: full }));
  return h('span', { class: 'sc-quals' },
    q.bpom ? badge('bpom', t('js.skincare.bpom_badge_title', { n: q.bpom.number })) : null,
    q.halal ? badge('halal', t('js.skincare.halal_badge_title')) : null);
}

function card(p, i) {
  const cat = catOf(p.category);
  const official = p.links.some((l) => l.verified && (l.marketplace === 'tokopedia' || l.marketplace === 'blibli'));
  const chips = p.matched_ingredients.slice(0, 3);
  const extra = p.matched_ingredients.length - chips.length;
  const links = p.links.filter((l) => safeUrl(l.url)).slice(0, 3);
  return h('article', { class: 'card-ink sc-card sc-in', style: `--i:${i % PER_PAGE}`, 'data-card': p.product_id },
    h('div', { class: 'sc-tile', style: `--tile:${cat[2]}` },
      productImage(p, cat),
      h('span', { class: 'sc-badge sc-badge--cat' }, h('img', { src: `${IMG}kat-${cat[1]}.webp`, alt: '', width: 16, height: 16 }), cat[0]),
      official ? h('span', { class: 'sc-badge sc-badge--ok', text: `✓ ${t('js.skincare.official')}` }) : null,
      qualityBadges(p.quality)),
    h('div', { class: 'min-w-0 px-4 pt-4' },
      h('p', { class: 'truncate text-xs font-extrabold uppercase tracking-wider text-soft', text: p.brand }),
      // the title is the keyboard way into the detail dialog; a click anywhere else on the card (not a shop link) works too
      h('h3', { class: 'sc-clamp mt-0.5 font-display text-lg font-semibold leading-snug', title: p.name },
        h('button', { type: 'button', class: 'sc-open', 'data-detail': p.product_id, 'aria-haspopup': 'dialog',
          'aria-label': t('js.skincare.detail', { name: p.name }), text: p.name })),
      chips.length ? h('ul', { class: 'mt-2 flex flex-wrap gap-1', 'aria-label': t('js.skincare.ings') },
        chips.map((c) => h('li', { class: 'sc-ing', text: c })), extra > 0 ? h('li', { class: 'sc-ing !bg-white', text: `+${extra}` }) : null) : null),
    h('div', { class: 'sc-links' },
      links.length ? links.map((l) => linkPill(l, p)) : h('p', { class: 'text-sm text-soft', text: t('js.skincare.no_links') })));
}


function setCounts(d) {
  const cats = d.facets.categories;
  $$('[data-n]').forEach((el) => {
    el.textContent = num.format(el.dataset.n ? (cats[el.dataset.n] ?? 0) : Object.values(cats).reduce((a, b) => a + b, 0));
  });
  for (const el of $$('[data-ing-n]')) {
    const n = d.facets.ingredients[el.dataset.ingN] ?? 0, input = el.parentElement.querySelector('input');
    el.textContent = num.format(n);
    // an ingredient with no product in the current results is hidden, not left greyed out
    el.parentElement.hidden = n === 0 && input.value !== state.ingredient;
  }
}

function render(d, append) {
  total = d.total;
  setCounts(d);
  const cards = d.items.map((p, i) => card(p, i));
  if (append) grid.append(...cards); else grid.replaceChildren(...cards);
  shown = append ? shown + cards.length : cards.length;
  grid.setAttribute('aria-busy', 'false');

  const filtered = activeCount() || state.q;
  count.textContent = total
    ? t(filtered ? 'js.skincare.count_match' : 'js.skincare.count', { n: num.format(total) }) + (shown < total ? t('js.skincare.count_shown', { shown: num.format(shown) }) : '')
    : t('js.skincare.count_none');
  apply.textContent = total ? t('js.skincare.apply', { n: num.format(total) }) : t('js.skincare.apply_none');
  $('#sc-empty').hidden = total > 0;
  $('#sc-error').hidden = true;
  const left = total - shown;
  more.hidden = left <= 0;
  more.disabled = false;
  more.textContent = t('js.skincare.more', { n: num.format(Math.min(left, PER_PAGE)), left: num.format(left) });
}

async function load(append = false) {
  ctrl?.abort();
  ctrl = new AbortController();
  const next = append ? page + 1 : 1;
  const p = toURL();
  if (append) { more.disabled = true; more.textContent = t('js.skincare.loading_more'); } else {
    skeletons();
    more.hidden = true;
    $('#sc-empty').hidden = true;
    $('#sc-error').hidden = true;
    count.textContent = t('js.skincare.loading');
  }
  p.set('page', next);
  p.set('per_page', PER_PAGE);
  p.set('lang', LANG);
  try {
    const r = await fetch(`/api/products?${p}`, { signal: ctrl.signal, headers: { Accept: 'application/json' } });
    if (r.status === 422 && (state.ingredient || state.category)) {   // stale or hand-edited link: drop the bad filter
      state.ingredient = ''; state.category = '';
      syncControls();
      return load();
    }
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const d = await r.json();
    page = next;
    render(d, append);
  } catch (e) {
    if (e.name === 'AbortError') return;
    grid.setAttribute('aria-busy', 'false');
    if (append) { more.disabled = false; more.textContent = t('js.skincare.more_error'); return; }
    grid.replaceChildren();
    count.textContent = t('js.skincare.count_error');
    $('#sc-error').hidden = false;
  }
}

function update(patch) {
  Object.assign(state, patch);
  syncControls();
  load();
}

// ---------- mobile bottom sheet (below 1024px the sidebar is a dialog)
const mobile = matchMedia('(max-width: 1023px)');
function setSheet(open) {
  if (open && !mobile.matches) return;
  sheet.classList.toggle('is-open', open);
  backdrop.hidden = !open;
  openBtn.setAttribute('aria-expanded', String(open));
  document.documentElement.style.overflow = open ? 'hidden' : '';
  if (open) {
    sheet.setAttribute('role', 'dialog');
    sheet.setAttribute('aria-modal', 'true');
    sheet.querySelector('[data-close]').focus();
  } else if (sheet.hasAttribute('role')) {
    sheet.removeAttribute('role');
    sheet.removeAttribute('aria-modal');
    openBtn.focus({ preventScroll: true });
  }
}
openBtn.addEventListener('click', () => setSheet(true));
backdrop.addEventListener('click', () => setSheet(false));
$$('[data-close]', sheet).forEach((b) => b.addEventListener('click', () => setSheet(false)));
addEventListener('keydown', (e) => { if (e.key === 'Escape' && sheet.classList.contains('is-open')) setSheet(false); });
mobile.addEventListener('change', () => setSheet(false));

// ---------- product detail dialog (<dialog>: native focus trap, Esc closes; all data via textContent)
const dlg = $('#sc-dlg'), dlgBody = $('#sc-dlg-body');
let opener = null, dctrl = null;
const fmtDate = (iso) => new Date(`${iso}T00:00:00`).toLocaleDateString(LOCALE, { day: 'numeric', month: 'long', year: 'numeric' });
const ext = (href, label) => safeUrl(href) && h('a', { href, target: '_blank', rel: 'noopener noreferrer', class: 'sc-ext' }, label,
  h('span', { 'aria-hidden': 'true', text: ' ↗' }), h('span', { class: 'sr-only', text: ` ${t('js.skincare.new_tab')}` }));
const sec = (title, ...kids) => h('section', { class: 'sc-dsec' }, h('h3', { class: 'sc-dh', text: title }), ...kids);

function markRow(ok, title, lines, link, logo) {
  // a verified mark shows the official logo; an unverified one only a neutral "?" (never the official logo)
  const icon = ok ? h('span', { class: 'sc-mark-logo', 'aria-hidden': 'true' }, h('img', { src: `/static/img/mutu/${logo}.webp`, alt: '', width: 40, height: 40 }))
    : h('span', { class: 'sc-mark-ico', 'aria-hidden': 'true', text: '?' });
  return h('div', { class: `sc-mark ${ok ? 'is-ok' : 'is-none'}` }, icon,
    h('div', { class: 'min-w-0' }, h('p', { class: 'sc-mark-t', text: title }),
      lines.filter(Boolean).map((l) => h('p', { class: 'sc-mark-l', text: l })), link));
}

function detailView(d) {
  const cat = catOf(d.category), q = d.quality, b = q.bpom, hl = q.halal;
  const dlinks = d.links.filter((l) => safeUrl(l.url));
  const bpomLines = b ? [t('js.skincare.d_bpom_no', { n: b.number }), t('js.skincare.d_reg_name', { name: b.name }),
    b.registrant && t('js.skincare.d_registrant', { name: b.registrant }),
    b.valid_until && t(b.renewal ? 'js.skincare.d_renewal' : 'js.skincare.d_valid', { date: fmtDate(b.valid_until) })] : [t('js.skincare.d_bpom_none_p')];
  const halalLines = hl ? [t('js.skincare.d_cert', { cert: hl.cert }), t('js.skincare.d_reg_name', { name: hl.name }),
    hl.issued && t('js.skincare.d_issued', { date: fmtDate(hl.issued) })] : [t('js.skincare.d_halal_none_p')];
  const cautionLabel = { pregnancy: 'js.skincare.d_preg', fragrance: 'js.skincare.d_frag', alcohol: 'js.skincare.d_alc' };
  const good = [d.flags.fragrance_free && t('js.skincare.d_frag_free'), d.flags.alcohol_free && t('js.skincare.d_alc_free')].filter(Boolean);
  return [
    h('div', { class: 'sc-dtop' },
      h('div', { class: 'sc-tile sc-dtile', style: `--tile:${cat[2]}` }, productImage(d, cat)),
      h('div', { class: 'min-w-0' },
        h('span', { class: 'sc-dcat' }, h('img', { src: `${IMG}kat-${cat[1]}.webp`, alt: '', width: 18, height: 18 }), cat[0]),
        h('p', { class: 'sc-dbrand', text: d.brand }),
        h('h2', { id: 'sc-dlg-title', class: 'sc-dtitle', text: d.name }),
        q.official_store ? h('p', { class: 'sc-dofficial', text: `✓ ${t('js.skincare.d_official')}` }) : null)),
    sec(t('js.skincare.d_quality'),
      markRow(!!b, t(b ? 'js.skincare.d_bpom_ok' : 'js.skincare.d_bpom_none'), bpomLines,
        ext(d.check_links.bpom, t(b ? 'js.skincare.d_bpom_view' : 'js.skincare.d_bpom_check')), 'bpom'),
      markRow(!!hl, t(hl ? 'js.skincare.d_halal_ok' : 'js.skincare.d_halal_none'), halalLines,
        ext(d.check_links.halal, t(hl ? 'js.skincare.d_halal_view' : 'js.skincare.d_halal_check')), 'halal'),
      h('p', { class: 'sc-dnote', text: t(b || hl ? 'js.skincare.d_auto_note' : 'js.skincare.d_none_note') })),
    sec(t('js.skincare.d_actives'),
      d.actives.length ? h('ul', { class: 'sc-dlist' }, d.actives.map((a) => h('li', {}, h('span', { class: 'sc-ing', text: a.name }), h('span', { text: a.reason }))))
        : h('p', { class: 'sc-dnote', text: t('js.skincare.d_actives_none') })),
    sec(t('js.skincare.d_cautions'),
      good.length ? h('ul', { class: 'sc-dgood', 'aria-label': t('js.skincare.d_good') }, good.map((g) => h('li', { class: 'sc-ing sc-ing--ok', text: `✓ ${g}` }))) : null,
      d.cautions.length ? h('ul', { class: 'sc-dlist sc-dlist--warn' }, d.cautions.map((c) => h('li', {},
        h('b', { text: `${t(cautionLabel[c.kind] || 'js.skincare.d_frag')} · ${c.name}` }), h('span', { text: c.text }))))
        : h('p', { class: 'sc-dnote', text: t('js.skincare.d_no_cautions') })),
    sec(t('js.skincare.d_inci_h'),
      h('details', { class: 'sc-inci' }, h('summary', { text: t('js.skincare.d_inci') }),
        h('p', { class: 'sc-dnote', text: t('js.skincare.d_inci_note') }),
        h('p', { class: 'sc-inci-list', text: d.ingredients.join(', ') }))),
    sec(t('js.skincare.d_shops'),
      dlinks.length ? h('div', { class: 'sc-dlinks' }, dlinks.map((l) => linkPill(l, d))) : h('p', { class: 'sc-dnote', text: t('js.skincare.no_links') })),
  ];
}

async function openDetail(id, from) {
  opener = from;
  dctrl?.abort();
  dctrl = new AbortController();
  dlgBody.replaceChildren(h('h2', { id: 'sc-dlg-title', class: 'sr-only', text: t('js.skincare.d_loading') }),
    h('p', { class: 'sc-state text-soft', role: 'status', text: t('js.skincare.d_loading') }));
  if (!dlg.open) { dlg.showModal(); document.documentElement.style.overflow = 'hidden'; }
  dlgBody.scrollTop = 0;
  try {
    const r = await fetch(`/api/products/${encodeURIComponent(id)}?lang=${LANG}`, { signal: dctrl.signal, headers: { Accept: 'application/json' } });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    dlgBody.replaceChildren(...detailView(await r.json()));
  } catch (e) {
    if (e.name === 'AbortError') return;
    const retry = h('button', { type: 'button', class: 'btn btn-primary mt-4', text: t('js.skincare.retry') });
    retry.addEventListener('click', () => openDetail(id, from));
    dlgBody.replaceChildren(h('h2', { id: 'sc-dlg-title', class: 'sr-only', text: t('js.skincare.d_error') }),
      h('div', { class: 'sc-state', role: 'alert' }, h('p', { class: 'font-bold', text: t('js.skincare.d_error') }), retry));
  }
}
dlg.addEventListener('close', () => {
  dctrl?.abort();
  document.documentElement.style.overflow = '';
  if (opener?.isConnected) opener.focus({ preventScroll: true });
});
// a click on the backdrop lands on the <dialog> itself (its inner box fills it); the X carries data-dlg-close
dlg.addEventListener('click', (e) => { if (e.target === dlg || e.target.closest('[data-dlg-close]')) dlg.close(); });
grid.addEventListener('click', (e) => {
  const c = e.target.closest('[data-card]');
  if (!c || e.target.closest('a')) return;                   // shop links stay plain links
  openDetail(c.dataset.card, c.querySelector('[data-detail]'));
});

// ---------- events
let timer;
q.addEventListener('input', () => {
  clearTimeout(timer);
  timer = setTimeout(() => update({ q: q.value.trim() }), 300);
});
form.addEventListener('submit', (e) => { e.preventDefault(); clearTimeout(timer); update({ q: q.value.trim() }); });
$$('[data-cat]').forEach((b) => b.addEventListener('click', () => update({ category: b.dataset.cat })));
ingRadios.forEach((r) => r.addEventListener('change', () => update({ ingredient: r.value })));
BOOLS.forEach((k) => form.elements[k].addEventListener('change', (e) => update({ [k]: e.target.checked })));
sortSel.addEventListener('change', () => update({ sort: sortSel.value }));
const clearAll = () => update({ q: '', category: '', ingredient: '', no_fragrance: false, no_alcohol: false, official_only: false });
$$('[data-reset]').forEach((b) => b.addEventListener('click', clearAll));
chips.addEventListener('click', (e) => { const b = e.target.closest('[data-patch]'); if (b) update(JSON.parse(b.dataset.patch)); });
$('#sc-retry').addEventListener('click', () => load());
more.addEventListener('click', () => load(true));
// ingredient search inside the filter panel
$('#sc-ing-q').addEventListener('input', (e) => {
  const term = e.target.value.trim().toLowerCase();
  let any = false;
  for (const l of $$('#sc-ings .sc-opt[data-name]')) { l.hidden = !!term && !l.dataset.name.includes(term); any ||= !l.hidden; }
  $('#sc-ing-none').hidden = any;
});
$$('[data-pick]').forEach((b) => b.addEventListener('click', () => {
  update({ ingredient: b.dataset.pick });
  $('#katalog').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
}));
window.addEventListener('popstate', () => { fromURL(); syncControls(); load(); });

fromURL();
syncControls();
load();
