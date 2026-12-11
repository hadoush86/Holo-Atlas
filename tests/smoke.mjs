// Phase 3 smoke test: headless Chromium at the brief's four viewports.
// Checks: no console errors, no overlapping UI, globe + 3 regions render, search finds synonyms. Writes screenshots.
// Run: NODE_PATH=$(npm root -g) node tests/smoke.mjs
import { createServer } from 'node:http';
import { readFile, mkdir } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require(require.resolve('playwright', { paths: [process.env.NODE_PATH || ''] }));

const root = new URL('..', import.meta.url).pathname;
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css',
  '.webmanifest': 'application/manifest+json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.geojson': 'application/json' };
const server = createServer(async (req, res) => {
  const p = normalize(join(root, decodeURIComponent(new URL(req.url, 'http://x').pathname)));
  if (!p.startsWith(root)) { res.writeHead(403); return res.end(); }
  try { const b = await readFile(p.endsWith('/') ? p + 'index.html' : p); res.writeHead(200, { 'content-type': types[extname(p)] || 'application/octet-stream' }); res.end(b); }
  catch { res.writeHead(404); res.end(); }
}).listen(0);
const base = process.env.BASE_URL || `http://127.0.0.1:${server.address().port}/`;
const outDir = join(root, 'tests', 'screenshots');
await mkdir(outDir, { recursive: true });

const VIEWPORTS = [['iphone-se', 375, 667], ['iphone-pro-max', 430, 932], ['landscape', 932, 430], ['foldable', 760, 840]];
const SEARCH = [['Cannonau', 'Grenache'], ['Kekfrankos', 'Blaufränkisch'], ['Primitivo', 'Zinfandel'], ['Tinta Roriz', 'Tempranillo'],
  ['santorini', 'Santorini'], ['Bannockburn', 'Bannockburn'], ['mosel', 'Mosel']];
const results = [];
let failed = 0;
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });

function overlaps(a, b) { return a && b && a.x < b.x + b.width - 1 && b.x < a.x + a.width - 1 && a.y < b.y + b.height - 1 && b.y < a.y + a.height - 1; }

for (const [name, w, h] of VIEWPORTS) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, hasTouch: true, isMobile: w < 700 });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push(e.message));
  const check = (ok, what) => { results.push(`${ok ? 'PASS' : 'FAIL'} [${name}] ${what}`); if (!ok) failed++; };

  await page.goto(base + 'index.html#/');
  await page.waitForFunction(() => window.__ta && document.querySelector('#sheet-body h1'), null, { timeout: 120000 });
  await page.waitForTimeout(2500);
  await page.screenshot({ path: join(outDir, `${name}-globe.jpg`), type: 'jpeg', quality: 80 });

  // overlap: top bar vs sheet (narrow layouts) and toolbar vs sheet
  const box = async s => page.locator(s).first().boundingBox();
  const [top, sheet] = [await box('#topbar'), await box('#sheet')];
  check(!overlaps(top, sheet), 'top bar and details sheet do not overlap');
  const cv = await box('#gl');
  check(cv && cv.height <= h + 1 && cv.width <= w + 1 && cv.height > 100, `map canvas fits the viewport (${cv && Math.round(cv.width)}x${cv && Math.round(cv.height)})`);

  // touch targets
  const small = await page.evaluate(() => [...document.querySelectorAll('button, input, a.rowbtn')].filter(el => {
    const r = el.getBoundingClientRect(); return r.width && r.height && el.offsetParent && (r.height < 44 || r.width < 44) && !el.classList.contains('link');
  }).map(el => el.id || el.textContent.trim().slice(0, 20)));
  check(small.length === 0, `touch targets >= 44 px (found small: ${small.join(', ') || 'none'})`);

  // country level
  await page.evaluate(() => { location.hash = '#/c/PT'; });
  await page.waitForFunction(() => window.__ta.state.level === 'country' && /Portugal/.test(document.querySelector('#sheet-body h1')?.textContent || ''), null, { timeout: 60000 });
  await page.waitForTimeout(1800);
  await page.screenshot({ path: join(outDir, `${name}-country-PT.jpg`), type: 'jpeg', quality: 80 });
  check(true, 'country level (Portugal) renders');

  for (const id of ['de-mosel', 'pt-douro', 'nz-central-otago']) {
    await page.evaluate(i => { location.hash = '#/r/' + i; }, id);
    try {
      await page.waitForFunction(i => window.__ta.state.level === 'region' && window.__ta.state.tile?.id === i, id, { timeout: 180000 });
      await page.waitForTimeout(2000);
      const tb = await box('#toolbar'), sh = await box('#sheet');
      check(!overlaps(tb, sh), `${id}: layer toolbar and sheet do not overlap`);
      if (name === 'iphone-pro-max' || name === 'foldable') {
        await page.screenshot({ path: join(outDir, `${name}-${id}.jpg`), type: 'jpeg', quality: 80 });
      }
      check(true, `${id} renders in 3D`);
    } catch (e) { check(false, `${id} renders in 3D (${e.message.split('\n')[0]})`); }
  }
  // layer toggles on the last tile
  await page.click('[data-layer="soil"]');
  await page.waitForTimeout(1500);
  if (name === 'foldable') await page.screenshot({ path: join(outDir, `${name}-soil.jpg`), type: 'jpeg', quality: 80 });
  check(await page.locator('#legend').isVisible(), 'soil layer shows a legend');

  // search with synonyms (accent- and case-insensitive)
  for (const [term, expect] of SEARCH) {
    await page.fill('#q', term);
    await page.waitForTimeout(250);
    const items = await page.locator('#results li .t').allTextContents();
    check(items.some(t => t.toLowerCase().includes(expect.toLowerCase())), `search "${term}" finds ${expect} (top: ${items.slice(0, 3).join(' | ')})`);
  }
  await page.fill('#q', '');
  check(errors.length === 0, `no console errors${errors.length ? ': ' + errors.slice(0, 3).join(' | ') : ''}`);
  await ctx.close();
}
await browser.close(); server.close();
console.log(results.join('\n'));
console.log(failed ? `\n${failed} FAILED` : '\nALL PASSED');
process.exit(failed ? 1 : 0);
