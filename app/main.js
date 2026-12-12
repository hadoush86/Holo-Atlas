// Terroir Atlas: app controller. Routes: #/ (globe), #/c/<ISO>, #/r/<region-id>, #/g/<grape-id>.
import * as THREE from 'three';
import { OrbitControls } from '../vendor/three/OrbitControls.js';
import { Globe, ll2v } from './globe.js';
import { TileLRU } from './terrain.js';
import * as Search from './search.js';
import { countrySheet, regionSheet, grapeSheet, legendHTML, aboutHTML } from './panel.js';
import { getJSON, esc, makeUTM, reducedMotion, tileBase } from './util.js';
import { themePref, setTheme, onTheme, sceneBg } from './theme.js';
import { maybeTour, startTour, guideHTML } from './guide.js';
import * as X from './explore.js';
import * as Fav from './favs.js';
import { startEntry, cancelEntry, stampCode, stampYear } from './entry.js';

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
  if (!w || !h || !renderer) return;
  renderer.setSize(w, h, false);
  if (camera) { camera.aspect = w / h; frameVisible(); }
  state.dirty = true;
}
/** The map runs full-bleed under the floating bar and, on phones, under the bottom sheet. Shift the projection centre
 *  to the middle of the part that is actually visible, so what you fly to lands in view and not behind glass. */
function frameVisible() {
  const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h || !camera) return;
  const c = canvas.getBoundingClientRect();
  const bar = document.getElementById('topbar').getBoundingClientRect();
  const sh = document.getElementById('sheet'), sr = sh.getBoundingClientRect();
  const overlay = getComputedStyle(sh).position === 'fixed';
  const top = Math.max(0, bar.bottom - c.top), bottom = overlay ? Math.max(0, c.bottom - sr.top) : 0;
  const dy = THREE.MathUtils.clamp((bottom - top) / 2, -h * 0.2, h * 0.22);
  if (Math.abs(dy) < 2) camera.clearViewOffset(); else camera.setViewOffset(w, h, 0, Math.round(dy), w, h);
  camera.updateProjectionMatrix();
  state.dirty = true;
}
const requestRender = () => { state.dirty = true; };

camera = new THREE.PerspectiveCamera(40, 1, 0.001, 100);
const HOME = ll2v(10, 35, 3.0); // opening view over Europe / North Africa
// opening: start far out over the Atlantic and sweep in to Europe on the first globe view
let intro = !reducedMotion();
camera.position.copy(intro ? ll2v(-55, 12, 5.8) : HOME);

function setupControls() {
  controls?.dispose();
  controls = new OrbitControls(camera, canvas);
  controls.enableDamping = !reducedMotion();
  controls.dampingFactor = 0.065; // a little glide after a flick, but it settles quickly
  controls.addEventListener('change', () => { tuneGlobeSpeed(); requestRender(); });
  controls.addEventListener('start', () => { cancelAnim(); grab.stop(); });
}

