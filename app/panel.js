// Info sheets (level 4). Only data from the pipeline is shown; nothing is filled in by hand.
import { getJSON, esc, fmt, srcList } from './util.js';
import { SLOPE_STOPS, ASPECT_COLS } from './terrain.js';

const STATUS_TXT = {
  wine: 'Wine-producing country.',
  wine_unverified: 'Listed as wine-producing; OIV records no wine production.',
  viticulture_only: 'OIV records vineyards (mainly table or drying grapes) but no wine production.',
  historical_wine: 'Historical wine culture; no current commercial wine production.',
};
const NO_GRAPES = '<p class="note">No permitted-variety list for this area in the sources loaded so far.</p>';
const NO_TEXT = '<p class="note">No official description of this area is available yet. Texts here come only from the official product specification (the EU single document) or from reviewed sources; nothing is written by hand.</p>';
const LANG_EN = { de: 'German', it: 'Italian', fr: 'French', el: 'Greek', pt: 'Portuguese', ro: 'Romanian', hu: 'Hungarian', cs: 'Czech', sk: 'Slovak', sl: 'Slovenian', bg: 'Bulgarian', nl: 'Dutch', da: 'Danish', pl: 'Polish', es: 'Spanish', sv: 'Swedish', lt: 'Lithuanian', et: 'Estonian', lv: 'Latvian', hr: 'Croatian', tr: 'Turkish', en: 'English' };
function officialText(t) {
  const paras = t.text.split(/\n\n+/).map(x => `<p>${esc(x)}</p>`).join('');
  const lang = LANG_EN[t.lang] || t.lang;
  return `${paras}${t.machine_translated ? `<p class="note">${t.translated_by === 'assistant' ? `Translated from the official ${esc(lang)} text by the AI assistant that built this dataset` : `Machine translation (offline) of the official ${esc(lang)} text; wording may be awkward`}. The original is authoritative.</p>
    <details class="orig"><summary>Original ${esc(lang)} text</summary>${t.original.split(/\n\n+/).map(x => `<p lang="${esc(t.lang)}">${esc(x)}</p>`).join('')}</details>` : ''}${srcList(t.sources)}`;
}

// Plain words for codes (audit item 4); the code stays in a tooltip. Class bounds are the published definitions:
// Köppen-Geiger (Beck et al. 2018), Winkler regions (Amerine & Winkler 1944, Ia from Jones et al. 2010),
// Huglin classes (Tonietto & Carbonneau 2004), growing-season temperature classes (Jones 2006).
const KOPPEN = { Af: 'tropical rainforest', Am: 'tropical monsoon', Aw: 'tropical savanna', As: 'tropical savanna', BWh: 'hot desert', BWk: 'cold desert',
  BSh: 'hot semi-arid', BSk: 'cold semi-arid', Csa: 'Mediterranean, hot summer', Csb: 'Mediterranean, warm summer', Csc: 'Mediterranean, cool summer',
  Cwa: 'humid subtropical, dry winter', Cwb: 'subtropical highland', Cwc: 'subtropical highland, cold', Cfa: 'humid subtropical', Cfb: 'temperate oceanic',
  Cfc: 'subpolar oceanic', Dsa: 'continental, hot dry summer', Dsb: 'continental, warm dry summer', Dsc: 'continental, cool dry summer',
  Dwa: 'continental, hot summer, dry winter', Dwb: 'continental, warm summer, dry winter', Dfa: 'continental, hot summer', Dfb: 'continental, warm summer',
  Dfc: 'subarctic', ET: 'tundra' };
const cls = (v, bands) => { if (v == null) return null; for (const [max, l] of bands) if (v < max) return l; return null; };
const winkler = v => cls(v, [[850, 'below region Ia (very cool)'], [1111, 'region Ia (very cool)'], [1389, 'region Ib (cool)'], [1667, 'region II (moderately cool)'],
  [1944, 'region III (warm)'], [2222, 'region IV (moderately hot)'], [2700, 'region V (hot)'], [1e9, 'above region V (very hot)']]);
const huglinCls = v => cls(v, [[1500, 'very cool'], [1800, 'cool'], [2100, 'temperate'], [2400, 'warm temperate'], [3000, 'warm'], [1e9, 'very warm']]);
const gstCls = v => cls(v, [[13, 'too cool for most wine grapes'], [15, 'cool'], [17, 'intermediate'], [19, 'warm'], [21, 'hot'], [24, 'very hot'], [1e9, 'too hot']]);
const koppen = k => `<abbr title="Köppen-Geiger ${esc(k)}">${esc(KOPPEN[k] || k)}</abbr>`;
// WRB reference soil groups in plain words (FAO/IUSS WRB 2022 definitions, shortened)
const WRB_PLAIN = { Acrisols: 'weathered acid clay soils', Alisols: 'acid clay soils', Andosols: 'volcanic soils', Anthrosols: 'man-made soils', Arenosols: 'sandy soils',
  Calcisols: 'lime-rich soils', Cambisols: 'young brown soils', Chernozems: 'black humus-rich soils', Cryosols: 'frozen soils', Durisols: 'silica-cemented soils',
  Ferralsols: 'deeply weathered red soils', Fluvisols: 'river-deposit soils', Gleysols: 'waterlogged soils', Gypsisols: 'gypsum-rich soils', Histosols: 'peat soils',
  Kastanozems: 'dark steppe soils', Leptosols: 'thin stony soils', Lixisols: 'weathered clay soils', Luvisols: 'clay-enriched soils', Nitisols: 'deep red clay soils',
  Phaeozems: 'dark humus-rich soils', Planosols: 'soils over a dense subsoil', Plinthosols: 'iron-mottled soils', Podzols: 'acid sandy soils',
  Regosols: 'loose weakly developed soils', Retisols: 'soils with tongued clay', Solonchaks: 'salty soils', Solonetz: 'sodium-rich soils',
  Stagnosols: 'soils with stagnant water', Technosols: 'artificial soils', Umbrisols: 'dark acid soils', Vertisols: 'swelling clay soils' };
export const wrbPlain = c => WRB_PLAIN[c] || c;
const STATUS_LABEL = { registered: 'Registered', national_only: 'National name (no separate EU registration)', unregulated: 'Not regulated',
  applied: 'Application pending', published: 'Published, not yet registered' };
const statusLabel = s => STATUS_LABEL[s] || s;
const IRRIGATION = { allowed: 'Allowed (conditions in the specification)', prohibited: 'Not allowed', 'allowed/prohibited': 'Depends on the wine (see the specification)' };
function irrigationText(v, country) {
  // French AOC wines: irrigation is banned unless authorised for a vintage under art. D. 645-5 of the Rural Code
  if (v === 'allowed' && country === 'FR') return 'May be authorised in dry years (art. D. 645-5 of the Rural Code)';
  return IRRIGATION[v] || v;
}
const sameName = (a, b) => !a || !b || a.toLowerCase().includes(b.toLowerCase()) || b.toLowerCase().includes(a.toLowerCase());

