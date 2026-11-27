// Browser-side face assets for offline evaluation: the SAME MediaPipe code the web app runs
// (app/static/js/face.js), executed in headless Chromium against the local server.
//
//   cd scripts/browser && npm i playwright@1.56.1
//   node face_assets.js <out_dir> <img>...     (web server must run on http://localhost:8766)
//
// Writes <out_dir>/<stem>.json = {image, width, height, faces, landmarks|null, mask: {w, h, png_b64}}.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [out, ...imgs] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined });
  const page = await browser.newPage();
  await page.goto(process.env.APP_URL || 'http://localhost:8766/analisis');
  for (const f of imgs) {
    const src = 'data:image/jpeg;base64,' + fs.readFileSync(f).toString('base64');
    const r = await page.evaluate(async (src) => {
      const face = await import('/static/js/face.js');
      const img = new Image(); img.src = src; await img.decode();
      const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
      c.getContext('2d').drawImage(img, 0, 0);
      const lm = await face.detectStill(c);
      const mask = await face.segmentStill(c);
      const png = await face.maskToPng(mask);
      const b = new Uint8Array(await png.arrayBuffer());
      let s = ''; for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode(...b.subarray(i, i + 8192));
      return { width: c.width, height: c.height, faces: lm.faces, landmarks: lm.points, mask_png_b64: btoa(s) };
    }, src);
    fs.writeFileSync(path.join(out, path.basename(f).replace(/\.\w+$/, '.json')), JSON.stringify({ image: path.resolve(f), ...r }));
    console.log(path.basename(f), 'faces', r.faces);
  }
  await browser.close();
})();