// ---------------------------------------------------------------- render loop (on demand, paused when hidden)
let frames = [], last = performance.now(), ctlAcc = 0, ctlLast = performance.now();
function loop(t) {
  requestAnimationFrame(loop);
  if (state.paused) return;
  if (state.anim) { state.anim(t); state.dirty = true; }
  if (grab.step(t)) state.dirty = true;
  // OrbitControls damping is per frame; step it at a fixed 60 Hz so a flick glides the same distance on a 30, 60 or
  // 120 Hz screen (phones vary their refresh rate, which made the motion feel inconsistent)
  if (controls?.enableDamping) {
    ctlAcc = Math.min(ctlAcc + (t - ctlLast), 100); ctlLast = t;
    while (ctlAcc >= 16.67) { if (controls.update()) state.dirty = true; ctlAcc -= 16.67; }
  }
  if (!state.dirty) { last = t; return; }
  state.dirty = false;
  const scene = state.level === 'region' && state.terrainScene ? state.terrainScene : globe?.scene;
  if (!scene) return;
  if (scene === globe?.scene) globe.tick(camera);
  renderer.render(scene, camera);
  placeLabels();
  placeRegionLabels(placeCountryLabels());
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
/** Camera flight. On the globe the path is a great circle with a zoom-out "hop" for long jumps (as map apps do),
 *  distance interpolated in log space so the approach decelerates evenly, and a duration that grows with the
 *  angle travelled and the zoom change instead of a fixed time. Elsewhere a plain eased move. */
const ease = k => k < .5 ? 16 * k ** 5 : 1 - Math.pow(-2 * k + 2, 5) / 2; // easeInOutQuint: soft start, soft landing
const easeS = k => k * k * (3 - 2 * k);
function fly(toPos, toTarget, ms, plain = false) {
  if (!controls) return Promise.resolve(); // no WebGL: nothing to move
  if (reducedMotion()) { camera.position.copy(toPos); controls.target.copy(toTarget); controls.update(); requestRender(); return Promise.resolve(); }
  const p0 = camera.position.clone(), t0 = controls.target.clone();
  const onGlobe = !plain && (state.level === 'globe' || state.level === 'country');
  const d0 = p0.length(), d1 = toPos.length();
  const ang = p0.angleTo(toPos); // radians on the globe
  const zoom = Math.abs(Math.log(d1 / d0));
  if (ms == null) ms = onGlobe ? THREE.MathUtils.clamp(900 + ang * 650 + zoom * 520, 900, 2800) : 1200;
  // altitude hop: only for long jumps that end close to the surface, never higher than the start's comfort zone
  const hop = onGlobe ? Math.max(0, Math.min(1.6, ang * 0.9) - Math.max(0, Math.min(d0, d1) - 1) * 0.6) : 0;
  const q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion().setFromUnitVectors(p0.clone().normalize(), toPos.clone().normalize());
  const dir0 = p0.clone().normalize(), q = new THREE.Quaternion();
  const start = performance.now();
  return new Promise(res => {
    state.anim = (t) => {
      const k = Math.min(1, (t - start) / ms), e = ease(k);
      if (onGlobe) {
        // rotate mostly while high, zoom mostly at the start (out) and the end (in)
        const er = easeS(THREE.MathUtils.clamp((k - 0.08) / 0.84, 0, 1));
        q.slerpQuaternions(q0, q1, er);
        const d = Math.exp(THREE.MathUtils.lerp(Math.log(d0), Math.log(d1), e)) + hop * Math.sin(Math.PI * k) * Math.min(d0, d1) * 0.55;
        camera.position.copy(dir0).applyQuaternion(q).multiplyScalar(d);
      } else camera.position.lerpVectors(p0, toPos, e);
      controls.target.lerpVectors(t0, toTarget, e);
      controls.update();
      if (k >= 1) { state.anim = null; res(); }
    };
  });
}

/** Globe drag: the point you touch stays under your finger at every zoom (as in Maps), instead of a fixed
 *  degrees-per-pixel rate. Release glides on with a time-based decay (same feel at any frame rate). */
const grab = (() => {
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), sphere = new THREE.Sphere(new THREE.Vector3(), 1);
  let id = null, p0 = null, hist = [], vel = null, tPrev = 0;
  const on = () => state.level !== 'region';
  function surf(e) {
    const r = canvas.getBoundingClientRect();
    ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const hit = ray.ray.intersectSphere(sphere, new THREE.Vector3());
    if (hit) return hit.normalize();
    // off the globe: use the nearest point of the rim, so dragging past the edge still turns it
    const c = ray.ray.closestPointToPoint(new THREE.Vector3(), new THREE.Vector3());
    return c.lengthSq() ? c.normalize() : null;
  }
  function rotate(q) {
    camera.position.applyQuaternion(q);
    const lat = Math.asin(THREE.MathUtils.clamp(camera.position.y / camera.position.length(), -1, 1));
    if (Math.abs(lat) > 1.45) { camera.position.applyQuaternion(q.invert()); return; } // stay off the poles
    camera.lookAt(0, 0, 0); controls.update(); requestRender();
  }
  const pointers = new Set();
  canvas.addEventListener('pointerdown', e => {
    pointers.add(e.pointerId); vel = null;
    if (!on() || pointers.size > 1) { id = null; return; }
    cancelAnim(); id = e.pointerId; p0 = surf(e); hist = [];
  });
  canvas.addEventListener('pointermove', e => {
    if (e.pointerId !== id || !p0 || pointers.size > 1) return;
    const p1 = surf(e); if (!p1) return;
    // turning the camera by (p1 -> p0) brings the touched point back under the finger
    const q = new THREE.Quaternion().setFromUnitVectors(p1, p0);
    rotate(q);
    hist.push([performance.now(), q.clone()]); if (hist.length > 6) hist.shift();
    p0 = surf(e) || p0;
  });
  const up = e => {
    pointers.delete(e.pointerId);
    if (e.pointerId !== id) return; id = null;
    const now = performance.now(), recent = hist.filter(h => now - h[0] < 90);
    if (recent.length >= 2 && !reducedMotion()) {
      const dt = (recent.at(-1)[0] - recent[0][0]) || 16;
      const q = new THREE.Quaternion(); recent.forEach(h => q.premultiply(h[1]));
      const ax = new THREE.Vector3(q.x, q.y, q.z), s = ax.length();
      if (s > 1e-6) { const ang = 2 * Math.atan2(s, q.w); vel = { axis: ax.normalize(), w: Math.min(ang / dt, 0.006) }; tPrev = now; }
    }
  };
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
  return {
    stop() { vel = null; },
    step(t) {
      if (!vel || !on()) { vel = null; return false; }
      const dt = Math.min(t - tPrev, 50); tPrev = t;
      vel.w *= Math.exp(-dt / 260); // glide time constant ~0.26 s
      if (vel.w < 0.00002) { vel = null; return false; }
      rotate(new THREE.Quaternion().setFromAxisAngle(vel.axis, vel.w * dt));
      return true;
    } };
})();