let regionsP = null;
const regions = () => (regionsP ||= getJSON('data/web/regions.json'));
const countries = () => getJSON('data/web/countries.json');

function regionButton(r, cname) {
  const n = r.tr || r.local;
  return `<button class="rowbtn" data-go="#/r/${esc(r.id)}">${esc(n)}${r.tr ? ` <span class="src">${esc(r.local)}</span>` : r.en && !sameName(r.en, n) ? ` <span class="src">${esc(r.en)}</span>` : ''}
    <span class="src"> · ${esc(r.lvl)}${r.st !== 'registered' && r.st !== 'national_only' ? ' (' + esc(statusLabel(r.st).toLowerCase()) + ')' : ''}${cname ? ' · ' + esc(cname) : ''}${r.tile ? ' · 3D terrain' : ''}</span></button>`;
}

export async function countrySheet(iso) {
  const [cs, rs] = await Promise.all([countries(), regions()]);
  const c = cs.find(x => x.iso === iso);
  if (!c) return `<h1>Unknown country</h1>`;
  const list = rs.filter(r => r.c === iso).sort((a, b) => (b.tile - a.tile) || (a.tr || a.local).localeCompare(b.tr || b.local));
  const w = c.oiv.wine_production_khl, v = c.oiv.vineyard_area_ha;
  return `<h1>${esc(c.name)}</h1><p class="sub">${esc(c.local)}</p>
    <div class="tags"><span class="tag">${c.world === 'old' ? 'Old World' : 'New World'}</span>
      <span class="tag ${c.status === 'wine' ? '' : 'warn'}">${esc(c.status.replace('_', ' '))}</span>
      ${c.overseas_of ? `<span class="tag">overseas, shown with ${esc(c.overseas_of)}</span>` : ''}</div>
    <p>${esc(STATUS_TXT[c.status])}${c.note ? ' ' + esc(c.note) : ''}</p>
    ${c.political_note ? `<p class="note">${esc(c.political_note)}</p>` : ''}
    <h2>OIV statistics</h2>
    <dl><dt>Wine production</dt><dd>${w.value != null ? fmt(w.value) + ' thousand hl (' + w.year + ')' : '—'}</dd>
        <dt>Vineyard area</dt><dd>${v.value != null ? fmt(v.value) + ' ha (' + v.year + ')' : '—'}</dd></dl>
    <p class="note beginner-only">The OIV vineyard area includes table and drying grapes, not only wine grapes.</p>
    <h2>Wine regions (${list.length})</h2>
    ${list.length ? list.map(r => regionButton(r)).join('') : '<p class="note">' + esc(c.register?.note || 'No regions loaded yet.') + '</p>'}
    <p class="note expert-only">Register status: <b>${esc(c.register.status)}</b>${c.register.note ? ' · ' + esc(c.register.note) : ''}</p>
    ${srcList(c.sources)}`;
}

// Köppen C/D boundary: Beck et al. 2018 (used in the pipeline) put it at 0 °C for the coldest month, Köppen's original at -3 °C.
function koppenBorder(cl) {
  const t = cl.monthly_tmean_c?.length === 12 ? Math.min(...cl.monthly_tmean_c) : null;
  if (t == null || !/^D/.test(cl.koppen || '') || t <= -3) return '';
  return `<p class="note">Borderline climate type: the coldest month averages ${t} °C. With the 0 °C boundary used here (Beck et al. 2018) that makes it ${esc(cl.koppen)}; with Köppen's original −3 °C boundary it would be ${esc('C' + cl.koppen.slice(1))}.</p>`;
}

function climateBlock(cl) {
  const x = cl.cross_check;
  const flags = [...(cl.review?.notes || [])];
  return `<h2>Climate (${esc(cl.period || '')})</h2>
    <p class="beginner-only">Growing-season average <b>${cl.gst_c} °C</b>; heat summation (Winkler) <b>${fmt(cl.gdd_winkler)}</b> degree-days;
      about <b>${fmt(cl.rain_annual_mm)} mm</b> of rain a year, ${fmt(cl.rain_gs_mm)} mm of it in the growing season. Climate type: ${koppen(cl.koppen)}.
      ${gstCls(cl.gst_c) ? `In wine terms the growing season is <b>${gstCls(cl.gst_c)}</b> (Winkler ${winkler(cl.gdd_winkler)}).` : ''}</p>
    ${cl.review?.status === 'unvalidated' ? '<p class="note">Unvalidated: these climate figures have not yet been cross-checked against a second dataset.</p>' : ''}
    ${koppenBorder(cl)}
    <dl class="expert-only">
      <dt>Growing-season mean</dt><dd>${cl.gst_c} °C (σ ${cl.interannual_sd?.gst_c ?? '—'})${gstCls(cl.gst_c) ? `, ${gstCls(cl.gst_c)} (Jones 2006)` : ''}</dd>
      <dt>Winkler GDD</dt><dd>${fmt(cl.gdd_winkler)} (σ ${fmt(cl.interannual_sd?.gdd_winkler)})${winkler(cl.gdd_winkler) ? `, ${winkler(cl.gdd_winkler)}` : ''}</dd>
      <dt>Huglin index</dt><dd>${fmt(cl.huglin)} (σ ${fmt(cl.interannual_sd?.huglin)})${huglinCls(cl.huglin) ? `, ${huglinCls(cl.huglin)} (Tonietto &amp; Carbonneau 2004)` : ''}</dd>
      <dt>Validation</dt><dd>${esc(({ unvalidated: 'unvalidated (single dataset)', cross_checked_agree: 'cross-checked, datasets agree', disagreement: 'datasets disagree' })[cl.review?.status] || cl.review?.status || '—')}</dd>
      <dt>Rain, annual</dt><dd>${fmt(cl.rain_annual_mm)} mm</dd>
      <dt>Rain, growing season</dt><dd>${fmt(cl.rain_gs_mm)} mm</dd>
      <dt>Köppen</dt><dd>${esc(cl.koppen)} (${esc(KOPPEN[cl.koppen] || '?')})</dd>
      <dt>Dataset</dt><dd>${esc(cl.dataset)}</dd>
      <dt>Weighting</dt><dd>${esc(cl.method?.weighting || '')}</dd>
      ${x ? `<dt>Cross-check</dt><dd>${esc(x.dataset)}: GDD ${fmt(x.gdd_winkler)}, Huglin ${fmt(x.huglin)}, rain ${fmt(x.rain_annual_mm)} mm
        (${x.flags.length ? 'disagrees' : 'agrees'})</dd>` : ''}
    </dl>
    ${flags.map(f => `<p class="flag">${esc(f)}</p>`).join('')}
    <p class="note expert-only">${esc(cl.method?.gdd || '')}. Grid values (1–4 km) do not capture slope microclimates.</p>
    ${srcList(cl.sources.concat(x ? x.sources : []))}`;
}

