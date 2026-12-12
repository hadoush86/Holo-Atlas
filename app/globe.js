// Level 1-2: world globe (NASA Blue Marble true colour) with in-scope country outlines and region points.
import * as THREE from 'three';
import { getJSON } from './util.js';
import { sceneBg } from './theme.js';

const R = 1;
export function ll2v(lon, lat, r = R) {
  const la = lat * Math.PI / 180, lo = lon * Math.PI / 180;
  return new THREE.Vector3(r * Math.cos(la) * Math.cos(lo), r * Math.sin(la), -r * Math.cos(la) * Math.sin(lo));
}
export function v2ll(v) {
  const n = v.clone().normalize();
  return [Math.atan2(-n.z, n.x) * 180 / Math.PI, Math.asin(n.y) * 180 / Math.PI];
}

const STATUS_COL = { wine: 0xf2c862, wine_unverified: 0xd8b06a, historical_wine: 0x9aa7b4, viticulture_only: 0x7f8b97 };

/** countries.q.json (build_web.countries_q): rings as integer deltas in 1/q degree. Returns GeoJSON-shaped features
 *  with the same coordinates as countries.geojson (audit item 12: smaller first load, nothing lost). */
export function decodeCountries(d) {
  const q = d.q;
  return d.f.map(f => ({ properties: f.p, geometry: { type: 'MultiPolygon', coordinates: f.g.map(poly => poly.map(r => {
    const ring = []; let x = 0, y = 0;
    for (let i = 0; i < r.length; i += 2) { x += r[i]; y += r[i + 1]; ring.push([x / q, y / q]); }
    return ring;
  })) } }));
}

export class Globe {
  constructor(renderer, onChange) {
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(sceneBg());
    this.onChange = onChange;
    this.renderer = renderer;
    this.group = new THREE.Group();
    this.scene.add(this.group);
    this.scene.add(new THREE.HemisphereLight(0xffffff, 0x223344, 1.25));
    const sun = new THREE.DirectionalLight(0xffffff, 1.15); sun.position.set(3, 2, 4); this.scene.add(sun);
    this.sun = sun;
    this.countries = [];
    this.regions = [];
    this.dots = null;
    this.highlight = null;
  }

  async init() {
    const maxTex = this.renderer.capabilities.maxTextureSize;
    const w = maxTex >= 4096 && Math.min(screen.width, screen.height) * devicePixelRatio > 900 ? 4096 : 2048;
    const tex = await new THREE.TextureLoader().loadAsync(`data/web/globe/bmng-july-${w}.jpg`);
    tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = Math.min(8, this.renderer.capabilities.getMaxAnisotropy());
    const sphere = new THREE.Mesh(new THREE.SphereGeometry(R, 128, 64), new THREE.MeshStandardMaterial({ map: tex, roughness: 1, metalness: 0 }));
    this.group.add(sphere);
    this.sphere = sphere;
    // soft atmosphere rim
    const atm = new THREE.Mesh(new THREE.SphereGeometry(R * 1.025, 64, 32), new THREE.ShaderMaterial({
      transparent: true, side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 n; void main(){ n = normalize(normalMatrix*normal); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: 'varying vec3 n; void main(){ float i = pow(0.75 - dot(n, vec3(0,0,1.)), 3.); gl_FragColor = vec4(.45,.65,1.,1.)*i*.9; }' }));
    this.group.add(atm);
    // stars behind the globe (dark appearance only): fixed random field, tiny and dim so the globe stays the subject
    const N = 1600, sp = new Float32Array(N * 3), sz = new Float32Array(N);
    let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < N; i++) {
      const u = rnd() * 2 - 1, t = rnd() * Math.PI * 2, r = 40, q = Math.sqrt(1 - u * u);
      sp.set([r * q * Math.cos(t), r * u, r * q * Math.sin(t)], i * 3); sz[i] = 0.6 + rnd() ** 3 * 2.2;
    }
    const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(sp, 3)); sg.setAttribute('size', new THREE.BufferAttribute(sz, 1));
    this.stars = new THREE.Points(sg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false,
      uniforms: { pr: { value: this.renderer.getPixelRatio() } },
      vertexShader: 'attribute float size; uniform float pr; varying float b; void main(){ b = size/2.8; gl_PointSize = size*pr; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: 'varying float b; void main(){ float d = length(gl_PointCoord-.5)*2.; gl_FragColor = vec4(vec3(.85,.9,1.), (1.-d*d)*(.35+.5*b)); }' }));
    this.scene.add(this.stars);

    const [geo, regs] = await Promise.all([getJSON('data/web/countries.q.json'), getJSON('data/web/regions.json')]);
    this.countries = decodeCountries(geo);
    this.regions = regs;
    this.buildOutlines();
    this.buildDots();
  }

