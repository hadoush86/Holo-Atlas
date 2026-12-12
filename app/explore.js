// Phase 5 tools: filter sheet (grape, skin colour, category, soil, GDD band, altitude, classification, Old/New World),
// compare view (2-3 regions) and the elevation-profile chart. Facets come from data/web/facets.json (build_web.py):
// climate, soil and altitude exist only where a terrain tile has been baked; nothing is estimated for the rest.
import { getJSON, esc, norm, fmt } from './util.js';

// WRB reference soil groups gathered into a few plain families for the filter (audit item 4); the WRB name stays
// beside each group so nothing is hidden.
export const SOIL_FAMILY = {
  'Young brown soils': ['Cambisols', 'Regosols', 'Umbrisols'],
  'Thin, stony soils': ['Leptosols'],
  'Clay soils': ['Luvisols', 'Vertisols', 'Alisols', 'Acrisols', 'Lixisols', 'Nitisols', 'Planosols', 'Stagnosols', 'Retisols'],
  'Lime and gypsum soils': ['Calcisols', 'Gypsisols', 'Durisols'],
  'Dark, humus-rich soils': ['Chernozems', 'Kastanozems', 'Phaeozems'],
  'Sandy soils': ['Arenosols', 'Podzols'],
  'River and wet soils': ['Fluvisols', 'Gleysols', 'Histosols'],
  'Volcanic soils': ['Andosols'],
  'Salty soils': ['Solonchaks', 'Solonetz'],
  'Tropical red soils': ['Ferralsols', 'Plinthosols'],
  'Man-made soils': ['Anthrosols', 'Technosols'],
};
const FAMILY_OF = Object.fromEntries(Object.entries(SOIL_FAMILY).flatMap(([f, l]) => l.map(c => [c, f])));
export const soilFamily = c => FAMILY_OF[c] || 'Other soils';
const soilMatch = (want, have) => want.startsWith('fam:') ? soilFamily(have) === want.slice(4) : have === want;

// Winkler regions in growing degree-days (base 10 °C, Apr–Oct / Oct–Apr), converted from the original °F bands.
export const WINKLER = [['Ia', 850, 1111], ['Ib', 1111, 1389], ['II', 1389, 1667], ['III', 1667, 1944], ['IV', 1944, 2222], ['V', 2222, 2700]];
// Winkler (1974) defined I–V; the Ia/Ib split for cool regions is from Jones et al. (2010), Am. J. Enol. Vitic. 61:313.
export const winklerOf = g => g == null ? null : (WINKLER.find(([, a, b]) => g >= a && g < b) || (g < 850 ? ['below Ia'] : ['V']))[0];

const DEF = { grape: null, skin: null, cat: null, soil: null, lvl: null, world: null, gdd: null, alt: null };
export const filter = { ...DEF };
export function resetFilter() { Object.assign(filter, DEF); }
export const activeCount = () => Object.values(filter).filter(v => v != null).length;

export async function loadFacets() {
  const [facets, regs, grapes] = await Promise.all([getJSON('data/web/facets.json'), getJSON('data/web/regions.json'), getJSON('data/web/grapes.json')]);
  return { facets, regs, grapes };
}

/** Returns {ids: Set of matching region ids, nodata: number excluded only because a climate/soil/altitude value is not baked yet}. */
export function match(facets, f = filter) {
  const ids = new Set(); let nodata = 0;
  const needsTile = f.gdd || f.alt || f.soil;
  for (const [id, x] of Object.entries(facets)) {
    if (f.grape && !x.g?.includes(f.grape)) continue;
    if (f.skin && !x.sk?.includes(f.skin)) continue;
    if (f.cat && !x.cat?.includes(f.cat)) continue;
    if (f.lvl && x.lvl !== f.lvl) continue;
    if (f.world && x.w !== f.world) continue;
    if (needsTile && x.gdd == null && x.alt == null && x.soil == null) { nodata++; continue; }
    if (f.soil && !(x.soil && soilMatch(f.soil, x.soil))) continue;
    if (f.gdd && (x.gdd == null || x.gdd < f.gdd[0] || x.gdd > f.gdd[1])) continue;
    if (f.alt && (x.alt == null || x.alt < f.alt[0] || x.alt > f.alt[1])) continue;
    ids.add(id);
  }
  return { ids, nodata };
}