/** State a facing only when slopes are steep enough to matter (mean above 5°) and one direction clearly leads. */
function aspectWords(v) {
  const sh = Object.entries(v.aspect_shares_pct || {}).sort((a, b) => b[1] - a[1]);
  if (v.slope_mean_deg > 5 && sh.length && sh[0][1] >= 25 && sh[0][1] - (sh[1]?.[1] || 0) >= 8) return `mostly facing ${esc(sh[0][0])}`;
  return v.slope_mean_deg <= 5 ? 'gentle enough that no facing dominates' : 'with no dominant direction';
}
function terrainBlock(st, meta) {
  const v = st.vineyard && st.vineyard.alt_min_m != null ? st.vineyard : null;
  const asp = (s) => Object.entries(s.aspect_shares_pct).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([k, p]) => `${k} ${p}%`).join(', ');
  return `<h2>Topography</h2>
    ${v ? `<p class="beginner-only">Vines grow mostly between <b>${v.alt_p10_m}</b> and <b>${v.alt_p90_m} m</b>, on slopes averaging ${v.slope_mean_deg}°,
      ${aspectWords(v)}.</p>` : ''}
    <dl class="expert-only">
      ${v ? `<dt>Vineyards (OSM)</dt><dd>${v.alt_min_m}–${v.alt_max_m} m, p10–p90 ${v.alt_p10_m}–${v.alt_p90_m}, mean ${v.alt_mean_m} m</dd>
      <dt>Vineyard slope</dt><dd>mean ${v.slope_mean_deg}°, p90 ${v.slope_p90_deg}°</dd>
      <dt>Vineyard aspect</dt><dd>${asp(v)}</dd>
      ${v.osm ? `<dt>Parcels</dt><dd>${fmt(v.osm.features)} OSM polygons (${esc((v.osm.osm_timestamp || '').slice(0, 10))})</dd>` : ''}` : ''}
      <dt>Appellation</dt><dd>${st.alt_min_m}–${st.alt_max_m} m, mean ${st.alt_mean_m} m, slope ${st.slope_mean_deg}°</dd>
      <dt>Terrain model</dt><dd>${esc(meta.dem.product)}, ${meta.grid.res_m} m grid, vertical ×${meta.exaggeration}</dd>
      <dt>Imagery</dt><dd>Sentinel-2 L2A median of ${meta.imagery.n_used} scenes, ${esc(meta.imagery.date_range)}</dd>
    </dl>
    ${v ? '' : `<p class="note">${esc(st.vineyard?.note || 'No vineyard parcel layer for this region.')}</p>`}
    <p class="note expert-only">${esc(v ? v.scope : st.scope)}</p>`;
}

function soilBlock(soil) {
  const s = soil.summary, top = s.wrb_shares.filter(x => x.share_pct >= 1);
  return `<h2>Soil (modelled)</h2>
    <p class="beginner-only">Satellite-and-model soil map: mostly ${top.slice(0, 2).map(x => `<b><abbr title="WRB ${esc(x.class)}">${esc(wrbPlain(x.class))}</abbr></b>`).join(' and ')}.</p>
    <dl class="expert-only">
      <dt>WRB groups</dt><dd>${top.map(x => `${esc(x.class)} ${x.share_pct}%`).join(', ')}</dd>
      ${['clay', 'sand', 'silt', 'phh2o', 'soc'].map(k => s[k]?.mean != null ? `<dt>${esc(s[k].label)}</dt><dd>${s[k].mean} ${esc(s[k].unit)} (p10–p90 ${s[k].p10}–${s[k].p90}), ${esc(s[k].depth)}</dd>` : '').join('')}
    </dl>
    <p class="note">ISRIC SoilGrids is a 250 m machine-learning model. It cannot resolve terraces or the parent rock that defines many crus.</p>`;
}

function memberBlocks(id, meta) {
  const m = meta?.members?.[id];
  if (!meta) return '<p class="note">No 3D terrain baked for this region yet.</p>';
  if (!m || m.note) return `<p class="note">${esc(m?.note || 'No statistics for this appellation in this tile.')}</p>`;
  return climateBlock(m.climate) + terrainBlock(m.elevation_stats, meta) + soilBlock({ summary: m.soil_summary, legend: meta.soil.legend });
}

/** Beginner summary: what the wine is, from the record's own fields only (nothing inferred). */
function glanceBlock(r, c, gn) {
  const cl = r.classification, st = r.styles, g = r.grapes, sm = r.sommelier;
  const rows = [];
  rows.push(`<dt>What it is</dt><dd>${esc(tierLabel(cl, r.country))}${c ? ' in ' + esc(c.name) : ''}</dd>`);
  if (st?.colours?.length) rows.push(`<dt>Colour</dt><dd>${st.colours.map(x => esc(COLOUR_WORD[x] || x)).join(', ')}</dd>`);
  if (st?.types?.length) rows.push(`<dt>Wine types</dt><dd>${st.types.map(typeLabel).map(esc).join('; ')}</dd>`);
  if (st?.eu_categories?.length) rows.push(`<dt>Style</dt><dd>${st.eu_categories.map(x => esc(STYLE_WORD[x] || x)).join(', ')}</dd>`);
  const main = g?.principal?.length ? g.principal : null;
  if (main) rows.push(`<dt>Main grapes</dt><dd>${main.map(x => esc(g.spec_names?.[x] || gn[x]?.[0] || x.replace(/-/g, ' '))).join(', ')}</dd>`);
  else if (g?.permitted?.length) rows.push(`<dt>Grapes</dt><dd>${g.permitted.length} permitted (list below)</dd>`);
  return `<h2>At a glance</h2><dl>${rows.join('')}</dl>${sm?.note ? `<h2>Sommelier's note</h2><p>${esc(sm.note.beginner)}</p>` : ''}`;
}
const COLOUR_WORD = { red: 'Red', white: 'White', rose: 'Rosé', orange: 'Amber (orange)' };
/** One wine type as the specification names it: colour, then sweetness or style (e.g. "Red, naturally semi-sweet"). */
const typeLabel = t => (COLOUR_WORD[t.colour] || t.colour || '') + (t.sweetness ? ', ' + t.sweetness : '');
const STYLE_WORD = { 'Wine': 'Still wine', 'Sparkling wine': 'Sparkling wine', 'Quality sparkling wine': 'Quality sparkling wine', 'Liqueur wine': 'Fortified (liqueur) wine',
  'Wine of overripe grapes': 'Wine from overripe grapes', 'Wine from raisined grapes': 'Wine from dried grapes', 'Semi-sparkling wine': 'Semi-sparkling wine' };
