// Terroir Atlas: app controller. Routes: #/ (globe), #/c/<ISO>, #/r/<region-id>, #/g/<grape-id>.
import * as THREE from 'three';
import { OrbitControls } from '../vendor/three/OrbitControls.js';
import { Globe, ll2v } from './globe.js';
import { TileLRU } from './terrain.js';
import * as Search from './search.js';
import { countrySheet, regionSheet, grapeSheet, legendHTML, aboutHTML } from './panel.js';
import { getJSON, esc, makeUTM, reducedMotion } from './util.js';
import * as X from './explore.js';

const $ = s => document.querySelector(s);
const app = $('#app'), canvas = $('#gl'), sheetBody = $('#sheet-body'), statusEl = $('#status');
const state = { level: 'globe', country: null, region: null, layers: { soil: false, vineyards: true, slope: false, aspect: false },
  tile: null, terrainScene: null, labels: [], dirty: true, anim: null, paused: false, tool: null, prof: [] };

// ---------------------------------------------------------------- renderer, camera, controls
let renderer, camera, controls, globe;
const tiles = new TileLRU(3);
let maxPR = Math.min(devicePixelRatio || 1, 2), pr = maxPR;

function makeRenderer() {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(pr);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  resize();
}
function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h, false);
  if (camera) { camera.aspect = w / h; camera.updateProjectionMatrix(); }
  state.dirty = true;
}
const requestRender = () => { state.dirty = true; };

camera = new THREE.PerspectiveCamera(40, 1, 0.001, 100);
const HOME = ll2v(10, 35, 3.0); // opening view over Europe / North Africa
camera.position.copy(HOME);

function setupControls() {
  controls?.dispose();
  controls = new OrbitControls(camera, canvas);
  controls.enableDamping = !reducedMotion();
  controls.dampingFactor = 0.08;
  controls.addEventListener('change', requestRender);
  controls.addEventListener('start', () => cancelAnim());
}

// ---------------------------------------------------------------- render loop (on demand, paused when hidden)
let frames = [], last = performance.now();
function loop(t) {
  requestAnimationFrame(loop);
  if (state.paused) return;
  if (state.anim) { state.anim(t); state.dirty = true; }
  if (controls?.enableDamping && controls.update()) state.dirty = true;
  if (!state.dirty) { last = t; return; }
  state.dirty = false;
  const scene = state.level === 'region' && state.terrainScene ? state.terrainScene : globe?.scene;
  if (!scene) return;
  renderer.render(scene, camera);
  placeLabels();
  // adaptive pixel ratio: if frames are slow while interacting, step resolution down (never below 1)
  const dt = t - last; last = t;
  if (dt < 200) { frames.push(dt); if (frames.length > 40) frames.shift(); }
  if (frames.length === 40) {
    const avg = frames.reduce((a, b) => a + b, 0) / 40;
    if (avg > 26 && pr > 1) { pr = Math.max(1, pr - 0.25); renderer.setPixelRatio(pr); resize(); frames = []; }
    else if (avg < 12 && pr < maxPR) { pr = Math.min(maxPR, pr + 0.25); renderer.setPixelRatio(pr); resize(); frames = []; }
  }
}
document.addEventListener('visibilitychange', () => { state.paused = document.hidden; state.dirty = true; });
new ResizeObserver(resize).observe(canvas);

// WebGL context loss: stop, release, rebuild on restore
canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); state.paused = true; statusEl.textContent = 'Graphics paused (GPU context lost). Restoring…'; tiles.dropGPU(); });
canvas.addEventListener('webglcontextrestored', async () => {
  statusEl.textContent = '';
  await initGlobe();
  state.paused = false;
  route();
});

