// Records the demo-video clips of the live Dermora app (and smoke-tests every step on production).
//
//   cd scripts/video && node record.js            # all clips
//   node record.js 01_beranda 05_skincare         # selected clips (03_hasil alone runs the analysis off-camera first)
//
// Env: APP_URL (default production), CHROME (browser binary), CAM_Y4M (fake webcam for 04_kamera).
// Output: video/raw/<clip>.mp4 (+ <clip>.json with timeline marks and stills), frames in video/frames/<clip>/ (deleted after encoding).
const path = require('path'), fs = require('fs');
const { chromium } = require(path.resolve(__dirname, '../browser/node_modules/playwright'));
const { sleep, check, step, results, cursorScript, Driver, Recorder, still } = require('./helpers');

const ROOT = path.resolve(__dirname, '../..');
const APP = (process.env.APP_URL || 'https://dermora-rho.vercel.app').replace(/\/$/, '');
const CHROME = process.env.CHROME || `${process.env.HOME}/.cache/ms-playwright/chromium_headless_shell-1254/chrome-headless-shell-linux64/chrome-headless-shell`;
const CAM = process.env.CAM_Y4M || path.join(ROOT, 'video/frames/cam.y4m');
const FACE = path.join(ROOT, 'app/static/img/wajah-ai-1.jpg');
const RAW = path.join(ROOT, 'video/raw'), FRAMES = path.join(ROOT, 'video/frames');
const DESK = { width: 1920, height: 1080 }, PHONE = { width: 430, height: 932 };
const url = (p, lang = 'id') => `${APP}${p}${p.includes('?') ? '&' : '?'}lang=${lang}`;

let browser, shared = {};

async function newPage({ mobile = false } = {}) {
  const ctx = await browser.newContext(mobile
    ? { viewport: PHONE, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: 'id-ID' }
    : { viewport: DESK, deviceScaleFactor: 1, locale: 'id-ID' });
  await ctx.grantPermissions(['camera'], { origin: APP });
  await ctx.addInitScript(cursorScript, mobile);
  const page = await ctx.newPage();
  page.errors = [];
  page.on('pageerror', (e) => page.errors.push(`pageerror: ${e.message}`));
  page.on('console', (m) => { if (m.type() === 'error' && !/^(INFO|WARNING|W\d{4}|I\d{4})/.test(m.text())) page.errors.push(`console: ${m.text().slice(0, 200)}`); });
  page.on('response', (r) => { if (r.status() >= 400) page.errors.push(`HTTP ${r.status()} ${r.url()}`); });
  return { page, drv: new Driver(page, { mobile }) };
}

async function record(name, page, size, body) {
  console.log(`\n=== ${name}`);
  const rec = new Recorder(page, name, { framesRoot: FRAMES, outDir: RAW, ...size });
  await rec.start();
  try { await body(rec); } catch (e) { check(`${name}: script ran to the end`, false, e.message.split('\n')[0]); }
  await sleep(600);
  const info = await rec.stop();
  const ok = check(`${name}: encoded ${info.width}x${info.height} ${info.fps} ${info.duration.toFixed(1)} s`,
    (size.pad ? info.width === 1920 && info.height === 1080 && info.raw.width === size.width : info.width === size.width && info.height === size.height) && info.fps === '60/1');
  info.stills = [0.12, 0.5, 0.88].map((f, i) => {
    const out = path.join(RAW, `${name}_still${i + 1}.png`); still(info.out, (info.duration * f).toFixed(2), out); return out;
  });
  if (page.errors.length) console.log(`  errors on page:\n    ${[...new Set(page.errors)].join('\n    ')}`);
  info.errors = [...new Set(page.errors)];
  fs.writeFileSync(path.join(RAW, `${name}.json`), JSON.stringify(info, null, 2));
  if (ok) fs.rmSync(rec.dir, { recursive: true, force: true });
  return info;
}