/** The level as shown: France's EU PDOs all read AOC/AOP (audit E1: one term, not two); a GI known only from the UK
 *  register (Serbia, Albania) is not called PGI, which would read as an EU registration. */
export function levelLabel(cl, country) {
  if (country === 'FR' && cl.level === 'PDO' && cl.eu_type === 'PDO') return 'AOC/AOP';
  if (!cl.eu_type && /UK GI register/.test(cl.scheme || '') && (cl.level === 'PGI' || cl.level === 'PDO')) return 'Geographical indication (as protected in the UK register)';
  if (country === 'FR' && /DGC/.test(cl.level || '') && cl.national_tier) return cl.national_tier;  // audit E2: premier/grand cru climats
  if (cl.national_tier && cl.national_tier_source) return cl.national_tier;  // official national tier: IT DOCG/DOC (MASAF), AT DAC (RIS)
  return cl.level;
}
/** National quality tier where the record has one, else the EU term (PDO/PGI) as registered. */
export function tierLabel(cl, country) {
  const lv = levelLabel(cl, country);
  if (cl.national_tier_source && lv === cl.national_tier && cl.eu_type) return `${lv} (EU ${cl.eu_type})`;
  if (lv !== cl.level) return lv === 'AOC/AOP' ? 'AOC/AOP (EU protected designation of origin)' : lv;
  if (cl.national_tier) return cl.national_tier + (cl.eu_type && cl.eu_type !== cl.national_tier ? ` (EU ${cl.eu_type})` : '');
  return cl.level === 'PDO' || cl.level === 'PGI' ? `${cl.level === 'PDO' ? 'Protected designation of origin' : 'Protected geographical indication'} (${cl.level})` : cl.level;
}

let grapeNamesP = null;
const grapeNames = () => (grapeNamesP ||= getJSON('data/web/grapes.json'));

function grapeBlock(r, gn = {}) {
  const g = r.grapes, st = r.styles;
  if (!g && !st) return `<h2>Grapes, styles and rules</h2>${NO_GRAPES}`;
  return `${g ? `<h2>Permitted grapes${g.permitted ? ` (${g.permitted.length})` : ''}</h2>` : ''}
    ${g?.permitted?.length ? `<p>${g.permitted.map(x => [x, g.spec_names?.[x] || gn[x]?.[0] || x.replace(/-\d+$/, '').replace(/-/g, ' '), gn[x]?.[0]])
      .sort((a, b) => a[1].localeCompare(b[1]))
      .map(([x, n, intl]) => `<a class="link" href="#/g/${esc(x)}">${esc(n)}</a>${intl && !sameName(intl, n) ? ` <span class="src">(${esc(intl)})</span>` : ''}`).join(', ')}</p>
      ${g.spec_names ? '<p class="note">Names as written in the product specification; the international variety name follows in brackets where it differs.</p>' : ''}` : ''}
    ${g?.unresolved?.length ? `<p class="note expert-only">Not yet matched to VIVC: ${g.unresolved.map(u => esc(u.name)).join(', ')}</p>` : ''}
    ${grapeRoles(g)}
    ${g?.note && !g?.roles ? `<p class="note">${esc(g.note)}</p>` : ''}
    ${keyRules(r)}
    ${srcList((g?.sources || []).concat(st?.sources || [], g?.roles_source ? [g.roles_source] : [], st?.rules?.yields_source ? [st.rules.yields_source] : [],
      st?.rules?.irrigation_source && st.rules.irrigation_source !== st?.rules?.yields_source ? [st.rules.irrigation_source] : []))}`;
}
const wineLabel = (en, fr) => en ? en.charAt(0).toUpperCase() + en.slice(1) : `“${fr}” (as written in the cahier)`;
// principal / complementary / accessory varieties per wine, from the cahier des charges (fr_cahier_rules.py; review E3)
function grapeRoles(g) {
  if (!g?.roles?.length) return '';
  const names = l => l.map(x => x.id ? `<a class="link" href="#/g/${esc(x.id)}">${esc(x.name)}</a>` : esc(x.name)).join(', ');
  const ROLE = [['principal', 'principal'], ['complementary', 'complementary'], ['accessory', 'accessory (minor share)'], ['other', 'permitted']];
  return `<h3>Grape roles</h3><ul class="list">${g.roles.map(x => `<li><b>${esc(wineLabel(x.wine_en, x.wine))}</b>: ${ROLE.filter(([k]) => x[k]?.length)
    .map(([k, lab]) => `${lab} ${names(x[k])}`).join('; ')}</li>`).join('')}</ul>
    ${g.roles_not_in_version?.length ? `<p class="note">Also permitted (role not read from this cahier): ${g.roles_not_in_version.map(id => `<a class="link" href="#/g/${esc(id)}">${esc(g.spec_names?.[id] || id.replace(/-\d+$/, '').replace(/-/g, ' '))}</a>`).join(', ')}.</p>` : ''}
    <p class="note">As the cahier des charges${g.roles_version ? ` homologated on ${esc(g.roles_version)}` : ''} lists them; later amendments may differ. Accessory varieties may only make up a minor share of the vineyard or blend.</p>
    ${g.proportion_rules ? `<p class="note expert-only">Proportion rules, in the cahier's French: ${esc(g.proportion_rules.text)}</p>` : ''}`;
}
function yieldRows(ru) {
  return `<dt>Yield</dt><dd>${ru.yields.map(y => `${esc(wineLabel(y.wine_en, y.wine))}: ${y.base_hl_ha} hl/ha${y.ceiling_hl_ha !== y.base_hl_ha ? `, ceiling ${y.ceiling_hl_ha}` : ' (no higher ceiling)'}`).join('; ')}
    <span class="src">Base yield (rendement) and ceiling (rendement butoir) from the cahier des charges${ru.yields_source?.note ? '. ' + esc(ru.yields_source.note) : ''}</span></dd>`;
}