// ---------------------------------------------------------------- camera flights
function cancelAnim() { state.anim = null; }
function fly(toPos, toTarget, ms = 1400) {
  if (reducedMotion()) { camera.position.copy(toPos); controls.target.copy(toTarget); controls.update(); requestRender(); return Promise.resolve(); }
  const p0 = camera.position.clone(), t0 = controls.target.clone();
  const start = performance.now();
  return new Promise(res => {
    state.anim = (t) => {
      const k = Math.min(1, (t - start) / ms), e = k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
      if (state.level === 'globe' || state.level === 'country') {
        // great-circle path for the globe: slerp direction, lerp distance
        const d = THREE.MathUtils.lerp(p0.length(), toPos.length(), e);
        const dir = p0.clone().normalize().lerp(toPos.clone().normalize(), e).normalize();
        camera.position.copy(dir.multiplyScalar(d));
      } else camera.position.lerpVectors(p0, toPos, e);
      controls.target.lerpVectors(t0, toTarget, e);
      controls.update();
      if (k >= 1) { state.anim = null; res(); }
    };
  });
}

function globeLimits() {
  controls.minDistance = 1.08; controls.maxDistance = 6; controls.enablePan = false;
  controls.rotateSpeed = 0.5; controls.zoomSpeed = 0.8;
  controls.maxPolarAngle = Math.PI; controls.minPolarAngle = 0;
  camera.near = 0.001; camera.far = 100; camera.updateProjectionMatrix();
}

// ---------------------------------------------------------------- levels
async function initGlobe() {
  makeRenderer();
  setupControls();
  globe = new Globe(renderer, requestRender);
  statusEl.textContent = 'Loading globe…';
  await globe.init();
  statusEl.textContent = '';
  globeLimits();
  requestRender();
}

async function showGlobe() {
  endProfile();
  state.level = 'globe'; state.country = null; state.region = null;
  app.className = app.className.replace(/level-\w+/, 'level-globe');
  globe.setHighlight(null);
  globeLimits(); controls.target.set(0, 0, 0);
  $('#toolbar').hidden = true; $('#legend').hidden = true; clearLabels();
  const dist = Math.max(camera.position.length(), 2.8);
  await fly(camera.position.clone().normalize().multiplyScalar(dist), new THREE.Vector3());
  const cs = await getJSON('data/web/countries.json');
  const wine = cs.filter(c => c.status !== 'viticulture_only');
  setSheet(`<h1>Terroir Atlas</h1><p class="sub">Wine regions on real terrain: satellite imagery over Copernicus elevation.</p>
    <p class="beginner-only">Tap a country or a dot on the globe, or search for a region, village or grape (synonyms work, e.g. Cannonau or Kékfrankos).
    Gold dots have full 3D terrain so far: Mosel, Douro and Central Otago.</p>
    <h2>3D terrain available</h2>
    ${['de-mosel', 'pt-douro', 'nz-central-otago'].map(id => `<button class="rowbtn" data-go="#/r/${id}">${id.split('-').slice(1).join(' ').replace(/\b\w/g, c => c.toUpperCase())}</button>`).join('')}
    <h2>Countries (${wine.length})</h2>
    ${wine.sort((a, b) => a.name.localeCompare(b.name)).map(c => `<button class="rowbtn" data-go="#/c/${c.iso}">${esc(c.name)} <span class="src">${esc(c.local)}</span></button>`).join('')}
    <p class="note">The United States, Spain and Australia are excluded by project rule.</p>`, 'Terroir Atlas');
  setPins([]);
  crumbs([]);
}

async function showCountry(iso) {
  endProfile();
  state.level = 'country'; state.country = iso; state.region = null;
  app.className = app.className.replace(/level-\w+/, 'level-country');
  $('#toolbar').hidden = true; $('#legend').hidden = true; clearLabels();
  globeLimits(); globe.setHighlight(iso);
  const bb = globe.countryBBox(iso);
  if (bb) {
    const lon = (bb[0] + bb[2]) / 2, lat = (bb[1] + bb[3]) / 2, span = Math.max(bb[2] - bb[0], bb[3] - bb[1]);
    const d = THREE.MathUtils.clamp(1 + span / 38, 1.18, 3.2);
    await fly(ll2v(lon, lat, d), new THREE.Vector3());
  }
  setSheet(await countrySheet(iso), (await getJSON('data/web/countries.json')).find(c => c.iso === iso)?.name);
  const regs = (await getJSON('data/web/regions.json')).filter(r => r.c === iso && r.xy);
  setPins(regs.slice(0, 200).map(r => ({ id: r.id, label: `${r.tr || r.local}, ${r.lvl}` })));
  crumbs([[iso, `#/c/${iso}`]]);
}

