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

    const [geo, regs] = await Promise.all([getJSON('data/web/countries.geojson'), getJSON('data/web/regions.json')]);
    this.countries = geo.features;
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

  buildDots() {
    const pts = this.regions.filter(r => r.xy);
    const pos = new Float32Array(pts.length * 3), col = new Float32Array(pts.length * 3), size = new Float32Array(pts.length);
    const cTile = new THREE.Color(0xf2c862), cPdo = new THREE.Color(0xd06a8c), cOther = new THREE.Color(0x9fc7ff);
    pts.forEach((r, i) => {
      const v = ll2v(r.xy[0], r.xy[1], R * 1.003); pos.set([v.x, v.y, v.z], i * 3);
      const c = r.tile ? cTile : (r.eu === 'PDO' || r.c === 'NZ') ? cPdo : cOther; col.set([c.r, c.g, c.b], i * 3);
      // Vineyard-area sizing needs official areas (Phase 4); until then size only distinguishes baked tiles.
      size[i] = r.tile ? 14 : 6;
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    g.setAttribute('size', new THREE.BufferAttribute(size, 1));
    const mat = new THREE.ShaderMaterial({
      uniforms: { pr: { value: this.renderer.getPixelRatio() } },
      vertexColors: true, transparent: true, depthTest: true,
      vertexShader: `attribute float size; varying vec3 vC; varying float vFace; uniform float pr;
        void main(){ vC = color; vec4 mv = modelViewMatrix*vec4(position,1.); vec3 nrm = normalize(position);
          vFace = dot(normalize((modelMatrix*vec4(nrm,0.)).xyz), normalize(cameraPosition - (modelMatrix*vec4(position,1.)).xyz));
          gl_PointSize = size*pr; gl_Position = projectionMatrix*mv; }`,
      fragmentShader: `varying vec3 vC; varying float vFace; void main(){ if (vFace < 0.05) discard; vec2 p = gl_PointCoord-.5; float d = length(p);
          if (d > .5) discard; float ring = smoothstep(.5,.38,d); float core = smoothstep(.34,.26,d);
          gl_FragColor = vec4(mix(vec3(.04), vC, core), ring); }` });
    this.dots = new THREE.Points(g, mat);
    this.dotRegions = pts;
    this.baseCol = col.slice(); this.baseSize = size.slice();
    this.group.add(this.dots);
  }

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