function keyRules(r) {
  const st = r.styles, ru = st?.rules || {};
  const rows = `${st?.eu_categories?.length ? `<dt>EU categories</dt><dd>${st.eu_categories.map(esc).join(', ')}</dd>` : ''}
      ${ru.yields?.length ? yieldRows(ru) : ru.max_yield_hl_ha != null ? `<dt>Maximum yield</dt><dd>${ru.max_yield_hl_ha} hl/ha${ru.max_yield_kg_ha ? ` (${ru.max_yield_kg_ha} kg/ha)` : ''}${ru.note ? '' : ' <span class="src">highest limit in the specification; a colour or wine type may have a lower one</span>'}</dd>`
        : ru.max_yield_kg_ha != null ? `<dt>Maximum yield</dt><dd>${ru.max_yield_kg_ha.toLocaleString('en')} kg of grapes/ha</dd>` : ''}
      ${ru.min_planting_density_vines_ha != null ? `<dt>Minimum density</dt><dd>${ru.min_planting_density_vines_ha} vines/ha</dd>` : ''}
      ${ru.max_yield_by_variety?.length ? `<dt>Maximum yield</dt><dd>${ru.max_yield_by_variety.map(v => `${esc(v.variety)} ${v.kg_ha.toLocaleString('en')} kg/ha`).join('; ')}</dd>` : ''}
      ${ru.max_wine_l_per_t != null ? `<dt>Maximum wine</dt><dd>${ru.max_wine_l_per_t} litres per tonne of grapes</dd>` : ''}
      ${ru.max_wine_l_per_ha != null ? `<dt>Maximum wine</dt><dd>${ru.max_wine_l_per_ha.toLocaleString('en')} litres per hectare</dd>` : ''}
      ${st?.types?.some(t => t.sugar) ? `<dt>Sugar in the wine</dt><dd>${st.types.filter(t => t.sugar).map(t => `${esc(typeLabel(t))}: ${esc(t.sugar)}`).join('; ')}</dd>` : ''}
      ${typeof ru.min_alcohol === 'string' ? `<dt>Minimum alcohol</dt><dd>${esc(ru.min_alcohol)}</dd>` : ''}
      ${ru.method ? `<dt>Winemaking</dt><dd>${esc(ru.method)}</dd>` : ''}
      ${ru.irrigation ? `<dt>Irrigation</dt><dd>${esc(irrigationText(ru.irrigation, r.country))}</dd>` : ''}`;
  return rows.trim() ? `<h2>Key rules</h2><dl>${rows}</dl>` : '';
}

function contentBlocks(r, opt = {}) {
  const out = [];
  const off = opt.official !== false, somm = opt.somm !== false;
  const so = r.soil, cl = r.climate, tp = r.topography, hi = r.history, hl = r.highlights, sm = r.sommelier, ru = r.styles?.rules;
  const ot = r.official_texts;
  if (off && ot?.wine) out.push(`<h2>The wine (official description)</h2>${officialText(ot.wine)}`);
  if (off && ot?.link) out.push(`<h2>Link to the place: history and land (official)</h2>${officialText(ot.link)}`);
  if (opt.only) return out.join('');
  if (somm && sm?.note) out.push(`<h2>Sommelier's note</h2><p class="beginner-only">${esc(sm.note.beginner)}</p><p class="expert-only">${esc(sm.note.expert)}</p>`);
  if (so?.main) out.push(`<h2>Soils and geology</h2><ul class="list">${[...so.main, ...(so.secondary || [])].map(u =>
      `<li><b>${esc(u.plain)}</b>${u.geological_age ? ` · ${esc(u.geological_age)}` : ''}${u.origin ? `<span class="expert-only">${esc(u.origin)}</span>` : ''}</li>`).join('')}</ul>
      ${so.drainage_note ? `<p class="note">${esc(so.drainage_note)}</p>` : ''}${srcList(so.sources)}`);
  if (cl?.official_reference) {
    const o = cl.official_reference;
    out.push(`<h2>Climate (official description)</h2><dl>
      ${o.type ? `<dt>Type</dt><dd>${esc(o.type)}</dd>` : ''}
      ${o.growing_season_mean_c != null ? `<dt>Growing-season mean</dt><dd>${o.growing_season_mean_c} °C</dd>` : ''}
      ${o.annual_mean_c != null ? `<dt>Annual mean</dt><dd>${o.annual_mean_c} °C</dd>` : ''}
      ${o.annual_mean_c_range ? `<dt>Annual mean</dt><dd>${o.annual_mean_c_range.join('–')} °C</dd>` : ''}
      ${o.rain_annual_mm != null ? `<dt>Rain</dt><dd>${o.rain_annual_mm} mm</dd>` : ''}
      ${o.rain_annual_mm_range ? `<dt>Rain</dt><dd>${o.rain_annual_mm_range.join('–')} mm (${esc(o.rain_note || '')})</dd>` : ''}
      ${o.gdd_by_site ? `<dt>Degree-days</dt><dd>${Object.entries(o.gdd_by_site).map(([k, v]) => `${esc(k)} ${v}`).join(', ')}</dd>` : ''}</dl>
      ${o.note ? `<p class="note">${esc(o.note)}</p>` : ''}${o.gdd_note ? `<p class="note">${esc(o.gdd_note)}</p>` : ''}
      ${cl.influences?.length ? `<p>Influences: ${cl.influences.map(esc).join('; ')}</p>` : ''}
      ${cl.review_note ? `<p class="flag expert-only">${esc(cl.review_note)}</p>` : ''}${srcList(cl.sources)}`);
  }
  if (tp && (tp.alt_min_m != null || tp.terracing || tp.units)) out.push(`<h2>Topography (official description)</h2>
      ${tp.alt_min_m != null ? `<p>Vineyards at ${tp.alt_min_m}–${tp.alt_max_m} m${tp.alt_mean_m ? `, average ${tp.alt_mean_m} m` : ''}.</p>` : ''}
      ${tp.aspect_note ? `<p>${esc(tp.aspect_note)}</p>` : ''}${tp.note ? `<p>${esc(tp.note)}</p>` : ''}
      ${tp.units ? `<p class="expert-only">Landscape units: ${tp.units.map(esc).join('; ')}</p>` : ''}
      ${tp.terracing ? `<ul class="list">${tp.terracing.map(x => `<li><b>${esc(x.name)}</b>: ${esc(x.note)}</li>`).join('')}</ul>` : ''}
      ${tp.named_areas ? `<p class="expert-only">Named areas: ${tp.named_areas.map(esc).join(', ')}. ${esc(tp.named_areas_note || '')}</p>` : ''}${srcList(tp.sources)}`);
  if (ru && (ru.must_weight || ru.ageing || ru.enrichment || ru.note)) out.push(`<h2>Rules in detail</h2>
      ${ru.must_weight ? `<dl>${ru.must_weight.map(m => `<dt>${esc(m.term)}</dt><dd>≥ ${m.value}${m.unit === 'Oechsle' || m.unit === 'KMW' || m.unit === 'Baume' ? '° ' : ' '}${esc(m.unit)}</dd>`).join('')}</dl>` : ''}
      ${ru.ageing ? `<dl>${ru.ageing.map(m => `<dt>${esc(m.term)}</dt><dd>${esc(m.rule)}</dd>`).join('')}</dl>` : ''}
      ${[['enrichment', 'Enrichment'], ['sweetening', 'Sweetening'], ['prohibited_for_praedikat', 'Not allowed for Prädikatswein'],
         ['blending', 'Blending'], ['min_alcohol_detail', 'Minimum alcohol'], ['harvest', 'Harvest'],
         ['varieties_note', 'Variety list changes'], ['single_vineyard', 'Single-vineyard wines'], ['vineyard_practice', 'Vineyard rules'], ['note', 'Note']].filter(([k]) => ru[k])
         .map(([k, lbl]) => `<p class="expert-only"><b>${lbl}:</b> ${esc(ru[k])}</p>`).join('')}`);
  if (sm?.label_terms?.length) out.push(`<h2>Label decoder</h2><dl>${sm.label_terms.map(t => `<dt lang="${esc(t.lang || '')}">${esc(t.term)}</dt><dd>${t.en && t.en.toLowerCase() !== t.term.toLowerCase() ? esc(t.en) + ': ' : ''}${esc(t.meaning)}</dd>`).join('')}</dl>`);
  if (sm?.tasting) {
    const t = sm.tasting, nose = [...(t.nose?.primary || []), ...(t.nose?.tertiary || [])];
    out.push(`<h2>Typical wine (official description)</h2>${nose.length ? `<p>${nose.map(esc).join('; ')}.</p>` : ''}${t.quality_readiness ? `<p>${esc(t.quality_readiness)}</p>` : ''}`);
  }
  if (sm?.service && (sm.service.windows?.length || sm.service.temp_c || sm.service.glass || sm.service.decant_minutes != null)) {
    const sv = sm.service, TIER = { entry: 'Entry level', village_regional: 'Village / regional', premier_grand_top: 'Premier, grand cru or top' };
    out.push(`<h2>Service</h2><dl>${sv.temp_c ? `<dt>Serving temperature</dt><dd>${sv.temp_c[0]}–${sv.temp_c[1]} °C</dd>` : ''}
      ${sv.glass ? `<dt>Glass</dt><dd>${esc(sv.glass)}</dd>` : ''}${sv.decant_minutes != null ? `<dt>Decant</dt><dd>${sv.decant_minutes} min</dd>` : ''}
      ${(sv.windows || []).map(w => `<dt>Drinking window: ${esc(TIER[w.tier] || w.tier)}</dt><dd>${/^[\d\s–-]+$/.test(w.years) ? esc(w.years) + ' years' : esc(w.years)}</dd>`).join('')}</dl>`);
  }
  if (sm?.winemaking?.length) out.push(`<h2>Winemaking</h2><ul class="list">${sm.winemaking.map(w => `<li><b>${esc(w.method)}</b>: ${esc(w.note)}</li>`).join('')}</ul>`);
  if (sm) out.push(srcList(sm.sources));
  if (hi) out.push(`<h2>History</h2><p>${esc(hi.text)}</p>${hi.key_dates ? `<ul class="list">${hi.key_dates.map(k => `<li><b>${k.year}</b> ${esc(k.event)}</li>`).join('')}</ul>` : ''}
      ${hi.expert_note ? `<p class="note expert-only">${esc(hi.expert_note)}</p>` : ''}${srcList(hi.sources)}`);
  if (hl) out.push(`<h2>Highlights</h2><p>${(hl.styles || []).map(esc).join('; ')}</p>${hl.note ? `<p class="note">${esc(hl.note)}</p>` : ''}`);
  if (!out.length) return opt.official === false && (ot?.wine || ot?.link) ? '' : `<h2>The wine and the place</h2>${NO_TEXT}`;
  const missing = r.completeness?.missing || [];
  if (r.completeness?.expert_reviewed) out.push(`<p class="note">Reviewed by the lead wine authority on ${esc(r.completeness.reviewed_on)}. Still to add: ${missing.map(esc).join('; ')}.</p>`);
  return out.join('');
}