async function showRegion(id) {
  endProfile();
  const regs = await getJSON('data/web/regions.json');
  const r = regs.find(x => x.id === id);
  if (!r) return showGlobe();
  state.region = id; state.country = r.c;
  globe.setHighlight(r.c);
  if (!r.tile) {
    // no 3D tile yet: zoom the globe to the region point
    state.level = 'country';
    app.className = app.className.replace(/level-\w+/, 'level-country');
    $('#toolbar').hidden = true; $('#legend').hidden = true; clearLabels();
    globeLimits();
    if (r.xy) await fly(ll2v(r.xy[0], r.xy[1], 1.12), new THREE.Vector3());
    else { // no mapped point yet: frame the country instead of leaving the globe where it was
      const bb = globe?.countryBBox(r.c);
      if (bb) await fly(ll2v((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, THREE.MathUtils.clamp(1 + Math.max(bb[2] - bb[0], bb[3] - bb[1]) / 38, 1.18, 3.2)), new THREE.Vector3());
    }
    setSheet(compareBtn(id) + await regionSheet(id, null), r.tr || r.local);
    crumbs([[r.c, `#/c/${r.c}`], [r.tr || r.local, `#/r/${id}`]]);
    return;
  }
  // fly in on the globe first, then switch to the terrain scene
  state.level = 'country';
  if (r.xy) await fly(ll2v(r.xy[0], r.xy[1], 1.06), new THREE.Vector3(), 1100);
  statusEl.textContent = 'Loading terrain…';
  let tile;
  try { tile = await tiles.get(r.tile); } catch (e) { statusEl.textContent = 'Could not load terrain: ' + e.message; return; }
  statusEl.textContent = '';
  if (state.region !== id) return; // user navigated away meanwhile
  state.tile = tile;
  await buildTerrainScene(tile, r, regs);
  state.level = 'region';
  app.className = app.className.replace(/level-\w+/, 'level-region');
  $('#toolbar').hidden = false;
  $('#exag').textContent = `Vertical ×${tile.meta.exaggeration}`;
  $('#exag').setAttribute('aria-label', `Vertical exaggeration ${tile.meta.exaggeration} times`);
  updateLegend();
  setSheet(compareBtn(id) + await regionSheet(id, tile.meta), r.tr || r.local);
  X.setProfileRes(tile.meta.grid.res_m, tile.meta.dem?.product);
  crumbs([[r.c, `#/c/${r.c}`], [r.tr || r.local, `#/r/${id}`]]);
  setPins([{ id, label: `${r.tr || r.local} (current region)` }, ...r.kids.map(k => ({ id: k, label: regs.find(x => x.id === k)?.local || k }))]);
}

async function memberGeom(id) {
  const reg = await getJSON(`data/regions/${id}.json`);
  return reg.location?.boundary_file ? (await getJSON('data/' + reg.location.boundary_file)).features[0].geometry : null;
}

async function buildTerrainScene(tile, r, regs) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0b0f14);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x3a3328, 1.35));
  const sun = new THREE.DirectionalLight(0xffffff, 1.5);
  // soft late-morning light from the equator side (south in the north, north in the south)
  const south = (r.xy?.[1] ?? 1) >= 0;
  sun.position.set(-0.6, 1.1, south ? 0.9 : -0.9); scene.add(sun);
  tile.derive();
  const geom = await memberGeom(r.id);
  if (geom) tile.setMember(geom);
  tile.compose(state.layers);
  const lowEnd = Math.min(screen.width, screen.height) < 500 && devicePixelRatio > 2;
  const mesh = tile.mesh || tile.buildMesh(lowEnd ? 384 : 512);
  scene.add(mesh);
  // outlines: children of the selected appellation (white) and the other appellations sharing this tile (thin, grey)
  const members = Object.keys(tile.meta.members || {}).filter(m => m !== r.id && !r.kids.includes(m));
  for (const m of members) {
    memberGeom(m).then(g => { if (g && state.tile === tile) { const o = tile.outline(g, 0x9aa7b4); o.material.opacity = 0.55; scene.add(o); requestRender(); } }).catch(() => {});
  }
  for (const kid of r.kids) {
    getJSON(`data/regions/${kid}.json`).then(k => k.location?.boundary_file && getJSON('data/' + k.location.boundary_file))
      .then(fc => { if (fc && state.tile === tile) { scene.add(tile.outline(fc.features[0].geometry, 0xffffff)); requestRender(); } }).catch(() => {});
  }
  // labels: region + children at their centroids
  const utm = makeUTM(tile.meta.crs);
  state.labels = [[r, false], ...r.kids.map(k => [regs.find(x => x.id === k), true])].filter(([x]) => x?.xy)
    .map(([x, sub]) => ({ text: x.tr || x.local, sub, pos: tile.toScene(...utm(...x.xy), 30), el: null }));
  renderLabels();
  state.terrainScene = scene;
  // camera: oblique view from the equator side
  const span = Math.max(tile.W, tile.H) * tile.meta.grid.res_m;
  const zc = ((tile.meta.z_range_m[0] + tile.meta.z_range_m[1]) / 2) * tile.meta.exaggeration;
  camera.near = span / 2000; camera.far = span * 8; camera.updateProjectionMatrix();
  controls.minDistance = span * 0.03; controls.maxDistance = span * 2.2; controls.enablePan = true;
  controls.maxPolarAngle = Math.PI * 0.47; controls.screenSpacePanning = false;
  // fit the whole tile in view for the current aspect ratio (portrait phones have a narrow horizontal FOV)
  const vfov = THREE.MathUtils.degToRad(camera.fov), hfov = 2 * Math.atan(Math.tan(vfov / 2) * camera.aspect);
  const wE = tile.W * tile.meta.grid.res_m, hN = tile.H * tile.meta.grid.res_m;
  const dist = Math.max((hN * 0.75) / (2 * Math.tan(vfov / 2)), (wE * 1.02) / (2 * Math.tan(hfov / 2)));
  const elev = THREE.MathUtils.degToRad(52), az = THREE.MathUtils.degToRad(-14);
  camera.position.set(dist * Math.cos(elev) * Math.sin(az), zc + dist * Math.sin(elev), (south ? 1 : -1) * dist * Math.cos(elev) * Math.cos(az));
  controls.target.set(0, zc, 0); controls.maxDistance = Math.max(controls.maxDistance, dist * 1.6); controls.update();
  requestRender();
}