/** Drag sensitivity that follows altitude: near the surface one finger-width moves a few kilometres, not a continent. */
function tuneGlobeSpeed() {
  if (state.level === 'region' || !controls) return;
  const d = camera.position.length();
  controls.rotateSpeed = THREE.MathUtils.clamp((d - 1) * 0.32, 0.035, 0.42);
  controls.zoomSpeed = THREE.MathUtils.clamp(0.35 + (d - 1) * 0.15, 0.35, 0.7);
}

function globeLimits() {
  if (!controls) return;
  controls.enableRotate = false; // one-finger drag is handled by grab (point stays under the finger)
  controls.minDistance = 1.08; controls.maxDistance = 6; controls.enablePan = false;
  controls.zoomToCursor = false; controls.panSpeed = 1;
  tuneGlobeSpeed();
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
  buildCountryLabels();
  statusEl.textContent = '';
  globeLimits();
  requestRender();
}

async function showGlobe() {
  endProfile();
  state.level = 'globe'; state.country = null; state.region = null;
  app.className = app.className.replace(/level-\w+/, 'level-globe');
  globe?.setHighlight(null);
  globeLimits(); controls?.target.set(0, 0, 0);
  $('#toolbar').hidden = true; $('#legend').hidden = true; clearLabels();
  const cs = await getJSON('data/web/countries.json');
  const wine = cs; // countries without current wine production are left out at build time
  // counted from the region list, so the number is right without the globe too (it read 0 on devices without WebGL)
  const n3d = (await getJSON('data/web/regions.json')).filter(r => r.tile).length;
  setSheet(`<h1>Terroir Atlas</h1><p class="sub">Wine regions on real terrain: satellite imagery over Copernicus elevation.</p>
    <p class="beginner-only">Tap a country or a dot on the globe, or search for a region, village or grape (synonyms work, e.g. Cannonau or Kékfrankos).
    ${globe ? `Gold dots open in 3D: ${n3d} regions so far.` : `${n3d} regions have 3D terrain on devices that can show it.`}</p>
    <p><a class="rowbtn" href="#/help" style="text-decoration:none">New here? <b>How to use the atlas</b> ›</a></p>
    ${Fav.list().length ? `<h2>Your favourites</h2>${Fav.rows(Fav.list().slice(0, 5))}${Fav.list().length > 5 ? `<a class="link" href="#/fav">All ${Fav.list().length} favourites ›</a>` : ''}` : ''}
    <h2>Start with a classic</h2>
    ${['de-mosel', 'pt-douro', 'nz-central-otago'].map(id => `<button class="rowbtn" data-go="#/r/${id}">${id.split('-').slice(1).join(' ').replace(/\b\w/g, c => c.toUpperCase())}</button>`).join('')}
    <h2>Countries (${wine.length})</h2>
    ${wine.sort((a, b) => a.name.localeCompare(b.name)).map(c => `<button class="rowbtn" data-go="#/c/${c.iso}">${esc(c.name)} <span class="src">${esc(c.local)}</span></button>`).join('')}
    <p class="note">The United States, Spain, Australia and Israel are excluded by project rule.</p>`, 'Terroir Atlas');
  setPins(globe ? (await getJSON('data/web/countries.json')).map(c => ({ href: `#/c/${c.iso}`, label: c.name })) : []);
  crumbs([]);
  const dist = Math.max(camera.position.length(), 2.8);
  const to = intro ? HOME.clone() : camera.position.clone().normalize().multiplyScalar(dist);
  const introMs = intro ? 2600 : undefined; intro = false;
  await fly(to, new THREE.Vector3(), introMs);
}

async function showCountry(iso) {
  endProfile();
  state.level = 'country'; state.country = iso; state.region = null;
  app.className = app.className.replace(/level-\w+/, 'level-country');
  $('#toolbar').hidden = true; $('#legend').hidden = true; clearLabels();
  globeLimits(); globe?.setHighlight(iso);
  const cname = (await getJSON('data/web/countries.json')).find(c => c.iso === iso)?.name;
  setSheet(await countrySheet(iso), cname, ['c', iso, cname]);
  const bb = globe?.countryBBox(iso);
  if (bb) {
    const lon = (bb[0] + bb[2]) / 2, lat = (bb[1] + bb[3]) / 2, span = Math.max(bb[2] - bb[0], bb[3] - bb[1]);
    // portrait phones see less width: back off so the whole wine area fits
    const d = THREE.MathUtils.clamp(1 + span / 38 / THREE.MathUtils.clamp(camera.aspect * 1.6, 0.6, 1), 1.18, 3.2);
    await fly(ll2v(lon, lat, d), new THREE.Vector3());
  }
  if (state.country !== iso) return;
  const regs = (await getJSON('data/web/regions.json')).filter(r => r.c === iso && r.xy);
  setPins(regs.slice(0, 200).map(r => ({ id: r.id, label: `${r.tr || r.local}, ${r.lvl}` })));
  crumbs([[cname || iso, `#/c/${iso}`]]);
}

