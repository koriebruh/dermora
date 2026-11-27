// Tentang: pipeline stepper (ARIA tabs with arrow keys + prev/next) and decimal count-up ([data-dec]).
// pastel.js handles reveal and tilt; numbers count up here so they follow the page language (0,339 vs 0.339).
import { LANG } from '/static/js/pastel.js';
const LOCALE = LANG === 'en' ? 'en-US' : 'id-ID';
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

const list = document.getElementById('steps');
const tabs = [...list.querySelectorAll('[role="tab"]')];
function select(i, focus = false) {
  i = (i + tabs.length) % tabs.length;
  tabs.forEach((t, k) => {
    const on = k === i;
    t.setAttribute('aria-selected', String(on));
    t.tabIndex = on ? 0 : -1;
    t.classList.toggle('is-done', k < i);
    document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
  });
  list.style.setProperty('--p', i / (tabs.length - 1));
  if (focus) tabs[i].focus();
}
tabs.forEach((t, i) => t.addEventListener('click', () => select(i)));
list.addEventListener('keydown', (e) => {
  const i = tabs.indexOf(document.activeElement);
  const to = { ArrowRight: i + 1, ArrowDown: i + 1, ArrowLeft: i - 1, ArrowUp: i - 1, Home: 0, End: tabs.length - 1 }[e.key];
  if (i < 0 || to === undefined) return;
  e.preventDefault();
  select(to, true);
});
document.querySelectorAll('[data-go]').forEach((b) => b.addEventListener('click', () => {
  select(tabs.findIndex((t) => t.getAttribute('aria-selected') === 'true') + +b.dataset.go, true);
}));

// [data-dec="0.648" data-places="3"] counts up once when visible, in the page language's number format
document.querySelectorAll('[data-dec]').forEach((el) => {
  const to = +el.dataset.dec, places = +el.dataset.places || 0;
  const fmt = (v) => v.toLocaleString(LOCALE, { minimumFractionDigits: places, maximumFractionDigits: places });
  if (still || !('IntersectionObserver' in window)) { el.textContent = fmt(to); return; }
  const o = new IntersectionObserver(([e]) => {
    if (!e.isIntersecting) return;
    o.disconnect();
    const t0 = performance.now(), d = 1200;
    const step = (t) => { const k = Math.min(1, (t - t0) / d); el.textContent = fmt(to * (1 - (1 - k) ** 3)); if (k < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  }, { threshold: 0.5 });
  o.observe(el);
});
