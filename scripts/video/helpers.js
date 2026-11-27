// Recording helpers for the demo video: CDP screencast -> JPEG frames with real timestamps -> H.264 MP4,
// a visible fake cursor with eased moves and click ripples, eased page scrolling, slow typing, slider drags,
// and a tiny PASS/FAIL log so every recording run doubles as a production smoke test.
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');

const HOME = process.env.HOME;
const FFMPEG = process.env.FFMPEG || `${HOME}/.local/bin/ffmpeg`;
const FFPROBE = process.env.FFPROBE || `${HOME}/.local/bin/ffprobe`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const ease = (k) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);

// ---------------------------------------------------------------- results log (PASS/FAIL, not aborting)
const results = [];
function check(name, ok, info = '') {
  results.push({ name, ok: !!ok, info: String(info) });
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${info ? `  (${info})` : ''}`);
  return !!ok;
}
async function step(name, fn) {
  try { const r = await fn(); check(name, r !== false); return r; } catch (e) { check(name, false, e.message.split('\n')[0]); return undefined; }
}

// ---------------------------------------------------------------- fake cursor (init script, survives navigation)
// A popover="manual" element sits in the top layer, so it is re-shown after a <dialog>.showModal() to stay above it.
function cursorScript(mobile) {
  if (window.__vcInit) return; window.__vcInit = true;
  const css = `#__vc{all:initial;position:fixed;inset:auto;left:0;top:0;width:0;height:0;margin:0;padding:0;border:0;background:transparent;overflow:visible;pointer-events:none;z-index:2147483647;transform:translate(-200px,-200px);display:block}
#__vc .a{position:absolute;left:-3px;top:-2px;width:26px;height:26px;transition:transform .12s ease;transform-origin:3px 2px;filter:drop-shadow(1px 2px 2px rgba(0,0,0,.28))}
#__vc .t{position:absolute;left:-17px;top:-17px;width:34px;height:34px;border-radius:50%;background:rgba(61,191,149,.45);border:2.5px solid #2d2a32;transition:transform .12s ease}
#__vc.dn .a{transform:scale(.86)} #__vc.dn .t{transform:scale(.8)}
#__vc .r{position:absolute;left:-24px;top:-24px;width:48px;height:48px;border-radius:50%;border:3px solid #3dbf95;box-sizing:border-box;animation:__vr .55s ease-out forwards}
@keyframes __vr{from{transform:scale(.25);opacity:.95}to{transform:scale(1.5);opacity:0}}`;
  const arrow = '<svg class="a" viewBox="0 0 26 26"><path d="M3 2 L3 21 L8.2 16.4 L11.6 24 L15 22.5 L11.7 15.1 L18.6 15.1 Z" fill="#2d2a32" stroke="#ffffff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
  let c, dlgOpen = false;
  const mk = () => {
    if (document.getElementById('__vc') || !document.body) return;
    const st = document.createElement('style'); st.textContent = css; document.head.append(st);
    c = document.createElement('div'); c.id = '__vc'; c.setAttribute('popover', 'manual'); c.setAttribute('aria-hidden', 'true');
    c.innerHTML = mobile ? '<div class="t"></div>' : arrow;
    document.body.append(c); try { c.showPopover(); } catch {}
    const p = window.__vcPos; if (p) c.style.transform = `translate(${p[0]}px,${p[1]}px)`;
  };
  const raise = () => {
    const open = !!document.querySelector('dialog[open]');
    if (open !== dlgOpen) { dlgOpen = open; try { c.hidePopover(); c.showPopover(); } catch {} }
  };
  document.addEventListener('mousemove', (e) => {
    mk(); if (!c) return; raise();
    window.__vcPos = [e.clientX, e.clientY];
    c.style.transform = `translate(${e.clientX}px,${e.clientY}px)`;
  }, true);
  document.addEventListener('mousedown', () => {
    if (!c) return; raise(); c.classList.add('dn');
    const r = document.createElement('div'); r.className = 'r'; c.append(r); setTimeout(() => r.remove(), 650);
  }, true);
  document.addEventListener('mouseup', () => c && c.classList.remove('dn'), true);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mk); else mk();
}

// ---------------------------------------------------------------- page driver
class Driver {
  constructor(page, { mobile = false } = {}) {
    this.page = page; this.mobile = mobile;
    const vp = page.viewportSize(); this.x = vp.width * 0.62; this.y = vp.height * 0.7;
  }
  async go(url) {
    await this.page.goto(url, { waitUntil: 'networkidle', timeout: 60000 }).catch(() => this.page.waitForLoadState('load'));
    await this.settle();
  }
  async settle(ms = 900) {
    await this.page.evaluate(async () => {
      await document.fonts.ready;
      await Promise.all([...document.images].filter((i) => !i.complete && i.loading !== 'lazy').map((i) => new Promise((r) => { i.onload = i.onerror = r; setTimeout(r, 8000); })));
    }).catch(() => {});
    await sleep(ms);
    await this.page.mouse.move(this.x, this.y);  // makes the cursor appear at its last spot after a navigation
  }
  // eased move with a slight arc, ~60 steps/s
  async move(x, y, ms) {
    const x0 = this.x, y0 = this.y, d = Math.hypot(x - x0, y - y0);
    if (d < 1) return;
    ms = ms ?? Math.max(400, Math.min(750, 350 + d * 0.35));
    const n = Math.max(10, Math.round(ms / 16)), t0 = Date.now(), bend = Math.min(60, d * 0.08);
    const nx = -(y - y0) / d, ny = (x - x0) / d;
    for (let i = 1; i <= n; i++) {
      const k = ease(i / n), arc = Math.sin(Math.PI * (i / n)) * bend;
      await this.page.mouse.move(x0 + (x - x0) * k + nx * arc, y0 + (y - y0) * k + ny * arc);
      const wait = t0 + (ms * i) / n - Date.now(); if (wait > 0) await sleep(wait);
    }
    this.x = x; this.y = y;
  }
  // make sure the element is comfortably on screen (eased page scroll), then return its center
  async point(loc, { fx = 0.5, fy = 0.5, band = [0.12, 0.85] } = {}) {
    loc = typeof loc === 'string' ? this.page.locator(loc).first() : loc;
    await loc.waitFor({ state: 'visible', timeout: 20000 });
    let b = await loc.boundingBox();
    const H = this.page.viewportSize().height;
    if (b.y < H * band[0] || b.y + b.height > H * band[1]) {
      await this.scrollBy(b.y + b.height / 2 - H * 0.5);
      b = await loc.boundingBox();
    }
    return [b.x + b.width * fx, b.y + b.height * fy];
  }
  async hover(loc, hold = 1200, opt) { const [x, y] = await this.point(loc, opt); await this.move(x, y); await sleep(hold); }
  async click(loc, { hold = 500, ...opt } = {}) {
    const [x, y] = await this.point(loc, opt);
    await this.move(x, y); await sleep(160);
    await this.page.mouse.down(); await sleep(90); await this.page.mouse.up();
    await sleep(hold);
  }
  async type(text, [lo, hi] = [45, 70]) {
    for (const ch of text) { await this.page.keyboard.type(ch); await sleep(lo + Math.random() * (hi - lo)); }
  }
  // eased window scroll; scroll-behavior forced to auto so the per-frame scrollTo is not re-smoothed
  async scrollTo(y, ms) {
    await this.page.evaluate(([y, ms]) => new Promise((res) => {
      const de = document.documentElement, prev = de.style.scrollBehavior; de.style.scrollBehavior = 'auto';
      const y0 = scrollY; y = Math.max(0, Math.min(de.scrollHeight - innerHeight, y));
      ms = ms ?? Math.max(700, Math.min(2200, Math.abs(y - y0) * 1.15));
      const t0 = performance.now();
      const f = (now) => {
        const k = Math.min(1, (now - t0) / ms), e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
        scrollTo(0, y0 + (y - y0) * e);
        if (k < 1) requestAnimationFrame(f); else { de.style.scrollBehavior = prev; res(); }
      };
      requestAnimationFrame(f);
    }), [y, ms ?? null]);
    await sleep(120);
  }
  async scrollBy(dy, ms) { const y = await this.page.evaluate(() => scrollY); await this.scrollTo(y + dy, ms); }
  async scrollToEl(sel, { offset = 90, ms } = {}) {
    const top = await this.page.locator(sel).first().evaluate((el) => el.getBoundingClientRect().top + scrollY);
    await this.scrollTo(top - offset, ms);
  }
  // eased scroll of an inner scroll container (chat log, dialog body)
  async scrollInner(sel, to, ms = 1400) {
    await this.page.locator(sel).first().evaluate((el, [to, ms]) => new Promise((res) => {
      const y0 = el.scrollTop, y = Math.max(0, Math.min(el.scrollHeight - el.clientHeight, to === 'end' ? 1e9 : to));
      el.style.scrollBehavior = 'auto';
      const t0 = performance.now();
      const f = (now) => {
        const k = Math.min(1, (now - t0) / ms), e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
        el.scrollTop = y0 + (y - y0) * e;
        if (k < 1) requestAnimationFrame(f); else res();
      };
      requestAnimationFrame(f);
    }), [to, ms]);
    await sleep(120);
  }
  // drag a range input's thumb from its current value to `to`, slowly
  async slide(sel, to, ms = 2200) {
    const loc = this.page.locator(sel).first();
    await this.point(loc);
    const { min, max, val } = await loc.evaluate((el) => ({ min: +el.min || 0, max: +el.max || 100, val: +el.value }));
    const b = await loc.boundingBox(), thumb = 26;
    const xOf = (v) => b.x + thumb / 2 + ((v - min) / (max - min)) * (b.width - thumb);
    const y = b.y + b.height / 2;
    await this.move(xOf(val), y); await sleep(200);
    await this.page.mouse.down();
    const n = Math.round(ms / 16), t0 = Date.now(), x0 = xOf(val), x1 = xOf(to);
    for (let i = 1; i <= n; i++) {
      const k = (1 - Math.cos(Math.PI * (i / n))) / 2;
      await this.page.mouse.move(x0 + (x1 - x0) * k, y);
      const wait = t0 + (ms * i) / n - Date.now(); if (wait > 0) await sleep(wait);
    }
    await this.page.mouse.up(); this.x = x1; this.y = y;
    return +(await loc.inputValue());
  }
}

// ---------------------------------------------------------------- screencast recorder
class Recorder {
  constructor(page, name, { framesRoot, outDir, width, height, pad = false }) {
    Object.assign(this, { page, name, width, height, outDir, pad });
    this.dir = path.join(framesRoot, name);
    this.frames = []; this.writes = []; this.marks = [];
  }
  async start() {
    fs.rmSync(this.dir, { recursive: true, force: true }); fs.mkdirSync(this.dir, { recursive: true });
    this.cdp = await this.page.context().newCDPSession(this.page);
    this.cdp.on('Page.screencastFrame', ({ data, metadata, sessionId }) => {
      this.cdp.send('Page.screencastFrameAck', { sessionId }).catch(() => {});
      if (this.stopped) return;
      const f = path.join(this.dir, `f${String(this.frames.length).padStart(6, '0')}.jpg`);
      this.frames.push({ f, ts: metadata.timestamp, wall: Date.now() / 1000 });
      this.writes.push(fs.promises.writeFile(f, Buffer.from(data, 'base64')));
    });
    await this.cdp.send('Page.startScreencast', { format: 'jpeg', quality: 93, maxWidth: this.width, maxHeight: this.height, everyNthFrame: 1 });
    for (let i = 0; i < 100 && !this.frames.length; i++) await sleep(20);
    // nudge a repaint so the first frame arrives even on a static page
    if (!this.frames.length) { await this.page.mouse.move(1, 1); await sleep(300); }
    this.t0 = this.frames[0]?.wall ?? Date.now() / 1000;
  }
  mark(text) { const t = Date.now() / 1000 - this.t0; this.marks.push({ t, text }); console.log(`  [${fmt(t)}] ${text}`); }
  async stop() {
    const tStop = Date.now() / 1000;
    this.stopped = true;
    await this.cdp.send('Page.stopScreencast').catch(() => {});
    await Promise.all(this.writes); await this.cdp.detach().catch(() => {});
    const fr = this.frames;
    if (!fr.length) throw new Error(`${this.name}: no frames captured`);
    const clockSkew = fr[0].wall - fr[0].ts;  // CDP timestamps vs wall clock, logged once
    const lines = [];
    fr.forEach((x, i) => {
      const d = i + 1 < fr.length ? fr[i + 1].ts - x.ts : tStop - x.wall;
      lines.push(`file '${x.f}'`, `duration ${Math.max(0.001, d).toFixed(4)}`);
    });
    lines.push(`file '${fr[fr.length - 1].f}'`);
    const list = path.join(this.dir, 'list.txt'); fs.writeFileSync(list, lines.join('\n') + '\n');
    fs.mkdirSync(this.outDir, { recursive: true });
    const out = path.join(this.outDir, `${this.name}.mp4`);
    const dims = probe(fr[0].f);
    execFileSync(FFMPEG, ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-fps_mode', 'cfr', '-r', '60',
      '-c:v', 'libx264', '-crf', '18', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: 'inherit' });
    if (this.pad) {  // phone clip: native 1:1 pixels centered on the app's cream background, thin ink outline
      const padded = path.join(this.outDir, `${this.name}_1080.mp4`);
      execFileSync(FFMPEG, ['-v', 'error', '-y', '-i', out, '-vf', 'pad=iw+6:ih+6:3:3:color=0x2d2a32,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0xfff8f1',
        '-c:v', 'libx264', '-crf', '18', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-r', '60', '-movflags', '+faststart', padded], { stdio: 'inherit' });
      this.padded = padded;
    }
    const info = probe(this.padded || out);
    if (this.padded) info.raw = { out, ...probe(out) };
    const span = tStop - this.t0;
    const gaps = fr.slice(1).map((x, i) => x.ts - fr[i].ts).sort((a, b) => a - b);
    const q = (p) => ((gaps[Math.floor(p * (gaps.length - 1))] || 0) * 1000).toFixed(0);
    console.log(`  frame gaps ms: p10 ${q(0.1)} p50 ${q(0.5)} p90 ${q(0.9)}`);
    console.log(`  ${this.name}: ${fr.length} frames (${(fr.length / span).toFixed(1)} fps avg), first frame ${dims.width}x${dims.height}, clock skew ${clockSkew.toFixed(3)} s`);
    return { out: this.padded || out, frames: fr.length, firstFrame: dims, ...info, marks: this.marks };
  }
}

function probe(file) {
  const j = JSON.parse(execFileSync(FFPROBE, ['-v', 'error', '-print_format', 'json', '-show_entries', 'stream=width,height,r_frame_rate,nb_frames:format=duration,size', file]).toString());
  const s = j.streams[0];
  return { width: s.width, height: s.height, fps: s.r_frame_rate, duration: +j.format.duration, size: +j.format.size };
}
function still(video, t, out) { execFileSync(FFMPEG, ['-v', 'error', '-y', '-ss', String(t), '-i', video, '-frames:v', '1', out]); }
const fmt = (t) => `${String(Math.floor(t / 60)).padStart(2, '0')}:${(t % 60).toFixed(1).padStart(4, '0')}`;

module.exports = { sleep, check, step, results, cursorScript, Driver, Recorder, probe, still, fmt };