// ---------------------------------------------------------------- labels and accessible pins
function clearLabels() { state.labels = []; $('#labels').innerHTML = ''; }
function renderLabels() {
  const box = $('#labels'); box.innerHTML = '';
  for (const l of state.labels) { l.el = document.createElement('div'); l.el.className = 'lbl' + (l.sub ? ' sub' : ''); l.el.textContent = l.text; box.appendChild(l.el); }
}
function placeLabels() {
  if (state.level !== 'region') return;
  const W = canvas.clientWidth, H = canvas.clientHeight, v = new THREE.Vector3();
  for (const l of state.labels) {
    v.copy(l.pos).project(camera);
    const vis = v.z < 1 && Math.abs(v.x) < 1.1 && Math.abs(v.y) < 1.1;
    l.el.style.display = vis ? '' : 'none';
    if (vis) { l.el.style.left = `${(v.x + 1) / 2 * W}px`; l.el.style.top = `${(1 - v.y) / 2 * H}px`; }
  }
}
function setPins(list) {
  $('#pins').innerHTML = list.map(p => `<li><a href="#/r/${esc(p.id)}" aria-label="Map pin: ${esc(p.label)}">${esc(p.label)}</a></li>`).join('');
}

// ---------------------------------------------------------------- layers
function updateLegend() {
  if (!state.tile) return;
  $('#legend').innerHTML = legendHTML(state.layers, state.tile.meta);
  $('#legend').hidden = false;
}
$('#toolbar').addEventListener('click', e => {
  const t = e.target.closest('[data-tool]');
  if (t && state.tile) { state.tool === 'profile' ? endProfile() : startProfile(); return; }
  const b = e.target.closest('[data-layer]'); if (!b || !state.tile) return;
  const k = b.dataset.layer, on = !state.layers[k];
  if (k === 'slope' && on) state.layers.aspect = false;
  if (k === 'aspect' && on) state.layers.slope = false;
  state.layers[k] = on;
  document.querySelectorAll('[data-layer]').forEach(x => x.setAttribute('aria-pressed', String(!!state.layers[x.dataset.layer])));
  statusEl.textContent = 'Updating…';
  requestAnimationFrame(() => { state.tile.compose(state.layers); statusEl.textContent = ''; updateLegend(); requestRender(); });
});

