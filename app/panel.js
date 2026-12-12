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

let regionsP = null;
const regions = () => (regionsP ||= getJSON('data/web/regions.json'));
const countries = () => getJSON('data/web/countries.json');

function regionButton(r, cname) {
  const n = r.tr || r.local;
  return `<button class="rowbtn" data-go="#/r/${esc(r.id)}">${esc(n)}${r.tr ? ` <span class="src">${esc(r.local)}</span>` : r.en && r.en !== n ? ` <span class="src">${esc(r.en)}</span>` : ''}
    <span class="src"> · ${esc(r.lvl)}${r.st !== 'registered' ? ' (' + esc(r.st) + ')' : ''}${cname ? ' · ' + esc(cname) : ''}${r.tile ? ' · 3D terrain' : ''}</span></button>`;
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

function climateBlock(cl) {
  const x = cl.cross_check;
  const flags = [...(cl.review?.notes || [])];
  return `<h2>Climate (${esc(cl.period || '')})</h2>
    <p class="beginner-only">Growing-season average <b>${cl.gst_c} °C</b>; heat summation (Winkler) <b>${fmt(cl.gdd_winkler)}</b> degree-days;
      about <b>${fmt(cl.rain_annual_mm)} mm</b> of rain a year, ${fmt(cl.rain_gs_mm)} mm of it in the growing season. Climate type ${esc(cl.koppen)}.</p>
    <dl class="expert-only">
      <dt>Growing-season mean</dt><dd>${cl.gst_c} °C (σ ${cl.interannual_sd?.gst_c ?? '—'})</dd>
      <dt>Winkler GDD</dt><dd>${fmt(cl.gdd_winkler)} (σ ${fmt(cl.interannual_sd?.gdd_winkler)})</dd>
      <dt>Huglin index</dt><dd>${fmt(cl.huglin)} (σ ${fmt(cl.interannual_sd?.huglin)})</dd>
      <dt>Rain, annual</dt><dd>${fmt(cl.rain_annual_mm)} mm</dd>
      <dt>Rain, growing season</dt><dd>${fmt(cl.rain_gs_mm)} mm</dd>
      <dt>Köppen</dt><dd>${esc(cl.koppen)}</dd>
      <dt>Dataset</dt><dd>${esc(cl.dataset)}</dd>
      <dt>Weighting</dt><dd>${esc(cl.method?.weighting || '')}</dd>
      ${x ? `<dt>Cross-check</dt><dd>${esc(x.dataset)}: GDD ${fmt(x.gdd_winkler)}, Huglin ${fmt(x.huglin)}, rain ${fmt(x.rain_annual_mm)} mm
        (${x.flags.length ? 'disagrees' : 'agrees'})</dd>` : ''}
    </dl>
    ${flags.map(f => `<p class="flag">${esc(f)}</p>`).join('')}
    <p class="note expert-only">${esc(cl.method?.gdd || '')}. Grid values (1–4 km) do not capture slope microclimates.</p>
    ${srcList(cl.sources.concat(x ? x.sources : []))}`;
}

function terrainBlock(st, meta) {
  const v = st.vineyard && st.vineyard.alt_min_m != null ? st.vineyard : null;
  const asp = (s) => Object.entries(s.aspect_shares_pct).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([k, p]) => `${k} ${p}%`).join(', ');
  return `<h2>Topography</h2>
    ${v ? `<p class="beginner-only">Vines grow mostly between <b>${v.alt_p10_m}</b> and <b>${v.alt_p90_m} m</b>, on slopes averaging ${v.slope_mean_deg}°,
      mostly facing ${esc(v.aspect_main)}.</p>` : ''}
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
    <p class="beginner-only">Satellite-and-model soil map: mostly ${top.slice(0, 2).map(x => `<b>${esc(x.class)}</b>`).join(' and ')}.
      Local vineyard soils (for example slate, schist or terraces) need a geological source, which is not loaded yet.</p>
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
  rows.push(`<dt>What it is</dt><dd>${esc(tierLabel(cl))}${c ? ' in ' + esc(c.name) : ''}</dd>`);
  if (st?.colours?.length) rows.push(`<dt>Colour</dt><dd>${st.colours.map(esc).join(', ')}</dd>`);
  if (st?.eu_categories?.length) rows.push(`<dt>Style</dt><dd>${st.eu_categories.map(x => esc(STYLE_WORD[x] || x)).join(', ')}</dd>`);
  const main = g?.principal?.length ? g.principal : null;
  if (main) rows.push(`<dt>Main grapes</dt><dd>${main.map(x => esc(gn[x]?.[0] || x.replace(/-/g, ' '))).join(', ')}</dd>`);
  else if (g?.permitted?.length) rows.push(`<dt>Grapes</dt><dd>${g.permitted.length} permitted (list below)</dd>`);
  return `<h2>At a glance</h2><dl>${rows.join('')}</dl>${sm?.note ? `<h2>Sommelier's note</h2><p>${esc(sm.note.beginner)}</p>` : ''}`;
}
const STYLE_WORD = { 'Wine': 'Still wine', 'Sparkling wine': 'Sparkling wine', 'Quality sparkling wine': 'Quality sparkling wine', 'Liqueur wine': 'Fortified (liqueur) wine',
  'Wine of overripe grapes': 'Wine from overripe grapes', 'Wine from raisined grapes': 'Wine from dried grapes', 'Semi-sparkling wine': 'Semi-sparkling wine' };
/** National quality tier where the record has one, else the EU term (PDO/PGI) as registered. */
export function tierLabel(cl) {
  if (cl.national_tier) return cl.national_tier + (cl.eu_type && cl.eu_type !== cl.national_tier ? ` (EU ${cl.eu_type})` : '');
  return cl.level === 'PDO' || cl.level === 'PGI' ? `${cl.level === 'PDO' ? 'Protected designation of origin' : 'Protected geographical indication'} (${cl.level})` : cl.level;
}

let grapeNamesP = null;
const grapeNames = () => (grapeNamesP ||= getJSON('data/web/grapes.json'));

function grapeBlock(r, gn = {}) {
  const g = r.grapes, st = r.styles;
  if (!g && !st) return `<h2>Grapes, styles and rules</h2>${NO_GRAPES}`;
  const ru = st?.rules || {};
  return `${g ? `<h2>Permitted grapes${g.permitted ? ` (${g.permitted.length})` : ''}</h2>` : ''}
    ${g?.permitted?.length ? `<p>${g.permitted.map(x => [x, gn[x]?.[0] || x.replace(/-/g, ' ')]).sort((a, b) => a[1].localeCompare(b[1]))
      .map(([x, n]) => `<a class="link" href="#/g/${esc(x)}">${esc(n)}</a>`).join(', ')}</p>` : ''}
    ${g?.unresolved?.length ? `<p class="note expert-only">Not yet matched to VIVC: ${g.unresolved.map(u => esc(u.name)).join(', ')}</p>` : ''}
    ${g?.note ? `<p class="note">${esc(g.note)}</p>` : ''}
    <h2>Key rules</h2><dl>
      ${st?.eu_categories?.length ? `<dt>EU categories</dt><dd>${st.eu_categories.map(esc).join(', ')}</dd>` : ''}
      ${ru.max_yield_hl_ha != null ? `<dt>Maximum yield</dt><dd>${ru.max_yield_hl_ha} hl/ha${ru.max_yield_kg_ha ? ` (${ru.max_yield_kg_ha} kg/ha)` : ''}</dd>`
        : ru.max_yield_kg_ha != null ? `<dt>Maximum yield</dt><dd>${ru.max_yield_kg_ha.toLocaleString('en')} kg of grapes/ha</dd>` : ''}
      ${ru.min_planting_density_vines_ha != null ? `<dt>Minimum density</dt><dd>${ru.min_planting_density_vines_ha} vines/ha</dd>` : ''}
      ${ru.irrigation ? `<dt>Irrigation</dt><dd>${esc(ru.irrigation)}</dd>` : ''}</dl>
    ${srcList((g?.sources || []).concat(st?.sources || []))}`;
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
    <p class="sub">${r.name.translit ? esc(r.name.local) + ' · ' : r.name.en && r.name.en !== name ? esc(r.name.en) + ' · ' : ''}${esc(cl.level)} · <a class="link" href="#/c/${esc(r.country)}">${esc(c?.name || r.country)}</a>
      ${r.name.alt?.length ? '<br>Also: ' + r.name.alt.map(esc).join(', ') : ''}</p>
    <div class="tags">${cl.register_id ? `<span class="tag">${esc(cl.register_id)}</span>` : ''}<span class="tag">${esc(cl.status)}</span>
      ${cl.eu_protection_date ? `<span class="tag">EU protection ${esc(cl.eu_protection_date)}</span>` : ''}
      ${loc.boundary_source_tier ? `<span class="tag ${loc.boundary_source_tier === 'official' ? '' : 'warn'}">boundary: ${esc(loc.boundary_source_tier.replace('_', ' '))}</span>` : '<span class="tag warn">no boundary yet</span>'}</div>
    ${r.political_note ? `<p class="note">${esc(r.political_note)}</p>` : ''}
    ${cl.status === 'unregulated' && cl.status_note ? `<p class="note">${esc(cl.status_note)}</p>` : ''}
    ${loc.boundary_note ? `<p class="note">${esc(loc.boundary_note)}</p>` : ''}
    ${parent ? `<p>Part of ${regionButton(parent)}</p>` : ''}
    ${kids.length ? `<h2>Sub-regions</h2>${kids.map(k => regionButton(k)).join('')}` : ''}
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

async function regionLinks(ids) {
  const rs = await regions();
  const by = new Map(rs.map(r => [r.id, r]));
  const groups = {};
  for (const id of ids) { const r = by.get(id); if (r) (groups[r.c] ||= []).push(r); }
  return Object.entries(groups).sort((a, b) => b[1].length - a[1].length).map(([c, list]) =>
    `<p><b>${esc(c)}</b> (${list.length}): ${list.sort((a, b) => (a.tr || a.local).localeCompare(b.tr || b.local))
      .map(r => `<a class="link" href="#/r/${esc(r.id)}">${esc(r.tr || r.local)}</a>`).join(', ')}</p>`).join('');
}

/** Commons picture with the attribution its licence requires (author, licence, link to the file page). */
const SKIN_WORD = { blanc: 'white (blanc)', noir: 'black (noir)', rouge: 'red (rouge)', rose: 'pink (rose)', gris: 'grey (gris)' };
function grapePic(p, name, colour) {
  if (!p) {
    if (!SKIN_WORD[colour]) return '';
    return `<figure class="grape-pic generic"><img src="app/img/cluster-${colour}.svg" width="480" height="520" alt="Generic drawing of a grape cluster in ${SKIN_WORD[colour]} colour">
      <figcaption>Generic illustration, not ${esc(name)} itself: no freely licensed picture of this variety was found yet. Berry colour from VIVC: ${SKIN_WORD[colour]}.</figcaption></figure>`;
  }
  const what = p.kind === 'illustration' ? 'Illustration' : 'Photo';
  const lic = p.licence_url ? `<a href="${esc(p.licence_url)}" rel="license noopener" target="_blank">${esc(p.licence)}</a>` : esc(p.licence);
  return `<figure class="grape-pic"><img src="${esc(p.src)}" srcset="${esc(p.src)} 1x, ${esc(p.src2x)} 2x" width="${p.w}" height="${p.h}"
      loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.closest('figure').hidden=true"
      alt="${esc(what)} of ${esc(name)} grapes${p.kind === 'illustration' ? ' (historical ampelography plate)' : ''}">
    <figcaption>${p.via?.startsWith('JKI') ? 'Reference photo (JKI grapevine collection)' : p.via?.startsWith('Viala') ? 'Plate from Viala &amp; Vermorel, <i>Ampélographie</i>' : what}: ${esc(p.title)}${p.author ? ` · ${esc(p.author)}` : ''} · ${lic} ·
      <a href="${esc(p.source_url)}" target="_blank" rel="noopener">Wikimedia Commons</a></figcaption></figure>`;
}

export async function grapeSheet(id) {
  const g = await getJSON(`data/grapes/${id}.json`);
  const o = g.origin;
  const syn = g.synonyms.filter(s => s.search !== false), conf = g.synonyms.filter(s => s.search === false);
  const pics = await getJSON('data/web/grape_images.json').catch(() => ({}));
  return `<h1>${esc(g.display_name)}</h1><p class="sub">VIVC prime name ${esc(g.prime_name)} · VIVC ${g.vivc}</p>
    ${grapePic(pics[id], g.display_name, g.berry_colour)}
    <div class="tags"><span class="tag">${esc(g.berry_colour || 'colour ?')}</span><span class="tag">${esc(g.species_class || 'species ?')}</span>
      ${g.utilization ? `<span class="tag">${esc(g.utilization.toLowerCase())}</span>` : ''}</div>
    <h2>Origin</h2>
    <dl><dt>Country/area</dt><dd>${esc(o.country ? o.country.charAt(0) + o.country.slice(1).toLowerCase() : 'not recorded')}</dd>
      ${o.parents?.length ? `<dt>Parents (DNA)</dt><dd>${o.parents.map(esc).join(' × ')}</dd>` : ''}
      ${o.pedigree_as_given ? `<dt>Pedigree as given</dt><dd>${esc(o.pedigree_as_given)}</dd>` : ''}
      ${o.breeder ? `<dt>Breeder</dt><dd>${esc(o.breeder)}</dd>` : ''}${o.year_crossed ? `<dt>Crossed</dt><dd>${o.year_crossed}</dd>` : ''}</dl>
    <h2>Synonyms (${syn.length})</h2>
    <p class="note">From VIVC, not yet curated by the lead wine authority.</p>
    <p class="beginner-only">${syn.slice(0, 12).map(s => esc(s.name)).join(', ')}${syn.length > 12 ? '…' : ''}</p>
    <p class="expert-only">${syn.map(s => esc(s.name)).join(', ')}</p>
    ${conf.length ? `<p class="flag expert-only">Excluded from search (name of a different variety in VIVC): ${conf.map(s => esc(s.name)).join(', ')}</p>` : ''}
    <h2>Where it grows (${g.regions.length} appellations permit it)</h2>
    ${g.regions.length ? (await regionLinks(g.regions)) : '<p class="note">No appellation in the loaded registers lists this variety yet.</p>'}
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
  images found through Wikidata (CC0) and loaded from Wikimedia's servers when you open a grape. Some are reference photos from the JKI grapevine collection (VIVC); many are plates from Viala &amp; Vermorel, <i>Ampélographie</i> (1901–1910, public domain).
  Where no free picture exists, a generic cluster drawing (made for this app, CC0) is shown and labelled as such.</li></ul>
  <p class="note">Boundaries marked "scholarly municipal" are reconstructed from municipality lists and can be larger than the legal area.
  Climate values describe 1–4 km grid cells, not individual slopes.</p>`;
}