const opts = (vals, cur, all = 'Any') => `<option value="">${all}</option>` +
  vals.map(([v, t]) => `<option value="${esc(v)}"${v === cur ? ' selected' : ''}>${esc(t)}</option>`).join('');

function soilOpts(vals, cur) {
  const fam = new Map();
  for (const [v, n] of vals) { const f = soilFamily(v); if (!fam.has(f)) fam.set(f, []); fam.get(f).push([v, n]); }
  const o = (v, t) => `<option value="${esc(v)}"${v === cur ? ' selected' : ''}>${esc(t)}</option>`;
  return '<option value="">Any</option>' + [...fam].sort((a, b) => b[1].reduce((s, x) => s + x[1], 0) - a[1].reduce((s, x) => s + x[1], 0))
    .map(([f, l]) => `<optgroup label="${esc(f)}">${o('fam:' + f, `All ${f.toLowerCase()} (${l.reduce((s, x) => s + x[1], 0)})`)}${l.map(([v, n]) => o(v, `${v} (${n})`)).join('')}</optgroup>`).join('');
}
export async function filterSheet() {
  const { facets, regs, grapes } = await loadFacets();
  const vals = k => { const s = new Map(); for (const x of Object.values(facets)) for (const v of [].concat(x[k] ?? [])) s.set(v, (s.get(v) || 0) + 1); return [...s].sort((a, b) => b[1] - a[1]); };
  const { ids, nodata } = match(facets);
  const name = Object.fromEntries(regs.map(r => [r.id, r]));
  const list = [...ids].map(id => name[id]).filter(Boolean).sort((a, b) => (a.tr || a.local).localeCompare(b.tr || b.local));
  const gname = filter.grape ? grapes[filter.grape]?.[0] : '';
  const g = filter.gdd || [850, 2700], a = filter.alt || [0, 1500];
  const withGrapes = Object.entries(grapes).filter(([, v]) => v[2] > 0).sort((x, y) => y[1][2] - x[1][2]);
  return `<h1>Filter regions</h1>
  <p class="sub" id="f-count" aria-live="polite"><b>${fmt(ids.size)}</b> of ${fmt(Object.keys(facets).length)} regions match${activeCount() ? '' : ' (no filter set)'}.
   ${nodata ? `${fmt(nodata)} more have no baked climate, soil or altitude data yet and are left out, not guessed.` : ''}</p>
  <form id="filters" class="filters" onsubmit="return false">
    <label>Grape (permitted by the rules)
      <input id="f-grape" list="f-grapes" value="${esc(gname)}" placeholder="e.g. Nebbiolo, Furmint, Cannonau" autocomplete="off">
      <datalist id="f-grapes">${withGrapes.map(([id, v]) => `<option value="${esc(v[0])}" data-id="${esc(id)}">${v[2]} regions</option>`).join('')}</datalist></label>
    <label>Permitted grape skin colour <select id="f-skin">${opts([['white', 'White (blanc)'], ['black', 'Black (noir)'], ['grey/pink', 'Grey or pink (gris, rose)']], filter.skin)}</select></label>
    <label>Product category (EU) <select id="f-cat">${opts(vals('cat').map(([v, n]) => [v, `${v} (${n})`]), filter.cat)}</select></label>
    <label>Classification <select id="f-lvl">${opts(vals('lvl').map(([v, n]) => [v, `${v} (${n})`]), filter.lvl)}</select></label>
    <label>Old or New World <select id="f-world">${opts([['old', 'Old World'], ['new', 'New World']], filter.world)}</select></label>
    <label>Dominant soil (SoilGrids) <select id="f-soil">${soilOpts(vals('soil'), filter.soil)}</select></label>
    <fieldset><legend>Growing degree-days (Winkler) <output id="o-gdd">${filter.gdd ? `${g[0]}–${g[1]}` : 'any'}</output></legend>
      <div class="bands" role="group" aria-label="Winkler region">${WINKLER.map(([n, lo, hi]) => `<button type="button" class="chip sm" data-band="${lo},${hi}"
        aria-pressed="${!!filter.gdd && filter.gdd[0] === lo && filter.gdd[1] === hi}">${n}</button>`).join('')}</div>
      <div class="range2"><input type="range" id="f-gdd0" min="850" max="2700" step="10" value="${g[0]}" aria-label="Minimum growing degree-days">
        <input type="range" id="f-gdd1" min="850" max="2700" step="10" value="${g[1]}" aria-label="Maximum growing degree-days"></div></fieldset>
    <fieldset><legend>Vineyard altitude, m <output id="o-alt">${filter.alt ? `${a[0]}–${a[1]}` : 'any'}</output></legend>
      <div class="range2"><input type="range" id="f-alt0" min="0" max="1500" step="10" value="${a[0]}" aria-label="Minimum altitude in metres">
        <input type="range" id="f-alt1" min="0" max="1500" step="10" value="${a[1]}" aria-label="Maximum altitude in metres"></div></fieldset>
    <button type="button" class="rowbtn" id="f-reset">Clear all filters</button>
  </form>
  <p class="note">Grape lists come from the EU product specifications (1,066 regions so far). Climate is TerraClimate 1991–2020,
   soil is SoilGrids 2.0, altitude is the Copernicus DEM over mapped vineyard parcels (or the whole area where none are mapped).
   These exist only where terrain has been baked. GDD uses the monthly method: months with a mean below 10 °C count as zero, so cool regions whose spring and autumn means sit near 10 °C (for example Central Otago) read clearly lower than published daily-data GDD, and may fall below Winkler Ia.</p>
  <h2>Matching regions${list.length > 150 ? ' (first 150)' : ''}</h2>
  ${list.slice(0, 150).map(r => { const x = facets[r.id]; return `<button class="rowbtn" data-go="#/r/${esc(r.id)}">${esc(r.tr || r.local)}
     <span class="src">${esc(r.c)} · ${esc(r.lvl)}${x.gdd != null ? ` · ${fmt(x.gdd)} GDD (${winklerOf(x.gdd)})` : ''}${x.alt != null ? ` · ${fmt(x.alt)} m` : ''}</span></button>`; }).join('')
    || '<p>No region matches. Try removing a filter.</p>'}`;
}