// ================================================================ clips
const clips = {
  async '01_beranda'() {
    const { page, drv } = await newPage();
    await drv.go(url('/'));
    await record('01_beranda', page, DESK, async (rec) => {
      rec.mark('Hero: judul, maskot Dr. Lumi + teman'); await sleep(3200);
      rec.mark('Hover tombol "Cek wajah gratis"');
      await drv.hover('main a.btn-primary.btn-lg >> nth=0', 1600);
      await drv.move(1500, 760);
      rec.mark('Pita jenis jerawat'); await drv.scrollBy(330); await sleep(2200);

      rec.mark('Demo interaktif: hasil asli pada wajah AI');
      await drv.scrollToEl('#demo', { offset: 70 }); await sleep(1800);
      const boxes = page.locator('#demo-stage .demo-box');
      check('beranda: demo has 8 lesion boxes', (await boxes.count()) === 8);
      for (const i of [1, 2, 4]) {
        rec.mark(`Klik kotak jerawat #${i + 1}`);
        await drv.click(boxes.nth(i), { hold: 1500 });
        check(`beranda: detail shows lesion ${i + 1}`, (await page.locator('#demo-detail [data-d=name]').innerText()).includes(String(i + 1)));
      }
      rec.mark('Filter chip: pustula');
      await drv.click('[data-filter=pustule]', { hold: 1500 });
      check('beranda: pustule filter leaves 2 boxes', (await page.locator('#demo-stage .demo-box:not([hidden])').count()) === 2);
      rec.mark('Filter chip: papula');
      await drv.click('[data-filter=papule]', { hold: 1300 });
      check('beranda: papule filter leaves 6 boxes', (await page.locator('#demo-stage .demo-box:not([hidden])').count()) === 6);
      await drv.click('[data-filter=all]', { hold: 1000 });

      rec.mark('Cara pakai (4 langkah)'); await drv.scrollToEl('#cara-pakai', { offset: 40 }); await sleep(2600);
      rec.mark('Geng jerawat: kartu bisa dibalik'); await drv.scrollToEl('#jenis', { offset: 40 }); await sleep(1500);
      for (const i of [0, 2]) {
        await drv.click(page.locator('.flip').nth(i), { hold: 1800 });
        check(`beranda: flip card ${i + 1} turned`, (await page.locator('.flip').nth(i).getAttribute('aria-pressed')) === 'true');
      }
      rec.mark('Simulator keparahan Hayashi'); await drv.scrollToEl('#keparahan', { offset: 60 }); await sleep(1500);
      const labels = [];
      for (const v of [3, 14, 35]) {
        await drv.slide('#sev-range', v, 2000); await sleep(1300);
        labels.push(await page.locator('#sev-label').innerText());
        rec.mark(`Slider ${v} jerawat → ${labels.at(-1)}`);
      }
      check('beranda: severity slider ringan→sedang→parah', /grade 0/.test(labels[0]) && /grade 1/.test(labels[1]) && /grade 2/.test(labels[2]), labels.join(' | '));
      rec.mark('Kalkulator Certainty Factor'); await drv.scrollToEl('#keyakinan', { offset: 60 }); await sleep(1500);
      const a = await drv.slide('#cf1', 85, 1800); await sleep(800);
      const b = await drv.slide('#cf2', 70, 1800); await sleep(1600);
      const want = Math.round((a / 100 + (b / 100) * (1 - a / 100)) * 100);
      check('beranda: CF result = CF1 + CF2(1-CF1)', (await page.locator('#cf-out').innerText()) === `${want}%`, `${a}/${b} → ${want}%`);
      rec.mark('Yang kamu dapat'); await drv.scrollToEl('#kenapa', { offset: 40 }); await sleep(2600);
      rec.mark('FAQ'); await drv.scrollToEl('#pertanyaan', { offset: 40 }); await sleep(1200);
      const q2 = page.locator('#pertanyaan details').nth(1);
      await drv.click(q2.locator('summary'), { hold: 2200 });
      check('beranda: FAQ item opens', await q2.evaluate((d) => d.open));
      rec.mark('CTA penutup'); await drv.scrollTo(1e6, 1800); await sleep(800);
      await drv.hover('main a.btn-dark', 2200);
    });
    check('beranda: no page errors', !page.errors.length, page.errors.join(' ; '));
    await page.context().close();
  },

  async '02_analisis_upload'() {
    const { page, drv } = await newPage();
    await drv.go(url('/analisis'));
    shared.page = page; shared.drv = drv;
    await record('02_analisis_upload', page, DESK, async (rec) => {
      rec.mark('Halaman analisis'); await sleep(2200);
      rec.mark('Pilih "Upload foto"');
      await drv.click('#tab-upload', { hold: 900 });
      rec.mark('Pilih foto wajah (wajah buatan AI)');
      const [fc] = await Promise.all([page.waitForEvent('filechooser'), drv.click('#panel-upload label.drop-zone', { hold: 200 })]);
      await fc.setFiles(FACE);
      await step('analisis: "Wajah terdeteksi" after upload', () => page.locator('#preview-note', { hasText: /^Wajah terdeteksi/ }).waitFor({ timeout: 45000 }).then(() => true));
      rec.mark('Wajah terdeteksi (MediaPipe di browser)');
      await drv.point('#preview-wrap'); await drv.move(1300, 700); await sleep(2600);

      rec.mark('Kuesioner'); await drv.scrollToEl('#q-form', { offset: 80 }); await sleep(1500);
      const answers = [['skin_type', 'oily'], ['texture', 'smooth'], ['hydration', 'oily_shiny'], ['sensitive', 'false'],
        ['pain', 'false'], ['itchy', 'false'], ['uniform_small_bumps', 'false'], ['dark_marks', 'true'], ['scars', 'false'],
        ['menstrual_flare', ''], ['duration', '1_6m'], ['pregnant_or_breastfeeding', 'false'], ['avoid_fragrance', 'true'], ['avoid_alcohol', 'false']];
      for (const [q, v] of answers) {
        if (q === 'pain') rec.mark('Gejala: nyeri, gatal, noda gelap, bopeng');
        if (q === 'pregnant_or_breastfeeding') rec.mark('Preferensi: hamil, pewangi, alkohol');
        await drv.click(`fieldset[data-q=${q}] label.choice:has(input[value="${v}"])`, { hold: 260, band: [0.15, 0.8] });
      }
      const count = await page.locator('#q-count').innerText();
      check('analisis: all 14 questions answered', /14\s*\/\s*14|14 dari 14/.test(count), count);
      rec.mark('Centang persetujuan');
      await drv.click('#consent', { hold: 700 });
      check('analisis: consent ticked', await page.locator('#consent').isChecked());
      rec.mark('Klik "Analisis sekarang" → loading');
      const resp = page.waitForResponse((r) => r.url().endsWith('/api/analyze'), { timeout: 120000 });
      await drv.click('#submit', { hold: 0 });
      const t0 = Date.now();
      const r = await resp.catch((e) => ({ status: () => 0, json: async () => ({}), err: e.message }));
      check('analisis: POST /api/analyze OK', r.status() === 200, `HTTP ${r.status()} in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
      shared.body = await r.json().catch(() => ({}));
      await step('analisis: result view shown', () => page.locator('#result-view').waitFor({ state: 'visible', timeout: 30000 }).then(() => true));
      rec.mark('Hasil muncul'); await sleep(2500);
    });
    const v = shared.body.vision || {};
    console.log(`  analysis: ${v.total} lesions, severity ${v.severity_label}, conclusions ${(shared.body.expert?.conclusions || []).map((c) => `${c.code ?? c.id} ${c.cf}`).join(', ')}`);
  },

  async '03_hasil'() {
    if (!shared.page) {  // run the analysis off-camera
      const { page, drv } = await newPage(); shared.page = page; shared.drv = drv;
      await drv.go(url('/analisis'));
      await page.click('#tab-upload'); await page.setInputFiles('#file', FACE);
      await page.locator('#preview-note', { hasText: /^Wajah terdeteksi/ }).waitFor({ timeout: 45000 });
      for (const [q, v] of [['skin_type', 'oily'], ['texture', 'smooth'], ['hydration', 'oily_shiny'], ['sensitive', 'false'], ['pain', 'false'], ['itchy', 'false'], ['uniform_small_bumps', 'false'], ['dark_marks', 'true'], ['scars', 'false'], ['menstrual_flare', ''], ['duration', '1_6m'], ['pregnant_or_breastfeeding', 'false'], ['avoid_fragrance', 'true'], ['avoid_alcohol', 'false']])
        await page.click(`fieldset[data-q=${q}] label.choice:has(input[value="${v}"])`);
      await page.check('#consent');
      await page.click('#submit');
      await page.locator('#result-view').waitFor({ state: 'visible', timeout: 120000 });
    }
    const { page, drv } = shared;
    await drv.scrollToEl('#h-result', { offset: 100, ms: 600 }); await sleep(800);
    await record('03_hasil', page, DESK, async (rec) => {
      rec.mark('Ringkasan hasil: jumlah, keparahan, kesimpulan'); await sleep(1500);
      await drv.scrollToEl('#h-sum', { offset: 90 }); await sleep(2800);
      rec.mark('Peta jerawat'); await drv.scrollToEl('#h-img', { offset: 90 }); await sleep(1500);
      const les = page.locator('#r-stage .lesion');
      const n = await les.count();
      check('hasil: lesion boxes drawn', n > 0, `${n} kotak`);
      for (const i of [0, Math.min(3, n - 1)]) {
        rec.mark(`Klik kotak jerawat #${i + 1} → detail jenis + probabilitas`);
        await drv.click(les.nth(i), { hold: 1900 });
      }
      check('hasil: lesion detail card filled', (await page.locator('#r-detail li').count()) > 0);
      rec.mark('Matikan/nyalakan satu jenis (stiker legenda)');
      const leg = page.locator('#r-legend .legend-btn').filter({ hasText: /\([1-9]/ }).first();
      await drv.click(leg, { hold: 1600 });
      check('hasil: legend toggles a type off', (await leg.getAttribute('aria-pressed')) === 'false');
      await drv.click(leg, { hold: 1000 });
      rec.mark('Jumlah per jenis & per zona'); await drv.scrollToEl('#h-type', { offset: 120 }); await sleep(2800);
      rec.mark('Rekomendasi bahan aktif'); await drv.scrollToEl('#h-rec', { offset: 90 }); await sleep(2000);
      const src = page.locator('#r-ing details').first();
      rec.mark('Buka "Sumber" (sitasi jurnal/AAD)');
      await drv.click(src.locator('summary'), { hold: 2200 });
      check('hasil: ingredient source opens', await src.evaluate((d) => d.open));
      rec.mark('Rutinitas pagi & malam'); await drv.scrollToEl('#r-routine', { offset: 160 }); await sleep(2800);
      rec.mark('Produk yang cocok'); await drv.scrollToEl('#r-prod-filter', { offset: 160 }); await sleep(1200);
      const prods = page.locator('#r-products .product');
      check('hasil: product cards shown', (await prods.count()) > 0, `${await prods.count()} produk`);
      await drv.hover(prods.nth(1), 1800);
      await drv.move(1700, 600); await sleep(600);
      rec.mark('Kenapa begitu? Sistem pakar: kesimpulan + CF'); await drv.scrollToEl('#h-expert', { offset: 90 }); await sleep(3000);
      rec.mark('Buka "Detail teknis"');
      await drv.click('.tech-box > summary', { hold: 1200 });
      check('hasil: technical details open', await page.locator('.tech-box').evaluate((d) => d.open));
      check('hasil: facts, rules, trace listed', (await page.locator('#r-facts tr').count()) > 0 && (await page.locator('#r-rules tr').count()) > 0 && (await page.locator('#r-trace > li').count()) > 0);
      rec.mark('Fakta'); await drv.scrollToEl('#r-facts', { offset: 200 }); await sleep(2000);
      rec.mark('Aturan yang aktif'); await drv.scrollToEl('#r-rules', { offset: 200 }); await sleep(2000);
      rec.mark('Langkah inferensi (forward chaining)'); await drv.scrollToEl('#r-trace', { offset: 220 }); await sleep(1500);
      await drv.scrollBy(500, 1600); await sleep(1500);
    });
    check('analisis+hasil: no page errors', !page.errors.length, page.errors.join(' ; '));
    await page.context().close(); shared = {};
  },

  async '04_kamera'() {
    if (!fs.existsSync(CAM)) { check('kamera: fake webcam file exists', false, CAM); return; }
    const { page, drv } = await newPage();
    await drv.go(url('/analisis'));
    await page.evaluate(() => { window.__chk = new Set(); new MutationObserver(() => document.querySelectorAll('#cam-checks li').forEach((li) => { if (/✓/.test(li.textContent)) window.__chk.add(li.textContent.trim()); })).observe(document.body, { subtree: true, childList: true, characterData: true }); });
    await record('04_kamera', page, DESK, async (rec) => {
      rec.mark('Tab "Scan kamera"'); await sleep(2000);
      rec.mark('Nyalakan kamera');
      await drv.click('#cam-open', { hold: 300 });
      await step('kamera: live video', () => page.locator('#cam-live').waitFor({ state: 'visible', timeout: 15000 }).then(() => true));
      rec.mark('Oval panduan + cek otomatis (wajah mendekat, cek berubah ✓)');
      await drv.scrollToEl('#cam-live', { offset: 170, ms: 900 }); await drv.move(1800, 640);
      await step('kamera: auto-capture → preview', () => page.locator('#cam-live').waitFor({ state: 'hidden', timeout: 45000 }).then(() => true));
      rec.mark('Foto diambil otomatis → pratinjau (BUG: gambar kosong selama deteksi ulang)');
      await step('kamera: preview "Wajah terdeteksi"', () => page.locator('#preview-note', { hasText: /^Wajah terdeteksi/ }).waitFor({ timeout: 45000 }).then(() => true));
      rec.mark('Pratinjau: Wajah terdeteksi');
      await drv.scrollToEl('#preview-wrap', { offset: 200 }); await sleep(3200);
    });
    const seen = await page.evaluate(() => [...window.__chk]).catch(() => []);
    console.log(`  checks seen ✓: ${seen.join(' | ')}`);
    check('kamera: no page errors', !page.errors.length, page.errors.join(' ; '));
    await page.context().close();
  },

  async '05_skincare'() {
    const { page, drv } = await newPage();
    await drv.go(url('/skincare'));
    await record('05_skincare', page, DESK, async (rec) => {
      rec.mark('Hero katalog skincare'); await sleep(3000);
      rec.mark('"Baru mulai skincare?"'); await drv.scrollToEl('#pemula', { offset: 40 }); await sleep(3000);
      await drv.scrollBy(450); await sleep(2000);
      rec.mark('Katalog 2.734 produk'); await drv.scrollToEl('#katalog', { offset: 70 }); await sleep(1500);
      const total = await page.locator('#sc-count').innerText();
      rec.mark('Cari "niacinamide"');
      await drv.click('#sc-q', { hold: 300 }); await drv.type('niacinamide');
      await sleep(1800);
      const after = await page.locator('#sc-count').innerText();
      check('skincare: search narrows the catalogue', after !== total && (await page.locator('#sc-grid [data-card]').count()) > 0, `${total} → ${after}`);
      check('skincare: URL keeps the filter', /q=niacinamide/.test(page.url()));
      const chip = page.locator('button[data-cat]:not([data-cat=""])').nth(1);
      rec.mark(`Kategori: ${(await chip.innerText()).trim()}`);
      await drv.click(chip, { hold: 1800 });
      check('skincare: category chip active', (await chip.getAttribute('aria-pressed')) === 'true', await page.locator('#sc-count').innerText());
      rec.mark('Logo BPOM / Halal di kartu');
      let badge = page.locator('#sc-grid .sc-q').first();
      if (!(await badge.count())) { await drv.click('button[data-cat=""]', { hold: 1200 }); badge = page.locator('#sc-grid .sc-q').first(); }
      check('skincare: a card shows BPOM/Halal badge', (await badge.count()) > 0);
      await drv.hover(badge, 1800);
      const card = page.locator('#sc-grid [data-card]').filter({ has: page.locator('.sc-q') }).first();
      rec.mark('Buka detail produk');
      await drv.click(card.locator('.sc-open'), { hold: 1500 });
      await step('skincare: detail dialog opens', () => page.locator('#sc-dlg[open]').waitFor({ timeout: 10000 }).then(() => true));
      await page.locator('#sc-dlg-body').evaluate((el) => new Promise((r) => { const f = () => el.children.length > 1 ? r() : setTimeout(f, 100); f(); }));
      await drv.move(1250, 620); await sleep(1500);
      const txt = await page.locator('#sc-dlg-body').innerText();
      check('skincare: dialog shows BPOM + halal + ingredients', /BPOM/i.test(txt) && /halal/i.test(txt), txt.slice(0, 80).replace(/\n/g, ' '));
      rec.mark('BPOM + Halal (data resmi), bahan aktif, komposisi');
      for (const y of [380, 820, 'end']) { await drv.scrollInner('#sc-dlg-body', y, 1500); await sleep(1900); }
      rec.mark('Tutup dialog');
      await drv.click('#sc-dlg [data-dlg-close]', { hold: 1200 });
      check('skincare: dialog closes', !(await page.locator('#sc-dlg').evaluate((d) => d.open)));
    });
    check('skincare: no page errors', !page.errors.length, page.errors.join(' ; '));
    await page.context().close();
  },

  async '06_kamus_bahan'() {
    const { page, drv } = await newPage();
    await drv.go(url('/bahan-aktif'));
    await record('06_kamus_bahan', page, DESK, async (rec) => {
      rec.mark('Kamus bahan aktif'); await sleep(3000);
      rec.mark('"Masalahmu apa?"'); await drv.scrollToEl('#masalah', { offset: 60 }); await sleep(1500);
      const chip = page.locator('.pg-chip', { hasText: /komedo/i }).first();
      rec.mark('Pilih masalah: Komedo → bahan yang cocok menyala');
      await drv.click(chip, { hold: 1800 });
      check('bahan: concern chip pressed', (await chip.getAttribute('aria-pressed')) === 'true');
      const hits = await page.locator('#ing-grid .is-match').count();
      check('bahan: matching ingredients highlighted', hits > 0, `${hits} cocok`);
      await drv.scrollToEl('#ing-grid', { offset: 120 }); await sleep(2500);
      await drv.scrollBy(500); await sleep(2000);
      rec.mark('Cari bahan: "retinol"');
      await drv.click('#ing-q', { hold: 300 }); await drv.type('retinol'); await sleep(1800);
      const shown = await page.locator('#ing-grid .pg-ing:not([hidden])').count();
      check('bahan: search filters the list', shown > 0 && shown < 16, `${shown} tampil: ${await page.locator('#ing-count').innerText()}`);
      await drv.scrollToEl('#ing-grid', { offset: 200 }); await sleep(2200);
      await page.locator('#ing-q').focus(); await page.keyboard.press('Control+A'); await page.keyboard.press('Backspace'); await sleep(900);
      check('bahan: clearing search shows all again', (await page.locator('#avoid-grid .pg-ing:not([hidden])').count()) === 6);
      rec.mark('Bahan yang perlu dihindari'); await drv.scrollToEl('#avoid-grid', { offset: 260 }); await sleep(2500);
      await drv.scrollBy(450); await sleep(2200);
    });
    check('bahan: no page errors', !page.errors.length, page.errors.join(' ; '));
    await page.context().close();
  },

  async '07_konsultasi'() {
    const { page, drv } = await newPage();
    await drv.go(url('/konsultasi'));
    const ask = async (rec, q, label) => {
      await drv.click('#c-input', { hold: 300 }); await drv.type(q, [40, 62]); await sleep(500);
      const resp = page.waitForResponse((r) => r.url().endsWith('/api/consult'), { timeout: 90000 });
      const before = await page.locator('.msg--ai').count();
      await drv.click('#c-send', { hold: 0 });
      rec.mark(`${label}: Dr. Lumi sedang mengetik…`);
      const t0 = Date.now();
      const r = await resp.catch((e) => ({ status: () => 0, err: e.message }));
      const secs = ((Date.now() - t0) / 1000).toFixed(1);
      check(`konsultasi: ${label} answered`, r.status() === 200, `HTTP ${r.status()} in ${secs} s${r.err ? ' ' + r.err : ''}`);
      await sleep(400);
      rec.mark(`${label}: jawaban Dr. Lumi (${secs} s)`);
      return page.locator('.msg--ai').nth(before);
    };
    await record('07_konsultasi', page, DESK, async (rec) => {
      rec.mark('Halaman konsultasi Dr. Lumi'); await sleep(3000);
      await drv.hover('.qchip >> nth=0', 1200);
      const a1 = await ask(rec, 'Kulitku berminyak dan sering muncul komedo, skincare apa yang cocok buat pemula?', 'Pertanyaan 1');
      check('konsultasi: answer 1 not empty', (await a1.innerText()).length > 80);
      await drv.point('#c-log', { band: [0, 1] }); await drv.move(1500, 640); await sleep(1500);
      for (let i = 0; i < 6; i++) { await page.locator('#c-log').evaluate((el) => el.scrollHeight); await drv.scrollInner('#c-log', await a1.evaluate((m, i) => m.offsetTop - 20 + i * 300, i), 1400); await sleep(1800); }
      const a2 = await ask(rec, 'Kalau sunscreen yang ringan ada?', 'Pertanyaan 2');
      const links = await a2.locator('a[href^="http"]').count();
      check('konsultasi: follow-up answer has product links', links > 0, `${links} link`);
      await drv.scrollInner('#c-log', await a2.evaluate((m) => m.offsetTop - 20), 1400); await sleep(2200);
      for (let i = 1; i < 5; i++) { await drv.scrollInner('#c-log', await a2.evaluate((m, i) => m.offsetTop - 20 + i * 300, i), 1400); await sleep(1800); }
      const link = a2.locator('a[href^="http"]').first();
      if (await link.count()) { rec.mark('Link produk (toko resmi/marketplace)'); await drv.hover(link, 2000); }
    });
    check('konsultasi: no page errors', !page.errors.length, page.errors.join(' ; '));
    await page.context().close();
  },

  async '08_tentang'() {
    const { page, drv } = await newPage();
    await drv.go(url('/tentang'));
    await record('08_tentang', page, DESK, async (rec) => {
      rec.mark('Tentang Dermora'); await sleep(3000);
      rec.mark('Cara kerja (stepper)'); await drv.scrollToEl('#cara-kerja', { offset: 40 }); await sleep(1800);
      for (const i of [2, 3, 4, 5]) {
        const tab = page.locator(`#tab-${i}`);
        if (!(await tab.count())) break;
        rec.mark(`Langkah ${i}`);
        await drv.click(tab, { hold: 2300 });
        check(`tentang: step ${i} selected`, (await tab.getAttribute('aria-selected')) === 'true' && await page.locator(`#panel-${i}`).isVisible());
      }
      rec.mark('Angka evaluasi (metrik asli)'); await drv.scrollToEl('#angka', { offset: 40 }); await sleep(3500);
      rec.mark('Detektor A vs B vs C'); await drv.scrollToEl('#angka + section', { offset: 40 }); await sleep(3500);
      await drv.scrollBy(450); await sleep(2000);
      rec.mark('Dataset'); await drv.scrollToEl('#data', { offset: 40 }); await sleep(3200);
      rec.mark('Keterbatasan + AI generatif + privasi'); await drv.scrollToEl('#privasi', { offset: 40 }); await sleep(3000);
      await drv.scrollBy(500); await sleep(2800);
    });
    check('tentang: no page errors', !page.errors.length, page.errors.join(' ; '));
    await page.context().close();
  },

  async '09a_bahasa'() {
    const { page, drv } = await newPage();
    await drv.go(url('/'));
    await record('09a_bahasa', page, DESK, async (rec) => {
      rec.mark('Beranda (Bahasa Indonesia)'); await sleep(2200);
      rec.mark('Klik ID/EN');
      await drv.hover('.lang-switch', 900);
      await Promise.all([page.waitForURL(/lang=en/), drv.click('.lang-switch', { hold: 0 })]);
      await drv.settle(500);
      rec.mark('Beranda (English)');
      check('bahasa: page switched to English', (await page.locator('html').getAttribute('lang')) === 'en' && /What you get|Check/i.test(await page.content()));
      await sleep(2500);
      await drv.scrollToEl('#demo', { offset: 70 }); await sleep(2500);
      await drv.scrollTo(0, 1200); await sleep(800);
      rec.mark('Kembali ke ID');
      await Promise.all([page.waitForURL(/lang=id/), drv.click('.lang-switch', { hold: 0 })]);
      await drv.settle(500); await sleep(1800);
      check('bahasa: back to Indonesian', (await page.locator('html').getAttribute('lang')) === 'id');
    });
    await page.context().close();
  },

  async '09b_mobile'() {
    const { page, drv } = await newPage({ mobile: true });
    await drv.go(url('/'));
    const size = { width: PHONE.width, height: PHONE.height, pad: true };
    await record('09b_mobile', page, size, async (rec) => {
      rec.mark('Beranda di HP'); await sleep(2500);
      await drv.scrollBy(600); await sleep(1800);
      await drv.scrollToEl('#demo', { offset: 70 }); await sleep(1800);
      await drv.click('#demo-stage .demo-box >> nth=2', { hold: 1600 });
      await drv.scrollTo(0, 1200); await sleep(600);
      rec.mark('Buka menu (hamburger)');
      await drv.click('#nav-toggle', { hold: 1800 });
      check('mobile: menu sheet opens', await page.locator('#nav-sheet').isVisible());
      rec.mark('Ke katalog skincare');
      await Promise.all([page.waitForURL(/skincare/), drv.click('#nav-sheet a[href="/skincare"]', { hold: 0 })]);
      await drv.settle(700);
      await sleep(1500);
      await drv.scrollToEl('#katalog', { offset: 70 }); await sleep(1800);
      await drv.scrollBy(700); await sleep(1800); await drv.scrollBy(700); await sleep(1800);
      const sw = await page.evaluate(() => document.documentElement.scrollWidth);
      check('mobile: no horizontal scroll', sw <= PHONE.width, `scrollWidth ${sw}`);
    });
    check('mobile: no page errors', !page.errors.length, page.errors.join(' ; '));
    await page.context().close();
  },
};

// fake webcam: the AI sample face glides into the oval, then holds (built before launch; Chrome reads it at startup)
function buildCam() {
  if (fs.existsSync(CAM)) return false;
  fs.mkdirSync(path.dirname(CAM), { recursive: true });
  require('child_process').execFileSync(`${process.env.HOME}/.local/bin/ffmpeg`, ['-v', 'error', '-y', '-loop', '1', '-framerate', '15', '-i', FACE,
    '-filter_complex_script', path.join(__dirname, 'cam_filter.txt'), '-t', '20', '-r', '15', CAM], { stdio: 'inherit' });
  return true;
}

(async () => {
  const want = process.argv.slice(2);
  const names = want.length ? Object.keys(clips).filter((k) => want.some((w) => k.startsWith(w))) : Object.keys(clips);
  const builtCam = names.includes('04_kamera') && buildCam();
  browser = await chromium.launch({
    executablePath: CHROME,
    args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-video-capture=${CAM}`, '--force-color-profile=srgb'],
  });
  try {
    for (const n of names) { try { await clips[n](); } catch (e) { check(`${n}: clip`, false, e.message.split('\n')[0]); } }
  } finally { await browser.close(); if (builtCam) fs.rmSync(CAM, { force: true }); }
  const fails = results.filter((r) => !r.ok);
  console.log(`\n${results.length - fails.length}/${results.length} checks passed`);
  fails.forEach((f) => console.log(`FAIL  ${f.name}  ${f.info}`));
  process.exit(fails.length ? 1 : 0);
})();
