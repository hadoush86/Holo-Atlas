// countries.q.json must decode to exactly the coordinates of countries.geojson (audit item 12). Run: node tests/countries_q_test.mjs
import { readFileSync } from 'fs';
const root = new URL('../', import.meta.url);
const read = p => readFileSync(new URL(p, root), 'utf8');
const m = read('app/globe.js').match(/export function decodeCountries[\s\S]*?\n}\n/)[0].replace('export ', '');
const decodeCountries = new Function(m + '; return decodeCountries;')();
const d = decodeCountries(JSON.parse(read('data/web/countries.q.json')));
const g = JSON.parse(read('data/web/countries.geojson'));
let bad = 0, n = 0;
g.features.forEach((f, i) => {
  const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
  if (JSON.stringify(f.properties) !== JSON.stringify(d[i].properties)) bad++;
  polys.forEach((p, j) => p.forEach((r, k) => r.forEach((pt, l) => {
    n++; const e = d[i].geometry.coordinates[j][k][l];
    if (Math.abs(e[0] - pt[0]) > 1e-9 || Math.abs(e[1] - pt[1]) > 1e-9) bad++;
  })));
});
if (bad || d.length !== g.features.length) { console.error('countries.q.json differs:', bad, 'mismatches'); process.exit(1); }
console.log('ok countries.q.json', n, 'points');
