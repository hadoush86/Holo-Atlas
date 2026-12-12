// Shared helpers: data loading (memoised), normalisation, UTM projection, HTML escaping.
const cache = new Map();
export function getJSON(url) {
  if (!cache.has(url)) {
    const p = fetch(url).then(r => { if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`); return r.json(); });
    // a failed fetch is forgotten, so the next call (e.g. Retry) fetches again instead of reusing the rejection
    p.catch(() => { if (cache.get(url) === p) cache.delete(url); });
    cache.set(url, p);
  }
  return cache.get(url);
}
/** Folder of a terrain tile. Tiles that did not fit on the main GitHub Pages site (1 GB limit) are served by a second
 * Pages site of the same account (same origin, so the service worker caches them like any other tile); the list is
 * data/web/tile_sites.json, written by tools/tile_sites.py. Anywhere else (local copy, tests) every tile is local. */
export async function tileBase(id) {
  const sites = await getJSON('data/web/tile_sites.json').catch(() => null);
  const remote = sites && location.hostname.endsWith('github.io') && sites.remote_base && (sites.remote || []).includes(id);
  return remote ? `${sites.remote_base}${id}/` : `data/web/tiles/${id}/`;
}
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/** Accent-insensitive, case-insensitive form; matches pipeline/src/build_web.py:norm(). */
export function norm(s) {
  return (s || '').normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
}

export const reducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

/** WGS84 lon/lat -> UTM easting/northing for an EPSG:326zz/327zz code (Krüger series, accurate to mm in-zone). */
export function makeUTM(crs) {
  const code = +String(crs).split(':')[1];
  const south = code >= 32700, zone = code % 100;
  const a = 6378137, f = 1 / 298.257223563, k0 = 0.9996;
  const n = f / (2 - f), A = a / (1 + n) * (1 + n * n / 4 + n ** 4 / 64);
  const al = [n / 2 - 2 * n * n / 3 + 5 * n ** 3 / 16, 13 * n * n / 48 - 3 * n ** 3 / 5, 61 * n ** 3 / 240];
  const lon0 = ((zone - 1) * 6 - 180 + 3) * Math.PI / 180;
  const e = Math.sqrt(f * (2 - f));
  return (lon, lat) => {
    const phi = lat * Math.PI / 180, lam = lon * Math.PI / 180 - lon0;
    const t = Math.sinh(Math.atanh(Math.sin(phi)) - e * Math.atanh(e * Math.sin(phi)));
    const xi = Math.atan2(t, Math.cos(lam)), eta = Math.atanh(Math.sin(lam) / Math.sqrt(1 + t * t));
    let E = eta, N = xi;
    for (let j = 1; j <= 3; j++) { E += al[j - 1] * Math.cos(2 * j * xi) * Math.sinh(2 * j * eta); N += al[j - 1] * Math.sin(2 * j * xi) * Math.cosh(2 * j * eta); }
    return [500000 + k0 * A * E, (south ? 10000000 : 0) + k0 * A * N];
  };
}

export function fmt(n, d = 0) { return n == null || Number.isNaN(n) ? '—' : Number(n).toLocaleString('en', { maximumFractionDigits: d, minimumFractionDigits: d }); }

export function srcList(sources) {
  if (!sources?.length) return '';
  const seen = new Set();
  return '<div class="src">Sources: ' + sources.filter(s => { const k = s.url || s.title; if (seen.has(k)) return false; seen.add(k); return true; })
    .map(s => `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title || s.publisher)}</a>` +
      ` (${esc(s.publisher)}${s.accessed ? ', accessed ' + esc(s.accessed) : ''}${s.tier ? ', ' + esc(s.tier) : ''})`).join('; ') + '</div>';
}

/** Heights in metres from a height tile's RGBA pixels (see pipeline/src/tile_codec.py). Two forms: plain
 *  code = R*256 + G, or (meta.height_predictor === 'med') the zigzag residual G*256 + R of the MED predictor. */
export function decodeHeights(px, W, H, meta) {
  const step = meta.height_step_dm || 1, base = meta.base_dm, h = new Float32Array(W * H);
  if (meta.height_predictor !== 'med') {
    for (let i = 0, k = 0; i < W * H; i++, k += 4) h[i] = ((px[k] << 8 | px[k + 1]) * step + base) / 10;
    return h;
  }
  const c = new Int32Array(W * H);
  for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i++) {
    const k = i * 4, z = px[k + 1] << 8 | px[k], r = z & 1 ? -((z + 1) >> 1) : z >> 1;
    let p;
    if (y === 0) p = x ? c[i - 1] : 0;
    else if (x === 0) p = c[i - W];
    else {
      const a = c[i - 1], b = c[i - W], d = c[i - W - 1], mx = a > b ? a : b, mn = a > b ? b : a;
      p = d >= mx ? mn : d <= mn ? mx : a + b - d;
    }
    c[i] = p + r;
    h[i] = (c[i] * step + base) / 10;
  }
  return h;
}