/** Wire the filter form; onChange re-renders the sheet and the globe dots. */
export function bindFilter(root, grapes, onChange) {
  const form = root.querySelector('#filters'); if (!form) return;
  const sel = (id, key) => form.querySelector(id).addEventListener('change', e => { filter[key] = e.target.value || null; onChange(); });
  sel('#f-skin', 'skin'); sel('#f-cat', 'cat'); sel('#f-lvl', 'lvl'); sel('#f-world', 'world'); sel('#f-soil', 'soil');
  form.querySelector('#f-grape').addEventListener('change', e => {
    const n = norm(e.target.value);
    const hit = n ? Object.entries(grapes).find(([, v]) => norm(v[0]) === n) : null;
    filter.grape = hit ? hit[0] : null; onChange();
  });
  const pair = (a, b, key, out, unit = '') => {
    const ia = form.querySelector(a), ib = form.querySelector(b), o = form.querySelector(out);
    const upd = commit => {
      let lo = +ia.value, hi = +ib.value; if (lo > hi) [lo, hi] = [hi, lo];
      o.textContent = `${lo}–${hi}${unit}`;
      if (commit) { filter[key] = (lo === +ia.min && hi === +ia.max) ? null : [lo, hi]; onChange(); }
    };
    for (const i of [ia, ib]) { i.addEventListener('input', () => upd(false)); i.addEventListener('change', () => upd(true)); }
  };
  pair('#f-gdd0', '#f-gdd1', 'gdd', '#o-gdd'); pair('#f-alt0', '#f-alt1', 'alt', '#o-alt');
  form.querySelectorAll('[data-band]').forEach(b => b.addEventListener('click', () => {
    const v = b.dataset.band.split(',').map(Number);
    filter.gdd = filter.gdd && filter.gdd[0] === v[0] && filter.gdd[1] === v[1] ? null : v; onChange();
  }));
  form.querySelector('#f-reset').addEventListener('click', () => { resetFilter(); onChange(); });
}

