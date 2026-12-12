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
  return '<div class="src">Sources: ' + sources.filter(s => { const k = s.url + s.title; if (seen.has(k)) return false; seen.add(k); return true; })
    .map(s => `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title || s.publisher)}</a>` +
      ` (${esc(s.publisher)}${s.accessed ? ', accessed ' + esc(s.accessed) : ''}${s.tier ? ', ' + esc(s.tier) : ''})`).join('; ') + '</div>';
}