async function countryName(iso) { return (await getJSON('data/web/countries.json')).find(c => c.iso === iso)?.name || iso; }
async function showRegion(id) {
  endProfile();
  const regs = await getJSON('data/web/regions.json');
  const r = regs.find(x => x.id === id);
  if (!r) return showGlobe();
  const cn = await countryName(r.c);
  state.region = id; state.country = r.c;
  // wine-label entry effect while the camera flies in (needs the 3D view; off under reduced motion)
  let fx = null;
  if (renderer && r.xy) {
    const cl = await getJSON(`data/regions/${id}.json`).then(d => d.classification).catch(() => null);
    if (state.region !== id) return;
    fx = startEntry($('#stage'), { id, name: r.tr || r.local, country: cn, code: stampCode(r.lvl, r.eu), year: stampYear(cl), reduced: reducedMotion() });
  }
  const flyIn = (to) => {
    const ms = fx ? Math.round(fx.T * 0.45) : undefined;
    const p = fly(to, new THREE.Vector3(), ms);
    return fx ? Promise.race([p, fx.skipped.then(() => { cancelAnim(); camera.position.copy(to); controls.update(); requestRender(); })]) : p;
  };
  globe?.setHighlight(r.c);
  if (!r.tile || !renderer) {
    // no 3D tile yet: zoom the globe to the region point
    state.level = 'country';
    app.className = app.className.replace(/level-\w+/, 'level-country');
    $('#toolbar').hidden = true; $('#legend').hidden = true; clearLabels();
    globeLimits();
    // without WebGL a baked region still has its terrain, climate and soil statistics: read them from the tile's meta.json
    const meta = r.tile ? await getJSON((await tileBase(r.tile)) + 'meta.json').catch(() => null) : null;
    if (state.region !== id) return;
    setSheet(compareBtn(id) + await regionSheet(id, meta), r.tr || r.local, ['r', id, r.tr || r.local]);
    crumbs([[cn, `#/c/${r.c}`], [r.tr || r.local, `#/r/${id}`]]);
    // the screen-reader pins list follows the page (it kept the previous country's regions after a search)
    setPins([{ id, label: `${r.tr || r.local} (current region)` }, ...r.kids.map(k => ({ id: k, label: regs.find(x => x.id === k)?.local || k }))]);
    if (r.xy) { await flyIn(ll2v(r.xy[0], r.xy[1], 1.12)); fx?.lift(); }
    else { // no mapped point yet: frame the country instead of leaving the globe where it was
      const bb = globe?.countryBBox(r.c);
      if (bb) await fly(ll2v((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, THREE.MathUtils.clamp(1 + Math.max(bb[2] - bb[0], bb[3] - bb[1]) / 38, 1.18, 3.2)), new THREE.Vector3());
    }
    return;
  }
  // fly in on the globe first, then switch to the terrain scene
  state.level = 'country';
  const tileP = tiles.get(r.tile); // load while flying
  tileP.catch(() => {});
  if (r.xy) await flyIn(ll2v(r.xy[0], r.xy[1], 1.06));
  if (state.region !== id) return;
  if (!fx || !document.getElementById('entry')) statusEl.textContent = 'Loading terrain…';
  let tile;
  try { tile = await tileP; } catch (e) { fx?.remove(); console.error('Terrain failed', r.tile, e); showError('The 3D terrain did not load. Check your connection and try again.'); return; }
  statusEl.textContent = '';
  if (state.region !== id) { fx?.remove(); return; } // user navigated away meanwhile
  if (fx) await fx.ready(); // the terrain appears under the label as it lifts away
  state.tile = tile;
  const fade = !reducedMotion();
  if (fade) { canvas.classList.add('fade'); await new Promise(r => setTimeout(r, 200)); }
  await buildTerrainScene(tile, r, regs);
  fx?.lift();
  if (fade) requestAnimationFrame(() => canvas.classList.remove('fade'));
  state.level = 'region';
  app.className = app.className.replace(/level-\w+/, 'level-region');
  $('#toolbar').hidden = false;
  $('#btn-up').textContent = `‹ ${cn}`; $('#btn-up').setAttribute('aria-label', `Back to ${cn}`);
  $('#btn-up').onclick = () => { location.hash = `#/c/${r.c}`; };
  $('#exag').textContent = `Vertical ×${tile.meta.exaggeration}`;
  $('#exag').setAttribute('aria-label', `Vertical exaggeration ${tile.meta.exaggeration} times`);
  updateLegend();
  setSheet(compareBtn(id) + await regionSheet(id, tile.meta), r.tr || r.local, ['r', id, r.tr || r.local]);
  X.setProfileRes(tile.meta.grid.res_m, tile.meta.dem?.product);
  crumbs([[cn, `#/c/${r.c}`], [r.tr || r.local, `#/r/${id}`]]);
  setPins([{ id, label: `${r.tr || r.local} (current region)` }, ...r.kids.map(k => ({ id: k, label: regs.find(x => x.id === k)?.local || k }))]);
}

async function memberGeom(id) {
  const reg = await getJSON(`data/regions/${id}.json`);
  return reg.location?.boundary_file ? (await getJSON('data/' + reg.location.boundary_file)).features[0].geometry : null;
}

async function buildTerrainScene(tile, r, regs) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(sceneBg());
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
  controls.enableRotate = true; grab.stop();
  controls.minDistance = span * 0.03; controls.maxDistance = span * 2.2; controls.enablePan = true;
  controls.maxPolarAngle = Math.PI * 0.47; controls.screenSpacePanning = false;
  // calmer hand-feel on the terrain: slower orbit and pinch, zoom towards the finger or pointer
  controls.rotateSpeed = 0.42; controls.zoomSpeed = 0.6; controls.panSpeed = 0.7; controls.zoomToCursor = true;
  // fit the whole tile in view for the current aspect ratio (portrait phones have a narrow horizontal FOV)
  const vfov = THREE.MathUtils.degToRad(camera.fov), hfov = 2 * Math.atan(Math.tan(vfov / 2) * camera.aspect);
  const wE = tile.W * tile.meta.grid.res_m, hN = tile.H * tile.meta.grid.res_m;
  const dist = Math.max((hN * 0.75) / (2 * Math.tan(vfov / 2)), (wE * 1.02) / (2 * Math.tan(hfov / 2)));
  const elev = THREE.MathUtils.degToRad(52), az = THREE.MathUtils.degToRad(-14);
  camera.position.set(dist * Math.cos(elev) * Math.sin(az), zc + dist * Math.sin(elev), (south ? 1 : -1) * dist * Math.cos(elev) * Math.cos(az));
  controls.target.set(0, zc, 0); controls.maxDistance = Math.max(controls.maxDistance, dist * 1.6); controls.update();
  requestRender();
  // arrival: settle gently from a higher, wider view into the oblique one
  if (!reducedMotion()) {
    const end = camera.position.clone(), tgt = controls.target.clone();
    camera.position.sub(tgt).multiplyScalar(1.3).add(tgt); camera.position.y += dist * 0.25; controls.update();
    fly(end, tgt, 1500, true);
  }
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
// country names on the globe: Natural Earth label points; larger countries first, more appear as you zoom in,
// names on the far side or overlapping a larger one are hidden
let cLabels = [];
function buildCountryLabels() {
  const box = $('#clabels'); box.innerHTML = ''; box.hidden = false; // measured while shown
  cLabels = globe.countries.filter(f => f.properties.lbl).map(f => {
    const [lon, lat, rank] = f.properties.lbl, el = document.createElement('div');
    el.className = 'clbl'; el.textContent = f.properties.name; box.appendChild(el);
    return { el, rank, iso: f.properties.iso, pos: ll2v(lon, lat, 1.003), w: el.offsetWidth, h: el.offsetHeight };
  }).sort((a, b) => a.rank - b.rank || b.w - a.w);
  box.hidden = state.level === 'region';
}
function placeCountryLabels() {
  const box = $('#clabels');
  if (!cLabels.length) return;
  if (state.level === 'region') { box.hidden = true; return; }
  box.hidden = false;
  const W = canvas.clientWidth, H = canvas.clientHeight, v = new THREE.Vector3();
  const d = camera.position.length(), maxRank = d > 3.2 ? 3 : d > 2.4 ? 4 : d > 1.7 ? 6 : 10;
  const eye = camera.position.clone().normalize(), placed = [];
  for (const l of cLabels) {
    const sel = l.iso === state.country;
    let vis = (sel || l.rank <= maxRank) && l.pos.clone().normalize().dot(eye) > 0.35;
    let x = 0, y = 0;
    if (vis) {
      v.copy(l.pos).project(camera);
      x = (v.x + 1) / 2 * W; y = (1 - v.y) / 2 * H;
      const r = [x - l.w / 2 - 4, y - l.h / 2 - 2, x + l.w / 2 + 4, y + l.h / 2 + 2];
      vis = r[2] > 0 && r[0] < W && r[3] > 0 && r[1] < H && (sel || !placed.some(p => r[0] < p[2] && r[2] > p[0] && r[1] < p[3] && r[3] > p[1]));
      if (vis) placed.push(r);
    }
    l.el.style.display = vis ? '' : 'none';
    if (vis) { l.el.style.transform = `translate(${x - l.w / 2}px, ${y - l.h / 2}px)`; l.el.classList.toggle('on', sel); }
  }
  return placed;
}
// wine region names beside their markers: top-level official regions first, sub-appellations appear as you zoom
// in (same level of detail as the markers), following the official parent/child hierarchy; a name that would
// overlap a country name or a more senior region is left out until there is room
let rOrder = null, rPos = null;
const rEls = new Map();
function placeRegionLabels(placed) {
  const box = $('#rlabels');
  if (!box || !globe?.dotRegions) return;
  const d = camera.position.length();
  if (state.level === 'region' || d > 2.45) { box.hidden = true; return; }
  box.hidden = false;
  const regs = globe.dotRegions, depth = globe.dotDepth;
  if (!rPos) rPos = regs.map(r => ll2v(r.xy[0], r.xy[1], 1.003));
  if (!rOrder) rOrder = regs.map((r, i) => i).sort((a, b) => depth[a] - depth[b] || (regs[b].tile ? 1 : 0) - (regs[a].tile ? 1 : 0)
    || (regs[b].kids?.length || 0) - (regs[a].kids?.length || 0) || (regs[a].tr || regs[a].local).localeCompare(regs[b].tr || regs[b].local));
  const W = canvas.clientWidth, H = canvas.clientHeight, v = new THREE.Vector3(), eye = camera.position.clone().normalize();
  const max = W < 600 ? 14 : 28, shown = new Set();
  // the overview of the whole globe stays clean: top-level names only once you are over a country
  const minDepthOK = d > 1.9 ? 0 : 99;
  for (const i of rOrder) {
    if (shown.size >= max) break;
    const r = regs[i];
    if (globe.filterIds ? !globe.filterIds.has(r.id) : !globe.dotShown(i, d)) continue;
    if (globe.filterIds && d > 1.9 && depth[i] > .5 && !state.country) continue;
    if (depth[i] > minDepthOK) continue;
    if (state.country && r.c !== state.country && d < 2.2) continue;
    const p = rPos[i];
    if ((p.x * eye.x + p.y * eye.y + p.z * eye.z) / 1.003 < 0.4) continue;
    v.copy(p).project(camera);
    const x = (v.x + 1) / 2 * W, y = (1 - v.y) / 2 * H;
    let l = rEls.get(i);
    if (!l) {
      const el = document.createElement('div');
      el.className = 'rlbl' + (depth[i] > .5 ? ' sub' : ''); el.textContent = r.tr || r.local; box.appendChild(el);
      l = { el, w: el.offsetWidth, h: el.offsetHeight }; rEls.set(i, l);
    }
    // to the right of the marker, vertically centred on it
    const rect = [x + 7, y - l.h / 2 - 1, x + 9 + l.w, y + l.h / 2 + 1];
    if (rect[2] > W || rect[0] < 0 || rect[1] < 0 || rect[3] > H) continue;
    if (placed.some(q => rect[0] < q[2] && rect[2] > q[0] && rect[1] < q[3] && rect[3] > q[1])) continue;
    placed.push(rect); shown.add(i);
    l.el.style.transform = `translate(${x + 8}px, ${y - l.h / 2}px)`;
  }
  for (const [i, l] of rEls) l.el.style.display = shown.has(i) ? '' : 'none';
}

function setPins(list) {
  $('#pins').innerHTML = list.map(p => `<li><a href="${esc(p.href || '#/r/' + p.id)}" aria-label="Map pin: ${esc(p.label)}">${esc(p.label)}</a></li>`).join('');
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
  if (!globe) return;
  const hit = globe.pick(ndc, camera, 1);
  if (hit?.kind === 'region') location.hash = `#/r/${hit.id}`;
  else if (hit?.kind === 'country') location.hash = `#/c/${hit.id}`;
});