// ---------------------------------------------------------------- compare
const KEY = 'ta-compare';
export function compareList() { try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch { return []; } }
export function toggleCompare(id) {
  let l = compareList();
  l = l.includes(id) ? l.filter(x => x !== id) : [...l, id].slice(-3);
  try { localStorage.setItem(KEY, JSON.stringify(l)); } catch {}
  return l;
}

export async function compareSheet(ids) {
  const { facets, regs, grapes } = await loadFacets();
  const recs = await Promise.all(ids.map(id => getJSON(`data/regions/${id}.json`).catch(() => null)));
  const R = ids.map((id, i) => ({ id, r: regs.find(x => x.id === id), f: facets[id] || {}, rec: recs[i] })).filter(x => x.r);
  if (R.length < 2) return `<h1>Compare</h1><p>Add two or three regions with the <b>Compare</b> button on a region page.</p>
    ${R.map(x => `<button class="rowbtn" data-go="#/r/${esc(x.id)}">${esc(x.r.tr || x.r.local)}</button>`).join('')}`;
  const rules = x => x.rec?.styles?.rules || {};
  const rows = [
    ['Country', x => esc(x.r.c)], ['Classification', x => esc(x.r.lvl)],
    ['Growing degree-days', x => x.f.gdd != null ? `${fmt(x.f.gdd)} (${winklerOf(x.f.gdd)})` : '—'],
    ['Huglin index', x => fmt(x.f.hi)], ['Growing-season mean', x => x.f.gst != null ? `${fmt(x.f.gst, 1)} °C` : '—'],
    ['Annual rain', x => x.f.rain != null ? `${fmt(x.f.rain)} mm` : '—'], ['Köppen', x => esc(x.f.kop || '—')],
    ['Altitude (mean)', x => x.f.alt != null ? `${fmt(x.f.alt)} m <span class="src">${x.f.alt_src === 'vineyards' ? 'vineyards' : 'whole area'}</span>` : '—'],
    ['Slope (mean)', x => x.f.slope != null ? `${fmt(x.f.slope, 1)}°` : '—'], ['Dominant soil (WRB)', x => esc(x.f.soil || '—')],
    ['Max yield', x => rules(x).max_yield_hl_ha ? `${rules(x).max_yield_hl_ha} hl/ha` : rules(x).max_yield_kg_ha ? `${fmt(rules(x).max_yield_kg_ha)} kg/ha` : '—'],
    ['Min. alcohol', x => rules(x).min_alcohol_pct ? `${rules(x).min_alcohol_pct} %` : '—'],
    ['Permitted grapes', x => x.f.g ? `${x.f.g.length}: ${x.f.g.slice(0, 6).map(g => esc(grapes[g]?.[0] || g)).join(', ')}${x.f.g.length > 6 ? '…' : ''}` : '—'],
    ['Categories', x => esc((x.f.cat || []).join(', ') || '—')],
  ];
  // shared grapes: a quick sommelier cue for substitution
  const shared = R.every(x => x.f.g) ? R.map(x => new Set(x.f.g)).reduce((a, b) => new Set([...a].filter(v => b.has(v)))) : new Set();
  return `<h1>Compare</h1>
  <div class="cmp-wrap"><table class="cmp"><caption class="sr-only">Comparison of ${R.length} regions</caption>
    <thead><tr><th scope="col"></th>${R.map(x => `<th scope="col"><a href="#/r/${esc(x.id)}">${esc(x.r.tr || x.r.local)}</a>
      <button class="link" data-uncompare="${esc(x.id)}" aria-label="Remove ${esc(x.r.tr || x.r.local)} from compare">remove</button></th>`).join('')}</tr></thead>
    <tbody>${rows.map(([t, fn]) => `<tr><th scope="row">${t}</th>${R.map(x => `<td>${fn(x)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
  ${shared.size ? `<p><b>Grapes permitted in all:</b> ${[...shared].map(g => esc(grapes[g]?.[0] || g)).join(', ')}</p>` : ''}
  <p class="note">Climate, soil and terrain are shown only where terrain has been baked; a dash means not yet known.
   Yields and alcohol are the legal limits from the product specification, not typical practice.</p>`;
}

// ---------------------------------------------------------------- elevation profile
/** Sample n points between grid coords a and b; returns [{d (m), z (m)}]. */
export function sampleProfile(tile, a, b, n = 240) {
  const res = tile.meta.grid.res_m, out = [];
  const L = Math.hypot(b[0] - a[0], b[1] - a[1]) * res;
  for (let i = 0; i <= n; i++) { const t = i / n; out.push({ d: L * t, z: tile.height(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) }); }
  return out;
}
export function profileSVG(pts) {
  const W = 320, H = 130, P = 30, zs = pts.map(p => p.z), zmin = Math.min(...zs), zmax = Math.max(...zs), L = pts.at(-1).d || 1;
  const span = Math.max(20, zmax - zmin), y = z => H - 18 - (z - zmin) / span * (H - 30), x = d => P + d / L * (W - P - 6);
  let up = 0, down = 0, maxg = 0;
  for (let i = 1; i < pts.length; i++) {
    const dz = pts[i].z - pts[i - 1].z, dd = pts[i].d - pts[i - 1].d; dz > 0 ? up += dz : down -= dz;
    if (dd > 0) maxg = Math.max(maxg, Math.abs(dz / dd));
  }
  const path = pts.map((p, i) => `${i ? 'L' : 'M'}${x(p.d).toFixed(1)},${y(p.z).toFixed(1)}`).join('');
  const km = L >= 1000;
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Elevation profile: ${Math.round(L)} m long, from ${Math.round(pts[0].z)} m to ${Math.round(pts.at(-1).z)} m, lowest ${Math.round(zmin)} m, highest ${Math.round(zmax)} m">
    <path d="${path}L${x(L)},${H - 18}L${P},${H - 18}Z" fill="#f2c86233"/><path d="${path}" fill="none" stroke="#f2c862" stroke-width="2"/>
    <text x="2" y="${y(zmax) + 4}" class="ax">${Math.round(zmax)}</text><text x="2" y="${y(zmin)}" class="ax">${Math.round(zmin)}</text>
    <text x="${P}" y="${H - 4}" class="ax">0</text><text x="${W - 6}" y="${H - 4}" class="ax" text-anchor="end">${km ? (L / 1000).toFixed(1) + ' km' : Math.round(L) + ' m'}</text></svg>
    <p class="pstats">Climb ${Math.round(up)} m · descent ${Math.round(down)} m · steepest ${Math.round(Math.atan(maxg) * 180 / Math.PI)}° · ${tile_res_note}</p>`;
}
let tile_res_note = '';
export function setProfileRes(res, product) { tile_res_note = `${product || 'DEM'}, sampled on a ${Math.round(res)} m grid`; }