export async function regionSheet(id, meta) {
  const [r, rs, cs, gn] = await Promise.all([getJSON(`data/regions/${id}.json`), regions(), countries(), grapeNames()]);
  const c = cs.find(x => x.iso === r.country);
  const cl = r.classification;
  const name = r.name.translit || r.name.local;
  const kids = rs.filter(x => x.parent === id), parent = r.parent ? rs.find(x => x.id === r.parent) : null;
  const loc = r.location || {};
  return `<h1>${esc(name)}</h1>
    <p class="sub">${r.name.translit ? esc(r.name.local) + ' · ' : r.name.en && !sameName(r.name.en, name) ? esc(r.name.en) + ' · ' : ''}${esc(levelLabel(cl, r.country))} · <a class="link" href="#/c/${esc(r.country)}">${esc(c?.name || r.country)}</a>
      ${r.name.alt?.length ? '<br>Also: ' + r.name.alt.map(esc).join(', ') : ''}</p>
    <div class="tags">${cl.register_id ? `<span class="tag">${esc(cl.register_id)}</span>` : ''}<span class="tag">${esc(statusLabel(cl.status))}</span>
      ${cl.eu_protection_date ? `<span class="tag">EU protection ${esc(cl.eu_protection_date)}</span>` : ''}
      ${loc.boundary_source_tier ? `<span class="tag ${loc.boundary_source_tier === 'official' ? '' : 'warn'}">boundary: ${esc(loc.boundary_source_tier.replace('_', ' '))}</span>` : '<span class="tag warn">no boundary yet</span>'}</div>
    ${r.political_note ? `<p class="note">${esc(r.political_note)}</p>` : ''}
    ${cl.status === 'unregulated' && cl.status_note ? `<p class="note">${esc(cl.status_note)}</p>` : ''}
    ${loc.boundary_note ? `<p class="note">${esc(loc.boundary_note)}</p>` : ''}
    ${loc.boundary_warning ? `<p class="flag">${esc(loc.boundary_warning)}</p>` : ''}
    ${parent ? `<p>Part of ${regionButton(parent)}</p>` : ''}
    ${kids.length ? `<h2>Sub-regions</h2>${kids.map(k => regionButton(k)).join('')}` : ''}
    ${cl.climats?.length ? `<h2>Premier cru climats (${cl.climats.length})</h2><p>${cl.climats.map(x => x.region ? `<a class="link" href="#/r/${esc(x.region)}">${esc(x.name)}</a>` : esc(x.name)).join(', ')}</p>
      <p class="note">Linked names have their own page with INAO's parcel boundary; the others are named in INAO's register but have no separate boundary here yet.</p>${srcList(cl.climats_sources)}` : ''}
    ${cl.tier_note ? `<p class="note expert-only">${esc(cl.tier_note)}</p>${cl.national_tier_source ? `<div class="expert-only">${srcList([cl.national_tier_source])}</div>` : ''}` : ''}
    ${cl.label_term ? `<p class="note">${esc(cl.label_term.note)}</p><div class="expert-only">${srcList(cl.label_term.sources)}</div>` : ''}
    ${cl.name_check ? `<p class="note expert-only">${esc(cl.name_check)}</p>${srcList([cl.name_check_source])}` : ''}
    <div class="beginner-only">
      ${glanceBlock(r, c, gn)}
      ${grapeBlock(r, gn)}
      ${contentBlocks(r, { official: false, somm: false })}
      ${meta ? `<details class="fold"><summary>Show the data (modelled climate, terrain and soil)</summary>${memberBlocks(id, meta)}</details>` : memberBlocks(id, meta)}
      ${r.official_texts?.wine || r.official_texts?.link ? `<details class="fold"><summary>Show the official text</summary>${contentBlocks(r, { official: true, only: true })}</details>` : ''}
    </div>
    <div class="expert-only">
      ${memberBlocks(id, meta)}
      ${grapeBlock(r, gn)}
      ${contentBlocks(r)}
    </div>
    <h2>Identity sources</h2>${srcList(r.identity_sources)}
    ${meta ? srcList(meta.sources) : ''}
    <p class="note expert-only">National creation date: ${cl.year_created?.value ?? 'not yet sourced'}${cl.year_created?.note ? ' (' + esc(cl.year_created.note) + ')' : ''}.</p>`;
}