// ---------------------------------------------------------------- picking on the globe
let down = null;
canvas.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY, performance.now()]; });
canvas.addEventListener('pointerup', e => {
  if (!down) return;
  const moved = Math.hypot(e.clientX - down[0], e.clientY - down[1]);
  if (moved > 8 || performance.now() - down[2] > 600) return;
  const rect = canvas.getBoundingClientRect();
  const ndc = new THREE.Vector2(((e.clientX - rect.left) / rect.width) * 2 - 1, -((e.clientY - rect.top) / rect.height) * 2 + 1);
  if (state.level === 'region') { if (state.tool === 'profile') profilePick(ndc); return; }
  const hit = globe.pick(ndc, camera, 1);
  if (hit?.kind === 'region') location.hash = `#/r/${hit.id}`;
  else if (hit?.kind === 'country') location.hash = `#/c/${hit.id}`;
});

// ---------------------------------------------------------------- sheet, mode, crumbs, about
function setSheet(html, title) {
  sheetBody.innerHTML = html;
  sheetBody.scrollTop = 0;
  document.title = title && title !== 'Terroir Atlas' ? `${title} · Terroir Atlas` : 'Terroir Atlas';
}
sheetBody.addEventListener('click', e => { const b = e.target.closest('[data-go]'); if (b) location.hash = b.dataset.go; });
const sheet = $('#sheet');
$('#sheet-handle').addEventListener('click', () => {
  const exp = sheet.classList.toggle('expanded'); sheet.classList.remove('collapsed');
  $('#sheet-handle').setAttribute('aria-expanded', String(exp));
});
let sy = null;
$('#sheet-handle').addEventListener('touchstart', e => { sy = e.touches[0].clientY; }, { passive: true });
$('#sheet-handle').addEventListener('touchend', e => {
  if (sy == null) return; const dy = e.changedTouches[0].clientY - sy; sy = null;
  if (dy < -30) { sheet.classList.add('expanded'); sheet.classList.remove('collapsed'); }
  else if (dy > 30) { if (sheet.classList.contains('expanded')) sheet.classList.remove('expanded'); else sheet.classList.add('collapsed'); }
});
$('#mode').addEventListener('click', e => {
  const b = e.target.closest('[data-mode]'); if (!b) return;
  setMode(b.dataset.mode);
});
function setMode(m) {
  app.classList.toggle('mode-expert', m === 'expert');
  document.querySelectorAll('#mode [data-mode]').forEach(x => x.setAttribute('aria-checked', String(x.dataset.mode === m)));
  try { localStorage.setItem('ta-mode', m); } catch {}
}
setMode((() => { try { return localStorage.getItem('ta-mode') || 'beginner'; } catch { return 'beginner'; } })());

function crumbs(list) {
  $('#crumbs').innerHTML = [['World', '#/'], ...list].map(([t, h]) => `<a href="${h}">${esc(t)}</a>`).join(' › ');
  $('#btn-back').hidden = list.length === 0;
}
$('#btn-back').addEventListener('click', () => {
  if (state.level === 'region' || state.region) location.hash = state.country ? `#/c/${state.country}` : '#/';
  else location.hash = '#/';
});
$('#btn-about').addEventListener('click', () => { $('#about-body').innerHTML = aboutHTML(); $('#about').showModal(); });

