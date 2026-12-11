// Phase 5 test suite: headless Chromium at the brief's four viewports.
// Every country page, 50 seeded-random regions (same set at each viewport), filters, compare, elevation profile,
// synonym search, overlap and touch-target checks, WCAG AA text contrast, no console errors.
// Run: NODE_PATH=$(npm root -g) node tests/phase5.mjs   (env: N_REGIONS=50 SEED=5 VIEWPORTS=iphone-se,...)
import { createServer } from 'node:http';
import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
const require = createRequire(import.meta.url);
const { chromium } = require(require.resolve('playwright', { paths: [process.env.NODE_PATH || ''] }));

const root = new URL('..', import.meta.url).pathname;
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css',
  '.webmanifest': 'application/manifest+json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.geojson': 'application/json' };
const server = createServer(async (req, res) => {
  const p = normalize(join(root, decodeURIComponent(new URL(req.url, 'http://x').pathname)));
  if (!p.startsWith(root)) { res.writeHead(403); return res.end(); }
  try { const b = await readFile(p.endsWith('/') ? p + 'index.html' : p); res.writeHead(200, { 'content-type': types[extname(p)] || 'application/octet-stream' }); res.end(b); }
  catch { res.writeHead(404); res.end(); }
}).listen(0);
const base = process.env.BASE_URL || `http://127.0.0.1:${server.address().port}/`;
const outDir = join(root, 'tests', 'screenshots', 'phase5');
await mkdir(outDir, { recursive: true });

const ALL_VP = [['iphone-se', 375, 667], ['iphone-pro-max', 430, 932], ['landscape', 932, 430], ['foldable', 760, 840]];
const VIEWPORTS = process.env.VIEWPORTS ? ALL_VP.filter(v => process.env.VIEWPORTS.split(',').includes(v[0])) : ALL_VP;
const SEARCH = [['Cannonau', 'Grenache'], ['Kekfrankos', 'Blaufränkisch'], ['Primitivo', 'Zinfandel'], ['Tinta Roriz', 'Tempranillo'],
  ['Ugni Blanc', 'Trebbiano'], ['Spatburgunder', 'Pinot'], ['santorini', 'Santorini'], ['Uco Valley', 'Valle de Uco'], ['Leyda', 'Valle de Leyda'], ['Khashmi', 'Saperavi Khashmi'], ['Dezaley', 'Dézaley'], ['Bannockburn', 'Bannockburn'], ['barolo', 'Barolo']];

const countries = JSON.parse(await readFile(join(root, 'data/web/countries.json'), 'utf8'));
const regions = JSON.parse(await readFile(join(root, 'data/web/regions.json'), 'utf8'));
let seed = +(process.env.SEED || 5);
const rnd = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
const pool = [...regions]; const sample = [];
for (let i = 0; i < +(process.env.N_REGIONS || 50) && pool.length; i++) sample.push(pool.splice(Math.floor(rnd() * pool.length), 1)[0]);
// fixed cases: the newest register (Argentina, INV) and its D.O.C. category
for (const id of ['ar-lujan-de-cuyo-doc', 'ar-paraje-altamira', 'cl-apalta', 'cl-secano-interior', 'ge-okami', 'ge-saperavi-khashmi', 'ch-dezaley', 'ch-fendant']) { const r = regions.find(x => x.id === id); if (r && !sample.includes(r)) sample.push(r); }

const results = []; let failed = 0; const timing = {};
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });

// mean brightness (0-255) of a PNG, via the pipeline's Python (Pillow); used to catch a blank globe
function meanBrightness(png) {
  const r = spawnSync(join(root, '.venv/bin/python'), ['-I', '-c', 'import sys,io;from PIL import Image,ImageStat;print(ImageStat.Stat(Image.open(io.BytesIO(sys.stdin.buffer.read())).convert("L")).mean[0])'], { input: png });
  return parseFloat(r.stdout.toString());
}
const overlaps = (a, b) => a && b && a.x < b.x + b.width - 1 && b.x < a.x + a.width - 1 && a.y < b.y + b.height - 1 && b.y < a.y + a.height - 1;