// keyboard on the map (audit item 11): arrows rotate, + and - zoom, Enter opens the marker or country at the centre
canvas.addEventListener('keydown', e => {
  if (!controls) return;
  const k = e.key, off = camera.position.clone().sub(controls.target);
  const sph = new THREE.Spherical().setFromVector3(off);
  const step = state.level === 'region' ? 0.12 : 0.08 * Math.max(0.15, off.length() - 0.95);
  if (k === 'ArrowLeft') sph.theta -= step * 2; else if (k === 'ArrowRight') sph.theta += step * 2;
  else if (k === 'ArrowUp') sph.phi = Math.max(0.15, sph.phi - step * 2); else if (k === 'ArrowDown') sph.phi = Math.min(Math.PI - 0.15, sph.phi + step * 2);
  else if (k === '+' || k === '=' || k === '-' || k === '_') {
    const f = k === '+' || k === '=' ? 0.85 : 1 / 0.85;
    sph.radius = THREE.MathUtils.clamp(sph.radius * f, controls.minDistance, controls.maxDistance);
  } else if (k === 'Enter' && globe && state.level !== 'region') {
    const hit = globe.pick(new THREE.Vector2(0, 0), camera, 1);
    if (hit?.kind === 'region') location.hash = `#/r/${hit.id}`;
    else if (hit?.kind === 'country') location.hash = `#/c/${hit.id}`;
    e.preventDefault(); return;
  } else return;
  e.preventDefault(); cancelAnim();
  camera.position.copy(controls.target).add(off.setFromSpherical(sph));
  controls.update(); tuneGlobeSpeed?.(); requestRender();
});

