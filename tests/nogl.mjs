// No-WebGL boot test: WebGL is stubbed out (getContext returns null for webgl/webgl2/experimental-webgl), so the app
// must fall back to its 2D map and still render the home, country and region pages without a script error.
// Also checks that a failed data fetch shows a plain message with Retry, and that Retry recovers.
// Run: NODE_PATH=$(npm root -g) node tests/nogl.mjs
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require(require.resolve('playwright', { paths: [process.env.NODE_PATH || ''] }));

const root = new URL('..', import.meta.url).pathname;
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.webmanifest': 'application/manifest+json',
  '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.geojson': 'application/json', '.svg': 'image/svg+xml' };
let failNext = null; // path fragment to fail once (simulated network error)
const server = createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  if (failNext && url.pathname.includes(failNext)) { failNext = null; res.writeHead(503); return res.end(); }
  const p = normalize(join(root, decodeURIComponent(url.pathname)));
  if (!p.startsWith(root)) { res.writeHead(403); return res.end(); }
  try { const b = await readFile(p.endsWith('/') ? p + 'index.html' : p); res.writeHead(200, { 'content-type': types[extname(p)] || 'application/octet-stream' }); res.end(b); }
  catch { res.writeHead(404); res.end(); }
}).listen(0);
const base = `http://127.0.0.1:${server.address().port}/`;
const results = []; let failed = 0;
const check = (ok, what) => { results.push(`${ok ? 'PASS' : 'FAIL'} ${what}`); if (!ok) failed++; return ok; };

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 500, height: 900 }, hasTouch: true, isMobile: true, reducedMotion: 'reduce', serviceWorkers: 'block' });
await ctx.addInitScript(() => {
  const orig = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (type, ...a) { return /webgl/i.test(type) ? null : orig.call(this, type, ...a); };
  try { localStorage.setItem('ta-onboarded', '1'); } catch {}
});
const page = await ctx.newPage();
const errors = [];
page.on('pageerror', e => errors.push(e.message));
page.on('console', m => { if (m.type() === 'error' && !/Failed to load resource|Route failed|503/.test(m.text())) errors.push(m.text()); });
const body = () => page.locator('#sheet-body').innerText();
const go = async (hash, titleStarts) => { await page.evaluate(h => { location.hash = h; }, hash); await page.waitForFunction(t => document.title.startsWith(t), titleStarts, { timeout: 30000 }); };

await page.goto(base + '#/');
await page.waitForFunction(() => document.querySelector('#sheet-body h1'), null, { timeout: 30000 });
check(await page.evaluate(() => document.getElementById('app').classList.contains('no-gl')), 'no-WebGL fallback class set');
check((await body()).includes('Countries ('), 'home page lists countries without WebGL');
await go('#/c/FR', 'France');
check((await body()).includes('Wine regions'), 'country page renders without WebGL');
await go('#/r/de-mosel', 'Mosel');
check((await body()).length > 400, 'region page with a 3D tile renders as text without WebGL');
await go('#/r/fr-bordeaux', 'Bordeaux');
check((await body()).includes('Bordeaux'), 'region page renders without WebGL');
// a failed fetch: plain message and Retry, then recovery
await page.evaluate(() => { location.hash = '#/'; });
await page.waitForFunction(() => document.title === 'Terroir Atlas');
failNext = 'data/regions/it-barolo.json';
await page.evaluate(() => { location.hash = '#/r/it-barolo'; });
await page.waitForSelector('#status.err #btn-retry', { timeout: 20000 }).catch(() => null);
const msg = await page.locator('#status').innerText();
check(/did not load/.test(msg) && !/Something went wrong|TypeError|undefined/.test(msg), `plain error message shown ("${msg.trim()}")`);
await page.click('#btn-retry');
await page.waitForFunction(() => document.title.startsWith('Barolo'), null, { timeout: 20000 }).catch(() => null);
check((await page.title()).startsWith('Barolo') && !(await page.locator('#status').innerText()).includes('did not load'), 'Retry recovers and clears the message');
check(!errors.length, 'no script errors' + (errors.length ? ': ' + errors.slice(0, 3).join(' | ') : ''));

await browser.close(); server.close();
console.log(results.join('\n'));
console.log(failed ? `${failed} FAILED` : 'ALL PASSED');
process.exit(failed ? 1 : 0);
