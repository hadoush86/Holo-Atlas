// Screenshot tools/tile-viewer.html for each baked tile (headless Chromium, WebGL via SwiftShader).
// Usage: node pipeline/src/preview3d.mjs de-mosel pt-douro ...   (serves the repo root on a local port)
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require(require.resolve('playwright', { paths: [process.env.NODE_PATH || ''] }));

const root = new URL('../..', import.meta.url).pathname;
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
  '.jpg': 'image/jpeg', '.png': 'image/png', '.u16': 'application/octet-stream', '.geojson': 'application/json' };
const server = createServer(async (req, res) => {
  const p = normalize(join(root, decodeURIComponent(new URL(req.url, 'http://x').pathname)));
  if (!p.startsWith(root)) { res.writeHead(403); return res.end(); }
  try { const b = await readFile(p); res.writeHead(200, { 'content-type': types[extname(p)] || 'application/octet-stream' }); res.end(b); }
  catch { res.writeHead(404); res.end(); }
}).listen(0);
const port = server.address().port;
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
for (const id of process.argv.slice(2)) {
  for (const layer of ['image', 'soil']) {
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 });
    const errs = []; page.on('console', m => m.type() === 'error' && errs.push(m.text())); page.on('pageerror', e => errs.push(e.message));
    await page.goto(`http://127.0.0.1:${port}/tools/tile-viewer.html?tile=${id}&layer=${layer}`);
    await page.waitForFunction(() => window.__ready === true, null, { timeout: 180000 });
    await page.waitForTimeout(1500);
    const out = join(root, 'data', 'tiles', id, `preview_3d${layer === 'soil' ? '_soil' : ''}.jpg`);
    await page.screenshot({ path: out, type: 'jpeg', quality: 85 });
    console.log(id, layer, '->', out, errs.length ? 'ERRORS: ' + errs.join(' | ') : 'no console errors');
    await page.close();
  }
}
await browser.close(); server.close();