// ---------------------------------------------------------------- search UI
const q = $('#q'), results = $('#results');
let sel = -1, current = [];
q.addEventListener('focus', () => Search.load());
q.addEventListener('input', async () => {
  await Search.load();
  current = Search.query(q.value);
  sel = -1;
  results.innerHTML = current.map((r, i) => `<li role="option" id="opt-${i}" aria-selected="false" data-i="${i}">
      <span class="k">${r.k}${r.via ? ' · matched “' + esc(r.via) + '”' : ''}</span><span class="t">${esc(r.t)}</span><span class="s">${esc(r.s)}</span></li>`).join('')
    || (q.value.trim().length > 1 ? '<li role="option" aria-disabled="true"><span class="s">No match</span></li>' : '');
  results.hidden = !results.innerHTML; q.setAttribute('aria-expanded', String(!results.hidden));
});
function choose(i) {
  const r = current[i]; if (!r) return;
  results.hidden = true; q.setAttribute('aria-expanded', 'false'); q.blur();
  location.hash = r.k === 'country' ? `#/c/${r.id}` : r.k === 'region' ? `#/r/${r.id}` : `#/g/${r.id}`;
}
results.addEventListener('click', e => { const li = e.target.closest('[data-i]'); if (li) choose(+li.dataset.i); });
q.addEventListener('keydown', e => {
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    e.preventDefault(); sel = Math.max(0, Math.min(current.length - 1, sel + (e.key === 'ArrowDown' ? 1 : -1)));
    results.querySelectorAll('li').forEach((li, i) => li.setAttribute('aria-selected', String(i === sel)));
    q.setAttribute('aria-activedescendant', `opt-${sel}`);
  } else if (e.key === 'Enter') choose(sel >= 0 ? sel : 0);
  else if (e.key === 'Escape') { results.hidden = true; q.setAttribute('aria-expanded', 'false'); }
});
document.addEventListener('click', e => { if (!e.target.closest('#search')) { results.hidden = true; q.setAttribute('aria-expanded', 'false'); } });


// ---------------------------------------------------------------- elevation profile (tap two points on the terrain)
const profEl = $('#profile'), profBody = $('#profile-body');
let profGroup = null;
function startProfile() {
  state.tool = 'profile'; state.prof = [];
  document.querySelector('[data-tool="profile"]').setAttribute('aria-pressed', 'true');
  profEl.hidden = false; profBody.innerHTML = '<p>Tap two points on the terrain to draw an elevation profile.</p>';
}
function endProfile() {
  state.tool = null; state.prof = [];
  document.querySelector('[data-tool="profile"]')?.setAttribute('aria-pressed', 'false');
  profEl.hidden = true;
  if (profGroup) { profGroup.parent?.remove(profGroup); profGroup.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); }); profGroup = null; requestRender(); }
}
$('#profile-close').addEventListener('click', endProfile);
function profilePick(ndc) {
  const tile = state.tile; if (!tile?.mesh || !state.terrainScene) return;
  const ray = new THREE.Raycaster(); ray.setFromCamera(ndc, camera);
  const hit = ray.intersectObject(tile.mesh)[0]; if (!hit) return;
  const res = tile.meta.grid.res_m;
  const g = [(hit.point.x + tile.W * res / 2) / res, (hit.point.z + tile.H * res / 2) / res];
  if (state.prof.length === 2) state.prof = [];
  state.prof.push(g);
  if (!profGroup) { profGroup = new THREE.Group(); state.terrainScene.add(profGroup); }
  while (profGroup.children.length) { const o = profGroup.children.pop(); o.geometry.dispose(); o.material.dispose(); }
  const ex = tile.meta.exaggeration, toS = ([gx, gy], lift = 4) => new THREE.Vector3(gx * res - tile.W * res / 2, (tile.height(gx, gy) + lift) * ex, gy * res - tile.H * res / 2);
  const span = Math.max(tile.W, tile.H) * res;
  for (const p of state.prof) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(span / 260, 12, 8), new THREE.MeshBasicMaterial({ color: 0xf2c862 }));
    m.position.copy(toS(p, 10)); profGroup.add(m);
  }
  if (state.prof.length === 1) { profBody.innerHTML = '<p>Now tap the second point.</p>'; requestRender(); return; }
  const pts = X.sampleProfile(tile, state.prof[0], state.prof[1]);
  const n = pts.length - 1, line = [];
  for (let i = 0; i <= n; i++) { const t = i / n; line.push(toS([state.prof[0][0] + (state.prof[1][0] - state.prof[0][0]) * t, state.prof[0][1] + (state.prof[1][1] - state.prof[0][1]) * t], 6)); }
  profGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(line), new THREE.LineBasicMaterial({ color: 0xf2c862 })));
  profBody.innerHTML = X.profileSVG(pts);
  requestRender();
}