// ---------------------------------------------------------------- sheet, mode, crumbs, about
function setSheet(html, title, fav) {
  sheetBody.innerHTML = html;
  sheetBody.classList.remove('enter'); void sheetBody.offsetWidth; sheetBody.classList.add('enter'); // content eases in
  // star in the page title: [kind, id, name]
  if (fav) { const h = sheetBody.querySelector('h1'); if (h) { h.classList.add('with-star'); h.insertAdjacentHTML('beforeend', Fav.starButton(...fav)); } }
  sheetBody.scrollTop = 0;
  document.title = title && title !== 'Terroir Atlas' ? `${title} · Terroir Atlas` : 'Terroir Atlas';
}
sheetBody.addEventListener('click', e => {
  const st = e.target.closest('[data-fav]');
  if (st) {
    e.stopPropagation();
    const added = Fav.toggle(st.dataset.fav, st.dataset.favId, st.dataset.favName);
    sheetBody.querySelectorAll(`[data-fav="${st.dataset.fav}"][data-fav-id="${CSS.escape(st.dataset.favId)}"]`).forEach(Fav.paintStar);
    st.classList.remove('pop'); void st.offsetWidth; st.classList.add('pop');
    navigator.vibrate?.(added ? 12 : 6);
    statusEl.textContent = added ? 'Added to favourites' : 'Removed from favourites';
    setTimeout(() => { if (statusEl.textContent.endsWith('favourites')) statusEl.textContent = ''; }, 1800);
    if (location.hash === '#/fav' && !added) setSheet(Fav.favSheet(), 'Favourites');
    return;
  }
  const b = e.target.closest('[data-go]'); if (b) location.hash = b.dataset.go;
});
const syncFavBadge = () => { $('#fav-badge').hidden = !Fav.list().length; };
Fav.onChange(syncFavBadge); syncFavBadge();
$('#btn-fav').addEventListener('click', () => { location.hash = location.hash === '#/fav' ? '#/' : '#/fav'; });
const sheet = $('#sheet');
new ResizeObserver(() => frameVisible()).observe(sheet);
sheet.addEventListener('transitionend', frameVisible);
$('#sheet-handle').addEventListener('click', () => {
  // tap cycles peek -> half -> full -> half
  const wasCollapsed = sheet.classList.contains('collapsed');
  const exp = wasCollapsed ? false : sheet.classList.toggle('expanded'); sheet.classList.remove('collapsed');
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
// each history entry is stamped with how deep into this visit it is, so Back only goes back inside the app
function stampHistory() {
  const st = history.state;
  if (st && typeof st.taDepth === 'number') { navDepth = st.taDepth; return; }
  navDepth = navStamped ? navDepth + 1 : 0; navStamped = true;
  try { history.replaceState({ ...(st || {}), taDepth: navDepth }, ''); } catch {}
}
let navDepth = 0, navStamped = false;
$('#btn-back').addEventListener('click', () => {
  if (navDepth > 0) { history.back(); return; }
  if (state.level === 'region' || state.region) location.hash = state.country ? `#/c/${state.country}` : '#/';
  else location.hash = '#/';
});
$('#btn-about').addEventListener('click', () => { $('#about-body').innerHTML = aboutHTML(themePref()); $('#about').showModal(); });
// settings: appearance and help
document.addEventListener('click', e => {
  const t = e.target.closest('[data-theme-pref]');
  if (t) {
    setTheme(t.dataset.themePref);
    t.parentElement.querySelectorAll('[data-theme-pref]').forEach(b => b.setAttribute('aria-checked', String(b === t)));
    return;
  }
  const g = e.target.closest('[data-guide]');
  if (g) {
    if ($('#about').open) $('#about').close();
    if (g.dataset.guide === 'tour') { e.preventDefault(); startTour(); }
  }
});
onTheme(() => {
  if (globe) globe.scene.background = new THREE.Color(sceneBg());
  if (state.terrainScene) state.terrainScene.background = new THREE.Color(sceneBg());
  requestRender();
});

// ---------------------------------------------------------------- search UI
const q = $('#q'), results = $('#results');
let sel = -1, current = [];
q.addEventListener('focus', () => Search.load());
let qTimer = 0;
q.addEventListener('input', () => { clearTimeout(qTimer); qTimer = setTimeout(runSearch, 120); });
async function runSearch() {
  await Search.load();
  current = Search.query(q.value);
  sel = -1;
  results.innerHTML = current.map((r, i) => `<li role="option" id="opt-${i}" aria-selected="false" data-i="${i}">
      <span class="k">${r.k}${r.via ? ' · matched “' + esc(r.via) + '”' : ''}</span><span class="t">${esc(r.t)}</span><span class="s">${esc(r.s)}</span></li>`).join('')
    || (q.value.trim().length > 1 ? '<li role="option" aria-disabled="true"><span class="s">No match</span></li>' : '');
  results.hidden = !results.innerHTML; q.setAttribute('aria-expanded', String(!results.hidden));
}
function choose(i) {
  const r = current[i]; if (!r) return;
  clearTimeout(qTimer);
  results.hidden = true; q.setAttribute('aria-expanded', 'false'); q.blur();
  q.value = ''; current = []; results.innerHTML = ''; q.removeAttribute('aria-activedescendant');
  location.hash = r.k === 'country' ? `#/c/${r.id}` : r.k === 'region' ? `#/r/${r.id}` : `#/g/${r.id}`;
}
results.addEventListener('click', e => { const li = e.target.closest('[data-i]'); if (li) choose(+li.dataset.i); });
q.addEventListener('keydown', e => {
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    e.preventDefault(); sel = Math.max(0, Math.min(current.length - 1, sel + (e.key === 'ArrowDown' ? 1 : -1)));
    results.querySelectorAll('li').forEach((li, i) => li.setAttribute('aria-selected', String(i === sel)));
    q.setAttribute('aria-activedescendant', `opt-${sel}`);
  } else if (e.key === 'Enter') { if (qTimer) { clearTimeout(qTimer); runSearch().then(() => choose(sel >= 0 ? sel : 0)); } else choose(sel >= 0 ? sel : 0); }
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
  if (state.level !== 'region' || !controls) return;
  state.level = 'globe'; app.className = app.className.replace(/level-\w+/, 'level-globe');
  $('#toolbar').hidden = true; $('#legend').hidden = true; clearLabels(); globeLimits();
  controls.target.set(0, 0, 0); camera.position.copy(HOME);
  controls.update(); // re-aim the camera at the globe (damping is off under reduced motion, so the loop will not)
  requestRender();
}

// ---------------------------------------------------------------- router
let routeSeq = 0;
async function route() {
  const h = location.hash || '#/', seq = ++routeSeq;
  stampHistory(); clearStatus(); cancelEntry();
  if (h !== '#/' && h !== '#') { if (intro) camera.position.copy(HOME); intro = false; }
  const [, kind, id] = h.match(/^#\/(c|r|g)\/(.+)$/) || [];
  try {
    if (h === '#/help') {
      endProfile(); leaveTerrain();
      setSheet(guideHTML(), 'How to use'); crumbs([['Guide', h]]);
      sheet.classList.remove('expanded', 'collapsed'); // phones: pages open at half height (audit item 13)
      return;
    }
    if (h === '#/fav') {
      endProfile(); leaveTerrain();
      setSheet(Fav.favSheet(), 'Favourites'); crumbs([['Favourites', h]]);
      sheet.classList.remove('expanded', 'collapsed'); // phones: pages open at half height (audit item 13)
      return;
    }
    if (h === '#/f' || h === '#/x') {
      endProfile();
      leaveTerrain();
      if (h === '#/f') { crumbs([['Filter', h]]); await renderFilter(); }
      else { setSheet(await X.compareSheet(X.compareList()), 'Compare'); crumbs([['Compare', h]]); }
      sheet.classList.remove('expanded', 'collapsed'); // phones: pages open at half height (audit item 13)
      return;
    }
    if (kind === 'c') await showCountry(decodeURIComponent(id));
    else if (kind === 'r') await showRegion(decodeURIComponent(id));
    else if (kind === 'g') {
      leaveTerrain();
      const g = decodeURIComponent(id);
      const gh = await grapeSheet(g);
      if (seq !== routeSeq) return;
      // the display name, not the slug, in the tab title, favourites and crumb (audit item 8)
      const gname = (gh.match(/<h1[^>]*>([^<]*)<\/h1>/) || [, g])[1].replace(/&amp;/g, '&');
      setSheet(gh, gname, ['g', g, gname]);
      sheet.classList.remove('expanded', 'collapsed'); // phones: pages open at half height (audit item 13)
      crumbs([['Grapes', '#/f'], [gname, h]]);
    } else await showGlobe();
  } catch (e) {
    console.error('Route failed', h, e);
    if (seq === routeSeq) showError('Sorry, this page did not load. Check your connection and try again.');
  }
}
function clearStatus() { statusEl.classList.remove('err'); statusEl.textContent = ''; }
/** A plain message with a Retry button (details go to the console, not the screen). */
function showError(msg) {
  statusEl.classList.add('err');
  statusEl.innerHTML = `<span>${esc(msg)}</span> <button type="button" class="chip sm" id="btn-retry">Retry</button>`;
  statusEl.querySelector('#btn-retry').addEventListener('click', () => { clearStatus(); route(); });
}
window.addEventListener('hashchange', route);

// ---------------------------------------------------------------- boot
(async () => {
  try {
    await initGlobe();
  } catch (e) {
    console.warn('WebGL unavailable', e);
    renderer = null; globe = null; controls = null;
    app.classList.add('no-gl'); // 2D fallback: flat world map behind the sheet
    statusEl.textContent = 'This device cannot show the 3D globe. Country and region pages still work.';
    setTimeout(() => { if (!statusEl.classList.contains('err')) statusEl.textContent = ''; }, 6000);
  }
  requestAnimationFrame(loop);
  await route();
  maybeTour();
  window.__ta = { state, camera };
  if ('serviceWorker' in navigator && location.protocol !== 'file:') {
    // a new release takes over on its own: the new service worker activates at once (sw.js), and this page reloads
    // when it takes control, so nobody keeps running the previous version's code until a second refresh
    const hadController = !!navigator.serviceWorker.controller;
    let reloading = false;
    navigator.serviceWorker.addEventListener('controllerchange', () => {
      if (!hadController || reloading) return;
      reloading = true; location.reload();
    });
    navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).then(reg => {
      document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') reg.update().catch(() => {}); });
    }).catch(() => {});
  }
})();
