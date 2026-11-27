// Shared interactions for every page: reveal on scroll, count-up numbers, pointer tilt.
// Everything rests under prefers-reduced-motion. Loaded by base.html.
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

// .reveal elements fade up once when they enter the viewport
const io = 'IntersectionObserver' in window && !still
  ? new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); } }), { threshold: 0.15 })
  : null;
export function reveal(root = document) {
  root.querySelectorAll('.reveal:not(.is-in)').forEach((el) => (io ? io.observe(el) : el.classList.add('is-in')));
}

// [data-count="4745"] counts up once when visible (id-ID number format)
const fmt = new Intl.NumberFormat(document.documentElement.lang === 'en' ? 'en-US' : 'id-ID');
export function countUp(root = document) {
  root.querySelectorAll('[data-count]').forEach((el) => {
    const to = +el.dataset.count, run = () => {
      if (still) { el.textContent = fmt.format(to); return; }
      const t0 = performance.now(), d = 1200;
      const step = (t) => { const k = Math.min(1, (t - t0) / d); el.textContent = fmt.format(Math.round(to * (1 - (1 - k) ** 3))); if (k < 1) requestAnimationFrame(step); };
      requestAnimationFrame(step);
    };
    if (!('IntersectionObserver' in window)) return run();
    const o = new IntersectionObserver(([e]) => { if (e.isIntersecting) { o.disconnect(); run(); } }, { threshold: 0.5 });
    o.observe(el);
  });
}

// [data-tilt] follows the pointer a little (3D tilt, max 8deg); off on touch and reduced motion
export function tilt(root = document) {
  if (still || matchMedia('(hover: none)').matches) return;
  root.querySelectorAll('[data-tilt]').forEach((el) => {
    el.style.transition = 'transform .3s cubic-bezier(.22,1,.36,1)';
    el.addEventListener('pointermove', (e) => {
      const r = el.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
      el.style.transform = `perspective(900px) rotateY(${x * 8}deg) rotateX(${-y * 8}deg)`;
    });
    el.addEventListener('pointerleave', () => { el.style.transform = ''; });
  });
}

reveal(); countUp(); tilt();


// i18n for scripts: window.t('js.key', {n: 3}) -> the page language's string (from base.html's #i18n JSON)
let STR = {};
try { STR = JSON.parse(document.getElementById('i18n')?.textContent || '{}'); } catch { STR = {}; }
export function t(key, vars = {}) {
  const s = STR[key] ?? key;
  return s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m));
}
export const LANG = STR['js.lang'] || document.documentElement.lang || 'id';
window.t = t;

// mobile nav sheet: the menu button opens and closes it; Esc and a link tap close it
const toggle = document.getElementById('nav-toggle'), sheet = document.getElementById('nav-sheet');
if (toggle && sheet) {
  const set = (open) => { sheet.hidden = !open; toggle.setAttribute('aria-expanded', String(open)); toggle.setAttribute('aria-label', open ? t('js.nav.menu_close') : t('js.nav.menu_open')); };
  toggle.addEventListener('click', () => set(sheet.hidden));
  sheet.addEventListener('click', (e) => { if (e.target.closest('a')) set(false); });
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && !sheet.hidden) { set(false); toggle.focus(); } });
}

// Store logo for a product link (marketplace logos belong to their owners; files in /static/img/toko).
const SHOP_LOGO = { tokopedia: 'toko/tokopedia', blibli: 'toko/blibli', sociolla: 'toko/sociolla', beautyhaul: 'toko/beautyhaul',
  official: 'ikon/rumah', other: 'ikon/botol' };
export function shopLogo(marketplace) {
  const img = document.createElement('img');
  Object.assign(img, { src: `/static/img/${SHOP_LOGO[marketplace] || SHOP_LOGO.other}.webp`, alt: '', width: 22, height: 22, className: 'shop-logo', loading: 'lazy' });
  img.onerror = () => img.remove();
  return img;
}

// header shadow once the page has scrolled
const header = document.getElementById('site-header');
if (header) {
  const onScroll = () => header.classList.toggle('is-scrolled', window.scrollY > 8);
  addEventListener('scroll', onScroll, { passive: true }); onScroll();
}

// Product photo URLs to try, smallest first: BeautyHaul serves a 400px thumbnail for most products
// (about a third the bytes of the 800px one); when it is missing the caller falls back to the original.
export function thumbChain(url) {
  if (!url) return [];
  const small = url.includes('beautyhaul.com/') && url.includes('/thumbs/800x800/') ? url.replace('/thumbs/800x800/', '/thumbs/400x400/') : null;
  return small ? [small, url] : [url];
}