// ---------------------------------------------------------------- filter and compare
function compareBtn(id) {
  const on = X.compareList().includes(id);
  return `<div class="cmp-bar"><button class="chip sm" data-compare="${esc(id)}" aria-pressed="${on}">${on ? '✓ In compare' : '+ Compare'}</button>
    ${X.compareList().length >= 2 ? '<a class="link" href="#/x">Open compare</a>' : ''}</div>`;
}
sheetBody.addEventListener('click', e => {
  const c = e.target.closest('[data-compare]');
  if (c) { X.toggleCompare(c.dataset.compare); c.parentElement.outerHTML = compareBtn(c.dataset.compare); return; }
  const u = e.target.closest('[data-uncompare]');
  if (u) { X.toggleCompare(u.dataset.uncompare); route(); }
});
async function renderFilter() {
  const { facets, grapes } = await X.loadFacets();
  const n = X.activeCount();
  globe?.setFilter(n ? X.match(facets).ids : null);
  $('#f-badge').hidden = !n; $('#f-badge').textContent = n || '';
  if (location.hash !== '#/f') return;
  const y = sheetBody.scrollTop;
  setSheet(`${X.compareList().length ? `<p><a class="link" href="#/x">Compare ${X.compareList().length} saved region(s)</a></p>` : ''}` + await X.filterSheet(), 'Filter');
  sheetBody.scrollTop = y;
  X.bindFilter(sheetBody, grapes, renderFilter);
}
$('#btn-filter').addEventListener('click', () => { location.hash = location.hash === '#/f' ? '#/' : '#/f'; });

/** Back from a 3D terrain to the globe without a flight (filter, compare and grape pages). */
function leaveTerrain() {
  if (state.level !== 'region') return;
  state.level = 'globe'; app.className = app.className.replace(/level-\w+/, 'level-globe');
  $('#toolbar').hidden = true; $('#legend').hidden = true; clearLabels(); globeLimits();
  controls.target.set(0, 0, 0); camera.position.copy(HOME);
  controls.update(); // re-aim the camera at the globe (damping is off under reduced motion, so the loop will not)
  requestRender();
}

// ---------------------------------------------------------------- router
async function route() {
  const h = location.hash || '#/';
  const [, kind, id] = h.match(/^#\/(c|r|g)\/(.+)$/) || [];
  try {
    if (h === '#/f' || h === '#/x') {
      endProfile();
      leaveTerrain();
      if (h === '#/f') { crumbs([['Filter', h]]); await renderFilter(); }
      else { setSheet(await X.compareSheet(X.compareList()), 'Compare'); crumbs([['Compare', h]]); }
      sheet.classList.add('expanded'); sheet.classList.remove('collapsed');
      return;
    }
    if (kind === 'c') await showCountry(decodeURIComponent(id));
    else if (kind === 'r') await showRegion(decodeURIComponent(id));
    else if (kind === 'g') {
      leaveTerrain();
      const g = decodeURIComponent(id);
      setSheet(await grapeSheet(g), g);
      sheet.classList.add('expanded'); sheet.classList.remove('collapsed');
      crumbs([['Grapes', '#/'], [g, h]]);
    } else await showGlobe();
  } catch (e) { console.error(e); statusEl.textContent = 'Something went wrong: ' + e.message; }
}
window.addEventListener('hashchange', route);

// ---------------------------------------------------------------- boot
(async () => {
  try {
    await initGlobe();
  } catch (e) {
    statusEl.textContent = 'This device could not start WebGL. The region pages still work.';
    console.warn(e);
  }
  requestAnimationFrame(loop);
  await route();
  window.__ta = { state, camera };
  if ('serviceWorker' in navigator && location.protocol !== 'file:') navigator.serviceWorker.register('sw.js').catch(() => {});
})();
