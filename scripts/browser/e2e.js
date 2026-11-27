// End-to-end check of the web app in a real browser (headless Chromium), including the camera
// auto-capture via a fake webcam that plays a face video.
//
//   cd scripts/browser && npm i playwright@1.56.1
//   ffmpeg -loop 1 -i face_1280x720.png -t 4 -r 15 -pix_fmt yuv420p face.y4m
//   node e2e.js face.y4m ../../app/static/img/wajah-ai-1.jpg   (a real face photo; web server on http://localhost:8766, real models)
//
// Prints one line per check and exits 1 if any check fails. Screenshots go to results/e2e/.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');

const APP = process.env.APP_URL || 'http://localhost:8766';
const OUT = path.resolve(__dirname, '../../results/e2e');
const [y4m, facePhoto] = process.argv.slice(2).map((p) => path.resolve(p));
const results = [];
const check = (name, ok, info = '') => { results.push({ name, ok: !!ok, info }); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${info ? `  (${info})` : ''}`); };

async function answerAll(page) {
  for (const f of await page.locator('fieldset[data-q]').all()) await f.locator('label:has(input)').first().click();  // inputs are visually hidden inside their label
}
async function text(page, sel) { return (await page.locator(sel).innerText()).trim(); }

async function submitAndWait(page) {
  const resp = page.waitForResponse((r) => r.url().endsWith('/api/analyze'), { timeout: 120000 });
  await page.click('#submit');
  const r = await resp;
  const body = await r.json();
  await page.locator('#result-view').waitFor({ state: 'visible', timeout: 30000 });
  return { status: r.status(), body };
}

async function checkResult(page, body, label) {
  const v = body.vision, e = body.expert, rec = body.recommendation;
  check(`${label}: annotated image shown`, (await page.locator('#r-annotated').getAttribute('src'))?.startsWith('data:image/jpeg'));
  check(`${label}: summary cards`, (await page.locator('#r-cards > *').count()) >= 3);
  check(`${label}: count per type + zone`, (await page.locator('#r-by-type > *').count()) > 0 && (await page.locator('#r-by-zone > *').count()) > 0);
  check(`${label}: conclusions with CF`, e.conclusions.length > 0 && /%/.test(await text(page, '#r-conclusions')));
  check(`${label}: active rules + inference steps`, e.fired_rules.length > 0 && (await page.locator('#r-rules > *').count()) > 0 && (await page.locator('#r-trace > *').count()) > 0);
  check(`${label}: facts listed`, (await page.locator('#r-facts > *').count()) > 0);
  check(`${label}: ingredients + routine`, rec.ingredients.length > 0 && (await page.locator('#r-ing > *').count()) > 0 && (await page.locator('#r-routine > *').count()) > 0);
  const nProducts = Object.values(rec.products).flat().length;
  check(`${label}: products shown`, nProducts > 0 && (await page.locator('#r-products a[href^="http"]').count()) > 0, `${nProducts} produk`);
  const shops = await page.locator('#r-products a[href*="tokopedia.com"], #r-products a[href*="blibli.com"]').count();
  console.log(`  ${label}: ${shops} link Tokopedia/Blibli di halaman`);
  check(`${label}: disclaimer`, /bukan diagnosis/i.test(await text(page, '#r-disclaimer')));
  check(`${label}: model info`, /results\//i.test(await text(page, '#r-model')));
  return { total: v.total, severity: v.severity_label, info: v.model_info, shops };
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch({
    executablePath: process.env.CHROME || undefined,
    args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-video-capture=${y4m}`],
  });
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, acceptDownloads: true });
  await ctx.grantPermissions(['camera'], { origin: APP });
  const page = await ctx.newPage();
  const consoleErrors = [];
  // MediaPipe's wasm prints its INFO/W logs through console.error; those are not errors.
  page.on('console', (m) => { if (m.type() === 'error' && !/^(INFO|WARNING|W\d{4}|I\d{4})/.test(m.text())) consoleErrors.push(m.text()); });
  page.on('pageerror', (e) => consoleErrors.push(String(e)));

  // ---- home
  await page.goto(APP + '/');
  const home = await page.content();
  check('home: loads with how-to + disclaimer', /Cara pakai/.test(home) && /bukan diagnosis medis/i.test(home));
  await page.screenshot({ path: `${OUT}/01_home.png`, fullPage: true });
  await page.locator('a[href="/analisis"]').first().click();
  await page.waitForURL('**/analisis');
  check('home: link to /analisis works', true);

  // ---- validation before any photo
  await page.click('#submit');
  check('validate: no photo -> message', /foto wajah/i.test(await text(page, '#form-error')));

  // ---- camera scan with auto-capture
  // record in the page whether the hair chip ever turned ✓ (polling innerText from here could miss it)
  await page.evaluate(() => {
    window.__sawHair = false;
    new MutationObserver(() => {
      if ([...document.querySelectorAll('#cam-checks li')].some((li) => li.textContent.startsWith('✓ Dahi terlihat'))) window.__sawHair = true;
    }).observe(document.getElementById('cam-live'), { subtree: true, childList: true, characterData: true });
  });
  await page.click('#cam-open');
  await page.locator('#cam-live').waitFor({ state: 'visible', timeout: 15000 });
  let shot = false;
  const t0 = Date.now();
  while (Date.now() - t0 < 60000 && !(await page.locator('#preview-wrap').isVisible())) {
    if (!shot && Date.now() - t0 > 2500) { shot = true; await page.screenshot({ path: `${OUT}/02_camera_guide.png` }).catch(() => {}); }
    await page.waitForTimeout(150);
  }
  check('camera: "Dahi terlihat" passed on a real mask before capture', await page.evaluate(() => window.__sawHair));  // a real mask said the forehead is clear
  const autoCaptured = await page.locator('#preview-wrap').isVisible();
  check('camera: auto-capture when face fits the oval', autoCaptured, `${((Date.now() - t0) / 1000).toFixed(1)} s`);
  if (!autoCaptured) {
    console.log('  last hint:', await text(page, '#cam-hint'), '|', await page.locator('#cam-checks').innerText());
    await page.click('#cam-shot');
    await page.locator('#preview-wrap').waitFor({ state: 'visible' });
  }
  await page.waitForFunction(() => !/Mendeteksi/.test(document.getElementById('preview-note').textContent), null, { timeout: 30000 });
  const note = await text(page, '#preview-note');
  check('camera: face detected on captured photo', /Wajah terdeteksi|Rambut menutupi/.test(note), note);

  // ---- questionnaire validation
  await page.click('#submit');
  check('validate: unanswered questions -> message', /belum dijawab/i.test(await text(page, '#form-error')));
  await answerAll(page);
  await page.click('#submit');
  check('validate: consent required', /persetujuan/i.test(await text(page, '#form-error')));
  await page.check('#consent');

  // ---- analyze (camera photo)
  let r = await submitAndWait(page);
  check('analyze (camera): HTTP 200', r.status === 200);
  check('analyze (camera): landmarks used (face detected)', r.body.vision.face_detected === true);
  check('analyze (camera): hair/skin mask used', r.body.vision.model_info.skin_filter === 'segmentasi MediaPipe', r.body.vision.model_info.skin_filter);
  let s = await checkResult(page, r.body, 'result (camera)');
  console.log('  camera result:', s.total, 'jerawat,', s.severity, '| ignored:', s.info.ignored_non_skin);
  await page.screenshot({ path: `${OUT}/03_result_camera.png`, fullPage: true, animations: 'disabled' });

  // ---- download JSON
  const [dl] = await Promise.all([page.waitForEvent('download'), page.click('#btn-download')]);
  const dlPath = path.join(OUT, 'download.json');
  await dl.saveAs(dlPath);
  check('download: JSON file with result', JSON.parse(fs.readFileSync(dlPath, 'utf8')).vision !== undefined, dl.suggestedFilename());

  // ---- edit answers, same photo
  await page.click('#btn-edit');
  check('edit: back to form, photo kept', await page.locator('#input-view').isVisible() && await page.locator('#preview-wrap').isVisible());
  await page.locator('fieldset[data-q="pain"] label:has(input[value="true"])').click();
  r = await submitAndWait(page);
  check('edit: re-analysis with changed answer', r.status === 200 && r.body.expert.facts !== undefined);

  // ---- new consultation
  await page.click('#btn-reset');
  check('reset: form cleared, photo removed', await page.locator('#input-view').isVisible() && !(await page.locator('#preview-wrap').isVisible())
    && (await page.locator('fieldset[data-q] input:checked').count()) === 0);

  // ---- upload path
  await page.click('#tab-upload');
  check('camera stops when switching tab', !(await page.locator('#cam-live').isVisible()));
  await page.setInputFiles('#file', { name: 'a.txt', mimeType: 'text/plain', buffer: Buffer.from('bukan gambar') });
  check('upload: non-image rejected', /Format file/i.test(await text(page, '#form-error')));
  const tiny = await page.evaluate(async () => {
    const c = Object.assign(document.createElement('canvas'), { width: 100, height: 100 });
    c.getContext('2d').fillRect(0, 0, 100, 100);
    return [...new Uint8Array(await (await new Promise((ok) => c.toBlob(ok, 'image/png'))).arrayBuffer())];
  });
  await page.setInputFiles('#file', { name: 'kecil.png', mimeType: 'image/png', buffer: Buffer.from(tiny) });
  await page.waitForTimeout(300);
  check('upload: too-small image rejected', /terlalu kecil/i.test(await text(page, '#form-error')));
  // the complaint that started the skin filter: hair over the forehead must be flagged before sending
  await page.setInputFiles('#file', path.resolve(__dirname, '../../app/static/img/foto-buruk.webp'));
  await page.waitForFunction(() => /terdeteksi|Rambut|tidak/.test(document.getElementById('preview-note').textContent), null, { timeout: 30000 });
  check('upload: bangs over the forehead are flagged', /Rambut menutupi dahi/.test(await text(page, '#preview-note')), await text(page, '#preview-note'));
  await page.setInputFiles('#file', facePhoto);
  // the note still holds the bangs verdict until the new photo starts detecting: wait for that first
  await page.waitForFunction(() => !/Rambut/.test(document.getElementById('preview-note').textContent), null, { timeout: 10000 }).catch(() => {});
  await page.waitForFunction(() => /terdeteksi|Rambut/.test(document.getElementById('preview-note').textContent), null, { timeout: 30000 });
  check('upload: face detected on photo', /Wajah terdeteksi|Rambut menutupi/.test(await text(page, '#preview-note')), await text(page, '#preview-note'));
  await answerAll(page);
  await page.check('#consent');
  r = await submitAndWait(page);
  check('analyze (upload): HTTP 200 + mask used', r.status === 200 && r.body.vision.model_info.skin_filter === 'segmentasi MediaPipe');
  s = await checkResult(page, r.body, 'result (upload)');
  console.log('  upload result:', s.total, 'jerawat,', s.severity, '| zones:', JSON.stringify(r.body.vision.counts_by_zone), '| ignored:', s.info.ignored_non_skin);
  await page.screenshot({ path: `${OUT}/04_result_upload.png`, fullPage: true, animations: 'disabled' });

  // ---- hair-over-forehead helper (pure function, synthetic masks)
  const hair = await page.evaluate(async () => {
    const f = await import('/static/js/face.js');
    const pts = Array.from({ length: 478 }, () => [0.5, 0.2]);
    return [f.foreheadHair({ w: 10, h: 10, data: new Uint8Array(100).fill(1) }, pts),
      f.foreheadHair({ w: 10, h: 10, data: new Uint8Array(100).fill(3) }, pts)];
  });
  check('hair check: hair on forehead detected / clear forehead passes', hair[0] === 1 && hair[1] === 0);

  // ---- mobile layout
  await page.setViewportSize({ width: 390, height: 844 });
  for (const p of ['/', '/analisis']) {
    await page.goto(APP + p);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
    check(`mobile: no horizontal scroll on ${p}`, !overflow);
  }
  await page.screenshot({ path: `${OUT}/05_mobile_analisis.png`, fullPage: true });

  check('no console errors', consoleErrors.length === 0, consoleErrors.slice(0, 3).join(' | '));
  await browser.close();
  fs.writeFileSync(`${OUT}/e2e.json`, JSON.stringify(results, null, 2));
  const failed = results.filter((x) => !x.ok).length;
  console.log(`\n${results.length - failed}/${results.length} checks passed`);
  process.exit(failed ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