for (const [name, w, h] of VIEWPORTS) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, hasTouch: true, isMobile: w < 700, reducedMotion: 'reduce' });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push(e.message));
  const check = (ok, what) => { results.push(`${ok ? 'PASS' : 'FAIL'} [${name}] ${what}`); if (!ok) failed++; return ok; };
  const box = s => page.locator(s).first().boundingBox();
  const go = (hash, titleStarts, timeout = 60000) => page.evaluate(x => { location.hash = x; }, hash)
    .then(() => page.waitForFunction(t => document.title.startsWith(t), titleStarts, { timeout }));
  const t0 = Date.now();

  await page.goto(base + 'index.html#/');
  await page.waitForFunction(() => window.__ta && document.querySelector('#sheet-body h1'), null, { timeout: 120000 });
  await page.waitForTimeout(1500);
  check(!overlaps(await box('#topbar'), await box('#sheet')), 'globe: top bar and sheet do not overlap');

  // ------------------------------------------------ every country
  let cOk = 0; const cBad = [];
  for (const c of countries) {
    try {
      await go(`#/c/${c.iso}`, c.name, 30000);
      const ok = await page.evaluate(() => document.querySelector('#sheet-body h1')?.textContent.length > 0);
      ok ? cOk++ : cBad.push(c.iso);
    } catch { cBad.push(c.iso); }
  }
  check(cBad.length === 0, `all ${countries.length} country pages load (${cOk} ok${cBad.length ? '; failed: ' + cBad.join(', ') : ''})`);
  check(!overlaps(await box('#topbar'), await box('#sheet')), 'country: top bar and sheet do not overlap');

  // ------------------------------------------------ 50 random regions
  let rOk = 0, r3d = 0; const rBad = [];
  for (const r of sample) {
    const title = r.tr || r.local;
    try {
      await go(`#/r/${r.id}`, title, 30000);
      if (r.tile) {
        await page.waitForFunction(t => window.__ta.state.level === 'region' && window.__ta.state.tile?.id === t, r.tile, { timeout: 180000 });
        const tb = await box('#toolbar'), sh = await box('#sheet'), tp = await box('#topbar');
        if (overlaps(tb, sh) || overlaps(tb, tp)) rBad.push(r.id + ' (toolbar overlap)'); else r3d++;
      }
      rOk++;
    } catch (e) { rBad.push(`${r.id} (${e.message.split('\n')[0].slice(0, 60)})`); }
  }
  check(rBad.length === 0, `${sample.length} random regions load (${rOk} ok, ${r3d} in 3D${rBad.length ? '; failed: ' + rBad.join(', ') : ''})`);

  // ------------------------------------------------ elevation profile on a 3D tile
  try {
    await go('#/r/de-mosel', 'Mosel', 30000);
    await page.waitForFunction(() => window.__ta.state.level === 'region' && window.__ta.state.tile, null, { timeout: 180000 });
    await page.click('[data-tool="profile"]');
    const cv = await box('#gl');
    const tap = async (fx, fy) => { const x = cv.x + cv.width * fx, y = cv.y + cv.height * fy; await page.mouse.move(x, y); await page.mouse.down(); await page.mouse.up(); };
    await tap(0.35, 0.35); await page.waitForTimeout(300); await tap(0.65, 0.4); await page.waitForTimeout(600);
    const svg = await page.locator('#profile svg').count();
    check(svg === 1, 'elevation profile: two taps draw a profile chart');
    const pb = await box('#profile'), sh = await box('#sheet'), tb = await box('#toolbar');
    check(!overlaps(pb, sh) && !overlaps(pb, tb), 'elevation profile panel does not overlap sheet or toolbar');
    await page.screenshot({ path: join(outDir, `${name}-profile.jpg`), type: 'jpeg', quality: 80 });
    await page.click('#profile-close');
  } catch (e) { check(false, `elevation profile (${e.message.split('\n')[0]})`); }

  // ------------------------------------------------ filters
  try {
    await go('#/f', 'Filter', 30000);
    await page.waitForTimeout(800);
    const lum = meanBrightness(await page.screenshot({ type: 'png', clip: await box('#gl') }));
    check(lum > 22, `globe is drawn after leaving the 3D terrain for the filter page (mean brightness ${lum.toFixed(1)})`);
    const spill = await page.evaluate(() => { const sb = document.querySelector('#sheet-body').getBoundingClientRect();
      return [...document.querySelectorAll('#sheet-body *')].filter(e => e.offsetParent && e.getBoundingClientRect().right > sb.right + 1 && !e.closest('.cmp-wrap')).map(e => e.id || e.tagName).slice(0, 5); });
    check(spill.length === 0, `filter controls stay inside the sheet (${spill.join(', ') || 'ok'})`);
    const count = () => page.locator('#f-count b').textContent().then(t => +t.replace(/,/g, ''));
    const all = await count();
    await page.fill('#f-grape', 'Nebbiolo'); await page.locator('#f-grape').dispatchEvent('change');
    await page.waitForFunction(() => /Barolo/.test(document.querySelector('#sheet-body').textContent) && document.querySelector('#f-badge').textContent === '1', null, { timeout: 15000 });
    const neb = await count();
    check(neb > 0 && neb < all, `filter grape=Nebbiolo narrows ${all} -> ${neb} and lists Barolo`);
    await page.click('[data-band="1389,1667"]');
    await page.waitForFunction(() => document.querySelector('#f-badge').textContent === '2', null, { timeout: 15000 });
    const band = await count();
    check(band <= neb, `+ GDD Winkler II narrows to ${band}`);
    await page.selectOption('#f-world', 'new');
    await page.waitForFunction(() => document.querySelector('#f-badge').textContent === '3', null, { timeout: 15000 });
    if (name === 'iphone-pro-max' || name === 'foldable') await page.screenshot({ path: join(outDir, `${name}-filter.jpg`), type: 'jpeg', quality: 80 });
    check(true, `+ New World gives ${await count()} (Nebbiolo + Winkler II outside Europe)`);
    await page.click('#f-reset');
    await page.waitForFunction(() => document.querySelector('#f-badge').hidden, null, { timeout: 15000 });
    check(await count() === all, 'clear all filters restores the full count');
  } catch (e) { check(false, `filters (${e.message.split('\n')[0]})`); }

  // ------------------------------------------------ compare
  try {
    await page.evaluate(() => localStorage.setItem('ta-compare', JSON.stringify(['it-barolo', 'fr-chablis', 'de-mosel'])));
    await go('#/x', 'Compare', 30000);
    const cols = await page.locator('table.cmp thead th').count();
    check(cols === 4, `compare table shows 3 regions (${cols - 1})`);
    if (name !== 'landscape') await page.screenshot({ path: join(outDir, `${name}-compare.jpg`), type: 'jpeg', quality: 80 });
    const wide = await page.evaluate(() => { const t = document.querySelector('.cmp-wrap'); return t.scrollWidth <= t.clientWidth + 1 || getComputedStyle(t).overflowX === 'auto'; });
    check(wide, 'compare table scrolls inside its own box (no page overflow)');
  } catch (e) { check(false, `compare (${e.message.split('\n')[0]})`); }

  // ------------------------------------------------ search with synonyms
  await go('#/', 'Terroir Atlas', 30000);
  for (const [term, expect] of SEARCH) {
    await page.fill('#q', term); await page.waitForTimeout(250);
    const items = await page.locator('#results li .t').allTextContents();
    check(items.some(t => t.toLowerCase().includes(expect.toLowerCase())), `search "${term}" finds ${expect} (top: ${items.slice(0, 3).join(' | ')})`);
  }
  await page.fill('#q', '');

  // ------------------------------------------------ touch targets, ARIA names, contrast
  const small = await page.evaluate(() => [...document.querySelectorAll('button, input, select, a.rowbtn')].filter(el => {
    const r = el.getBoundingClientRect(); return r.width && r.height && el.offsetParent && (r.height < 36 || r.width < 36) && !el.classList.contains('link');
  }).map(el => el.id || el.textContent.trim().slice(0, 20)));
  check(small.length === 0, `touch targets >= 36 px on globe page (small: ${small.join(', ') || 'none'})`);
  const unnamed = await page.evaluate(() => [...document.querySelectorAll('button, input, select, [role=radio]')].filter(el => el.offsetParent &&
    !(el.getAttribute('aria-label') || el.textContent.trim() || el.labels?.length || el.getAttribute('aria-labelledby'))).map(el => el.outerHTML.slice(0, 60)));
  check(unnamed.length === 0, `every control has an accessible name (${unnamed.join(' ') || 'ok'})`);
  for (const route of ['#/', '#/r/fr-champagne', '#/f']) {
    await page.evaluate(x => { location.hash = x; }, route); await page.waitForTimeout(1200);
    const bad = await page.evaluate(() => {
      const lum = c => { const [r, g, b] = c.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
      const rgb = s => (s.match(/[\d.]+/g) || []).map(Number);
      const bgOf = el => { for (let e = el; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c.length >= 3 && (c[3] ?? 1) > 0.5) return c; } return [11, 15, 20]; };
      const out = [];
      for (const el of document.querySelectorAll('#sheet-body *, #topbar *, #toolbar *')) {
        if (!el.offsetParent || ![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
        const fg = rgb(getComputedStyle(el).color), bg = bgOf(el);
        const L1 = lum(fg.slice(0, 3)), L2 = lum(bg.slice(0, 3)), ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
        const big = parseFloat(getComputedStyle(el).fontSize) >= 18.66 || (parseFloat(getComputedStyle(el).fontSize) >= 14 && +getComputedStyle(el).fontWeight >= 700);
        if (ratio < (big ? 3 : 4.5)) out.push(`${el.tagName.toLowerCase()} "${el.textContent.trim().slice(0, 20)}" ${ratio.toFixed(2)}`);
      }
      return out;
    });
    check(bad.length === 0, `WCAG AA text contrast on ${route} (${bad.slice(0, 4).join('; ') || 'all pass'})`);
  }
  check(errors.length === 0, `no console errors${errors.length ? ': ' + [...new Set(errors)].slice(0, 4).join(' | ') : ''}`);
  timing[name] = Math.round((Date.now() - t0) / 1000);
  await ctx.close();
}
await browser.close(); server.close();
const summary = results.join('\n') + (failed ? `\n\n${failed} FAILED` : '\n\nALL PASSED') + `\nsample: ${sample.map(r => r.id).join(', ')}\ntiming (s): ${JSON.stringify(timing)}`;
await writeFile(join(root, 'tests', 'phase5_results.txt'), summary + '\n');
console.log(summary);
process.exit(failed ? 1 : 0);