/** Appellations permitting a grape, grouped by country name with counts; the grape's home country first, then by size.
 *  Each group is folded; long groups show the first 30 and keep the rest behind "Show all". */
async function regionLinks(ids, home) {
  const [rs, cs] = await Promise.all([regions(), countries()]);
  const by = new Map(rs.map(r => [r.id, r])), cname = new Map(cs.map(c => [c.iso, c.name]));
  const groups = {};
  for (const id of ids) { const r = by.get(id); if (r) (groups[r.c] ||= []).push(r); }
  const homeIso = home ? cs.find(c => c.name.toLowerCase() === home.toLowerCase())?.iso : null;
  const link = r => `<a class="link" href="#/r/${esc(r.id)}">${esc(r.tr || r.local)}</a>`;
  return Object.entries(groups).sort((a, b) => (b[0] === homeIso) - (a[0] === homeIso) || b[1].length - a[1].length).map(([c, list], i) => {
    list.sort((a, b) => (a.tr || a.local).localeCompare(b.tr || b.local));
    const head = list.slice(0, 30), rest = list.slice(30);
    return `<details class="fold"${i === 0 ? ' open' : ''}><summary>${esc(cname.get(c) || c)} (${list.length})${c === homeIso ? ' · home country' : ''}</summary>
      <p>${head.map(link).join(', ')}</p>
      ${rest.length ? `<details class="more"><summary>Show all ${list.length}</summary><p>${rest.map(link).join(', ')}</p></details>` : ''}</details>`;
  }).join('');
}
const titleCase = n => /[a-z]/.test(n) ? n : n.toLowerCase().replace(/(^|[\s\-'’(.])(\p{L})/gu, (m, a, b) => a + b.toUpperCase());

const SKIN_WORD = { blanc: 'white (blanc)', noir: 'black (noir)', rouge: 'red (rouge)', rose: 'pink (rose)', gris: 'grey (gris)' };
function grapePic(p, name, colour, search) {
  if (!p) {
    // Owner's decision (12 Dec 2026): where no photo or drawing of the variety itself exists, show a drawing in the
    // variety's berry colour from VIVC, labelled as an illustration. VIVC gives no bunch shape, so the shape is standard.
    const none = `No freely licensed picture of ${esc(name)} has been found yet.`;
    // 12 Dec 2026: the grapes still without a colour were searched again; say where, so the gap is not a guess.
    if (!SKIN_WORD[colour]) return `<p class="note grape-nopic">${none}${search ? ` No source gives its berry colour either (checked ${esc(search.accessed)}: ${search.checked.map(esc).join('; ')}), so there is no colour drawing.` : ''}</p>`;
    return `<figure class="grape-pic colour-drawing"><img src="app/img/cluster-${colour}.svg" width="480" height="520"
        alt="Illustration of a grape bunch in ${SKIN_WORD[colour]} berry colour, not a photo of ${esc(name)}">
      <figcaption>Illustration, not a photo: berry colour of ${esc(name)} from VIVC, ${SKIN_WORD[colour]}; standard bunch shape. ${none}</figcaption></figure>`;
  }
  const what = p.kind === 'illustration' ? 'Illustration' : 'Photo';
  const lic = p.licence_url ? `<a href="${esc(p.licence_url)}" rel="license noopener" target="_blank">${esc(p.licence)}</a>` : esc(p.licence);
  return `<figure class="grape-pic"><img src="${esc(p.src)}" srcset="${esc(p.src)} 1x, ${esc(p.src2x)} 2x" width="${p.w}" height="${p.h}"
      loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.closest('figure').hidden=true"
      alt="${esc(what)} of ${esc(name)} grapes">
    <figcaption>${p.via?.startsWith('JKI') ? 'Reference photo (JKI grapevine collection)' : p.via?.startsWith('Viala') ? 'Plate from Viala &amp; Vermorel, <i>Ampélographie</i>' : what}: ${esc(p.title)}${p.author ? ` · ${esc(p.author)}` : ''} · ${lic} ·
      <a href="${esc(p.source_url)}" target="_blank" rel="noopener">Wikimedia Commons</a></figcaption></figure>`;
}

// same rule as bucket() in pipeline/src/grape_images.py
const grapeBucket = id => (/^[a-z]/.test(id) ? id[0] : '_');

export async function grapeSheet(id) {
  const g = await getJSON(`data/grapes/${id}.json`);
  const o = g.origin;
  const syn = g.synonyms.filter(s => s.search !== false), conf = g.synonyms.filter(s => s.search === false);
  const pics = await getJSON(`data/web/grape_images/${grapeBucket(id)}.json`).catch(() => ({})); // one small file per first letter (audit 12)
  return `<h1>${esc(g.display_name)}</h1><p class="sub">VIVC prime name ${esc(titleCase(g.prime_name))} · VIVC ${g.vivc}</p>
    ${grapePic(pics[id], g.display_name, g.berry_colour, g.berry_colour_search)}
    <div class="tags"><span class="tag">${esc(g.berry_colour || 'colour ?')}</span><span class="tag">${esc(g.species_class || 'species ?')}</span>
      ${g.utilization ? `<span class="tag">${esc(g.utilization.toLowerCase())}</span>` : ''}</div>
    <h2>Origin</h2>
    <dl><dt>Country/area</dt><dd>${esc(o.country ? o.country.charAt(0) + o.country.slice(1).toLowerCase() : 'not recorded')}</dd>
      ${o.parents?.length ? `<dt>Parents (DNA)</dt><dd>${o.parents.map(x => esc(titleCase(x))).join(' × ')}</dd>` : ''}
      ${o.pedigree_as_given ? `<dt>Pedigree as given</dt><dd>${esc(o.pedigree_as_given)}</dd>` : ''}
      ${o.breeder ? `<dt>Breeder</dt><dd>${esc(o.breeder)}</dd>` : ''}${o.year_crossed ? `<dt>Crossed</dt><dd>${o.year_crossed}</dd>` : ''}</dl>
    <h2>Synonyms (${syn.length})</h2>
    <p class="note">From VIVC, not yet curated by the lead wine authority.</p>
    <p class="beginner-only">${syn.slice(0, 12).map(s => esc(titleCase(s.name))).join(', ')}${syn.length > 12 ? '…' : ''}</p>
    <p class="expert-only">${syn.map(s => esc(titleCase(s.name))).join(', ')}</p>
    ${conf.length ? `<p class="flag expert-only">Excluded from search (name of a different variety in VIVC): ${conf.map(s => esc(titleCase(s.name))).join(', ')}</p>` : ''}
    <h2>Where it grows (${g.regions.length} appellations permit it)</h2>
    ${g.regions.length ? (await regionLinks(g.regions, o.country)) : '<p class="note">No appellation in the loaded registers lists this variety yet.</p>'}
    <p class="note">From the permitted-variety lists of product specifications: EU PDOs (Candiago et al. 2022) and PGIs (main varieties in their eAmbrosia single documents), Georgia (National Wine Agency), Moldova (AGEPI) and Brazil (INPI Cadernos); premiers crus and other French named units take their appellation's list.</p>
    ${srcList(g.identity_sources)}`;
}

export function legendHTML(layers, meta) {
  if (layers.soil) return '<b>Soil (SoilGrids WRB)</b>' + meta.soil.legend.map(l => `<div class="row"><i style="background:${esc(l.color)}"></i>${esc(l.class)}</div>`).join('');
  if (layers.slope) return '<b>Slope</b>' + SLOPE_STOPS.map(([d, c]) => `<div class="row"><i style="background:rgb(${c})"></i>${d}°+</div>`).join('');
  if (layers.aspect) return '<b>Aspect (facing)</b>' + Object.entries(ASPECT_COLS).map(([k, c]) => `<div class="row"><i style="background:rgb(${c})"></i>${k}</div>`).join('') +
    '<div class="row"><i style="background:rgb(200,200,200)"></i>flat (&lt;2°)</div>';
  if (layers.vineyards && meta.files.vineyards) return '<div class="row"><i style="background:#c58be0"></i>Vineyards (OpenStreetMap)</div><div class="row"><i style="background:#f2c862"></i>Appellation boundary</div>';
  return '<div class="row"><i style="background:#f2c862"></i>Appellation boundary</div>';
}

/** Release shown in Settings; keep equal to VERSION in sw.js (tests/version.mjs checks it). */
export const APP_VERSION = 'ta-v8-11';

export function aboutHTML(themePref = 'system') {
  const seg = [['system', 'System'], ['light', 'Light'], ['dark', 'Dark']]
    .map(([k, l]) => `<button role="radio" aria-checked="${k === themePref}" data-theme-pref="${k}">${l}</button>`).join('');
  return `<h1 id="about-title">Settings</h1>
  <h2 id="appearance-label">Appearance</h2>
  <div class="seg" role="radiogroup" aria-labelledby="appearance-label">${seg}</div>
  <p class="src">System follows your device's light or dark setting.</p>
  <h2>Help</h2>
  <div class="btn-row"><button class="btn" data-guide="tour">Show the quick tour</button><a class="btn" href="#/help" data-guide="full" style="display:inline-grid;place-items:center;text-decoration:none;color:inherit">Full guide</a></div>
  <h2>About Terroir Atlas</h2>
  <p>The world's wine regions on real terrain: Copernicus elevation under Sentinel-2 true-colour imagery. Every fact links to its source.
  The United States, Spain, Australia and Israel are excluded by project rule; grapes that originate there still appear with their true origin.</p>
  <h2>Data and licences</h2><ul class="list">
  <li>Copernicus DEM GLO-30/GLO-90 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA.</li>
  <li>Contains modified Copernicus Sentinel data (Sentinel-2 L2A), via Earth Search (Element 84) on AWS Open Data.</li>
  <li>Globe: NASA Earth Observatory, Blue Marble Next Generation (Reto Stöckli), public domain.</li>
  <li>ISRIC SoilGrids 2.0 (CC BY 4.0).</li>
  <li>Climate: TerraClimate (Abatzoglou et al. 2018, CC0); CHELSA V2.1 (Karger et al. 2017, CC BY 4.0).</li>
  <li>Vineyard parcels © OpenStreetMap contributors, ODbL 1.0.</li>
  <li>Appellations: European Commission eAmbrosia; EU PDO boundaries from Candiago et al. 2022 (Sci Data, CC0); IPONZ New Zealand GI register and boundary data.</li>
  <li>Statistics: OIV (International Organisation of Vine and Wine).</li>
  <li>Grapes: VIVC, Vitis International Variety Catalogue (JKI Geilweilerhof).</li>
  <li>Country borders: Natural Earth (public domain); Eurostat GISCO for checks. Names: Wikidata (CC0).</li>
  <li>National registers and boundaries: Chile, Decreto 464 and Biblioteca del Congreso Nacional (BCN) administrative limits; Argentina, INV and
  Instituto Geográfico Nacional (IGN) departments and BAHRA localities; Switzerland, Federal Office for Agriculture (BLW) AOC directory and
  swisstopo swissBOUNDARIES3D; Georgia, National Wine Agency product specifications; Moldova, AGEPI register of appellations and geographical indications; South Africa, Wine of Origin production areas (February 2026) as published by Wines of South Africa (WOSA);
  village locations from GeoNames (CC BY 4.0) and districts from Natural Earth; United Kingdom GI register for other origins.</li>
  <li>Grape pictures: Wikimedia Commons, each under the free licence named in its caption (public domain, CC0, CC BY or CC BY-SA);
  images found through Wikidata (CC0) and loaded from Wikimedia's servers when you open a grape. Some are reference photos from the JKI grapevine collection (VIVC); many are plates from Viala &amp; Vermorel, <i>Ampélographie</i> (1901–1910, public domain); a few are the Kreuzers' ampelographic drawings or USDA pomological watercolours (public domain).
  Every picture was checked by eye. Where no free picture of the variety itself exists, a drawing made for this app (CC0) shows
  a standard bunch in the berry colour VIVC gives, captioned as an illustration.</li></ul>
  <p class="note">Boundaries marked "scholarly municipal" are reconstructed from municipality lists and can be larger than the legal area.
  Climate values describe 1–4 km grid cells, not individual slopes.</p>
  <p class="src" id="app-version">Version ${APP_VERSION}</p>`;
}