  buildOutlines() {
    const byCol = new Map();
    for (const f of this.countries) {
      const col = STATUS_COL[f.properties.status] ?? 0xffffff;
      const arr = byCol.get(col) || []; byCol.set(col, arr);
      const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
      for (const poly of polys) for (const ring of poly) {
        for (let i = 0; i < ring.length - 1; i++) {
          const a = ll2v(ring[i][0], ring[i][1], R * 1.0015), b = ll2v(ring[i + 1][0], ring[i + 1][1], R * 1.0015);
          arr.push(a.x, a.y, a.z, b.x, b.y, b.z);
        }
      }
    }
    for (const [col, arr] of byCol) {
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(arr, 3));
      this.group.add(new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: 0.75 })));
    }
  }

  /** Region markers as soft points of light (additive glow, like towns seen at night) instead of flat dots.
   *  Top-level regions show from afar; sub-regions fade in as you zoom (depth 1 below ~1.9 R, depth 2+ below ~1.45 R),
   *  so the world view is not a carpet of overlapping markers. 3D-ready regions are gold. */
  buildDots() {
    const pts = this.regions.filter(r => r.xy);
    const byId = new Map(this.regions.map(r => [r.id, r]));
    const depthOf = r => { let n = 0, p = r.parent; while (p && n < 4) { n++; p = byId.get(p)?.parent; } return n; };
    const pos = new Float32Array(pts.length * 3), col = new Float32Array(pts.length * 3), size = new Float32Array(pts.length);
    const depth = new Float32Array(pts.length), ring = new Float32Array(pts.length);
    const cTile = new THREE.Color(0xffd27a), cPdo = new THREE.Color(0xff5e8a), cOther = new THREE.Color(0xa9d0ff);
    pts.forEach((r, i) => {
      const v = ll2v(r.xy[0], r.xy[1], R * 1.003); pos.set([v.x, v.y, v.z], i * 3);
      const c = r.tile ? cTile : (r.eu === 'PDO' || r.c === 'NZ') ? cPdo : cOther; col.set([c.r, c.g, c.b], i * 3);
      size[i] = r.tile ? 13 : 10; depth[i] = depthOf(r); ring[i] = r.tile ? 1 : 0;
    });
    this.dotDepth = depth;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    g.setAttribute('size', new THREE.BufferAttribute(size, 1));
    g.setAttribute('depth', new THREE.BufferAttribute(depth, 1));
    g.setAttribute('ring', new THREE.BufferAttribute(ring, 1));
    this.dotUniforms = { pr: { value: this.renderer.getPixelRatio() }, dist: { value: 3 } };
    const mat = new THREE.ShaderMaterial({
      uniforms: this.dotUniforms,
      vertexColors: true, transparent: true, depthTest: true, depthWrite: false,
      vertexShader: `attribute float size; attribute float depth; attribute float ring; uniform float pr; uniform float dist;
        varying vec3 vC; varying float vA; varying float vRing;
        void main(){ vC = color; vRing = ring; vec4 mv = modelViewMatrix*vec4(position,1.);
          vec3 wp = (modelMatrix*vec4(position,1.)).xyz;
          float face = dot(normalize(wp), normalize(cameraPosition - wp));
          float lod = depth < .5 ? 1. : depth < 1.5 ? smoothstep(2.0, 1.75, dist) : smoothstep(1.5, 1.35, dist);
          vA = smoothstep(.02, .22, face) * lod;
          float zoom = clamp(.55/(dist-.92), .35, 1.25);
          gl_PointSize = size*pr*zoom*(depth > .5 ? .8 : 1.)*step(.001, vA); gl_Position = projectionMatrix*mv; }`,
      fragmentShader: `varying vec3 vC; varying float vA; varying float vRing;
        void main(){ vec2 p = gl_PointCoord-.5; float d = length(p)*2.; if (d > 1.) discard;
          // jewel marker: bright fill with a light centre, a thin dark edge for contrast on pale ground, a soft glow
          float fill = smoothstep(.40,.33,d), edge = smoothstep(.50,.42,d) - fill, glow = exp(-d*d*7.)*.32;
          float rng = 0.; // (3D-ready regions are told apart by colour; a ring added clutter)
          vec3 c = mix(vC, vec3(1.), smoothstep(.25,.0,d)*.45);
          vec3 col = c*fill + vec3(.06,.05,.08)*edge + vC*(1.-fill-edge)*(glow+rng);
          float a = clamp(fill + edge*.7 + (1.-fill-edge)*max(glow, rng), 0., 1.);
          gl_FragColor = vec4(col/max(a,.001), a*vA); }` });
    this.dots = new THREE.Points(g, mat);
    this.dots.renderOrder = 2;
    this.dotRegions = pts;
    this.baseCol = col.slice(); this.baseSize = size.slice();
    this.group.add(this.dots);
  }

  /** Called every frame before rendering: level of detail and marker size follow the camera altitude. */
  tick(camera) {
    if (this.stars) this.stars.visible = document.documentElement.dataset.theme !== 'light';
    if (this.dotUniforms) { this.dotUniforms.dist.value = camera.position.length(); this.dotUniforms.pr.value = this.renderer.getPixelRatio(); }
    // keep the sun over the viewer's shoulder so the side you look at is always lit
    this.sun.position.copy(camera.position).normalize().multiplyScalar(5).add(new THREE.Vector3(0, 1.2, 0));
  }

  /** Same level-of-detail rule as the shader: is marker i shown at this altitude? */
  dotShown(i, dist) { const d = this.dotDepth[i]; return d < .5 || (d < 1.5 ? dist < 1.9 : dist < 1.45); }

  /** Pick a region dot (screen distance) or a country (point-in-polygon on the hit lon/lat). */
  pick(ndc, camera, px) {
    const ray = new THREE.Raycaster(); ray.setFromCamera(ndc, camera);
    const hit = ray.intersectObject(this.sphere)[0];
    // dots: nearest projected within 22 px, on the visible hemisphere
    let best = null, bd = 22 * px;
    const v = new THREE.Vector3(), camDir = camera.position.clone().normalize();
    const pos = this.dots.geometry.attributes.position;
    const W = this.renderer.domElement.clientWidth, H = this.renderer.domElement.clientHeight;
    const sx = (ndc.x + 1) / 2 * W, sy = (1 - ndc.y) / 2 * H;
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i);
      if (v.clone().normalize().dot(camDir) < 0.15) continue;
      if (this.filterIds && !this.filterIds.has(this.dotRegions[i].id)) continue;
      if (!this.filterIds && !this.dotShown(i, camera.position.length())) continue;
      v.project(camera);
      const dx = (v.x + 1) / 2 * W - sx, dy = (1 - v.y) / 2 * H - sy, d = Math.hypot(dx, dy);
      if (d < bd) { bd = d; best = this.dotRegions[i]; }
    }
    if (best) return { kind: 'region', id: best.id };
    if (!hit) return null;
    const [lon, lat] = v2ll(hit.point);
    for (const f of this.countries) if (inGeom(lon, lat, f.geometry)) return { kind: 'country', id: f.properties.iso };
    return null;
  }

  /** Filter view: matching dots keep colour and grow slightly, the rest shrink to faint grey. null = no filter. */
  setFilter(ids) {
    if (!this.dots) return;
    const c = this.dots.geometry.attributes.color, s = this.dots.geometry.attributes.size;
    this.dotRegions.forEach((r, i) => {
      const on = !ids || ids.has(r.id);
      for (let k = 0; k < 3; k++) c.array[i * 3 + k] = on ? this.baseCol[i * 3 + k] : 0.32;
      s.array[i] = !ids ? this.baseSize[i] : on ? Math.max(9, this.baseSize[i]) : 3;
    });
    c.needsUpdate = s.needsUpdate = true;
    this.filterIds = ids;
    this.onChange?.();
  }

  countryBBox(iso) {
    const f = this.countries.find(x => x.properties.iso === iso);
    let pts = [];
    const wine = this.regions.filter(r => r.c === iso && r.xy).map(r => r.xy);
    if (wine.length >= 3) {
      // frame where the wine is (e.g. the Cape winelands rather than the middle of South Africa), padded
      // 5th-95th percentile, so a few outlying units do not pull the view away from where most of the wine is
      const lons = wine.map(p => p[0]).sort((a, b) => a - b), lats = wine.map(p => p[1]).sort((a, b) => a - b);
      const q = (a, f) => a[Math.min(a.length - 1, Math.max(0, Math.round((a.length - 1) * f)))];
      const b = [q(lons, .05), q(lats, .05), q(lons, .95), q(lats, .95)];
      const pad = Math.max(1.2, (b[2] - b[0]) * 0.12, (b[3] - b[1]) * 0.12);
      return [b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad];
    }
    if (f) {
      // use the largest polygon (ignores far-away overseas islands for framing)
      const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
      const big = polys.map(p => [p, ringArea(p[0])]).sort((a, b) => b[1] - a[1])[0][0];
      pts = big[0];
    } else {
      pts = this.regions.filter(r => r.c === iso && r.xy).map(r => r.xy);
    }
    if (!pts.length) return null;
    const lons = pts.map(p => p[0]), lats = pts.map(p => p[1]);
    return [Math.min(...lons), Math.min(...lats), Math.max(...lons), Math.max(...lats)];
  }

  setHighlight(iso) {
    if (this.highlight) { this.group.remove(this.highlight); this.highlight.geometry.dispose(); this.highlight = null; }
    const f = this.countries.find(x => x.properties.iso === iso);
    if (!f) return;
    const arr = [];
    const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
    for (const poly of polys) for (const ring of poly) for (let i = 0; i < ring.length - 1; i++) {
      const a = ll2v(ring[i][0], ring[i][1], R * 1.002), b = ll2v(ring[i + 1][0], ring[i + 1][1], R * 1.002);
      arr.push(a.x, a.y, a.z, b.x, b.y, b.z);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(arr, 3));
    this.highlight = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0xffffff }));
    this.group.add(this.highlight);
  }
}

function ringArea(r) { let a = 0; for (let i = 0; i < r.length - 1; i++) a += r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1]; return Math.abs(a / 2); }
function inRing(x, y, r) {
  let inside = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
    const [xi, yi] = r[i], [xj, yj] = r[j];
    if (((yi > y) !== (yj > y)) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
function inGeom(x, y, g) {
  const polys = g.type === 'Polygon' ? [g.coordinates] : g.coordinates;
  return polys.some(p => inRing(x, y, p[0]) && !p.slice(1).some(h => inRing(x, y, h)));
}
