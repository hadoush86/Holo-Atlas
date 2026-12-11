// Level 3: one region's real terrain (Copernicus DEM + Sentinel-2) with toggleable overlays.
import * as THREE from 'three';
import { getJSON, makeUTM } from './util.js';

async function loadImage(url) { const i = new Image(); i.decoding = 'async'; i.src = url; await i.decode(); return i; }
function pixels(img, w = img.naturalWidth, h = img.naturalHeight) {
  const c = Object.assign(document.createElement('canvas'), { width: w, height: h });
  const g = c.getContext('2d', { willReadFrequently: true });
  g.drawImage(img, 0, 0, w, h);
  return g.getImageData(0, 0, w, h);
}

export const SLOPE_STOPS = [[0, [40, 120, 70]], [5, [150, 200, 90]], [10, [240, 220, 90]], [20, [240, 150, 60]], [30, [200, 60, 60]], [45, [120, 30, 60]]];
export const ASPECT_COLS = { N: [70, 110, 220], NE: [80, 170, 210], E: [110, 200, 140], SE: [220, 210, 90], S: [240, 150, 60],
  SW: [230, 90, 70], W: [190, 80, 160], NW: [120, 90, 200] };
const ASPECTS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'];

/** A loaded tile: heights (Float32, metres), meta, textures. Kept in an LRU of at most 3 (GPU memory). */
export class TerrainTile {
  static async load(id) {
    const base = `data/web/tiles/${id}/`;
    const meta = await getJSON(base + 'meta.json');
    const [hImg, img, soil, vy] = await Promise.all([
      loadImage(base + meta.files.height), loadImage(base + meta.files.image),
      loadImage(base + meta.files.soil), meta.files.vineyards ? loadImage(base + meta.files.vineyards) : null]);
    const t = new TerrainTile();
    Object.assign(t, { id, meta, img, soilImg: soil, vyImg: vy });
    const W = meta.grid.width, H = meta.grid.height, hp = pixels(hImg).data;
    const h = new Float32Array(W * H);
    const step = meta.height_step_dm || 1;
    for (let i = 0, k = 0; i < W * H; i++, k += 4) h[i] = ((hp[k] << 8 | hp[k + 1]) * step + meta.base_dm) / 10;
    t.h = h; t.W = W; t.H = H;
    return t;
  }

  height(x, y) { // x,y in grid pixels (bilinear)
    const { W, H, h } = this;
    x = Math.max(0, Math.min(W - 1.001, x)); y = Math.max(0, Math.min(H - 1.001, y));
    const x0 = x | 0, y0 = y | 0, fx = x - x0, fy = y - y0, i = y0 * W + x0;
    return (h[i] * (1 - fx) + h[i + 1] * fx) * (1 - fy) + (h[i + W] * (1 - fx) + h[i + W + 1] * fx) * fy;
  }

  /** Normal map (per-pixel slope shading) + slope/aspect rasters, computed once from the full-resolution heights. */
  derive() {
    if (this.normalTex) return;
    const { W, H, h } = this, res = this.meta.grid.res_m, ex = this.meta.exaggeration;
    const nd = new Uint8Array(W * H * 4), slope = new Float32Array(W * H), aspect = new Uint8Array(W * H);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const i = y * W + x;
      const zl = h[y * W + Math.max(0, x - 1)], zr = h[y * W + Math.min(W - 1, x + 1)];
      const zu = h[Math.max(0, y - 1) * W + x], zd = h[Math.min(H - 1, y + 1) * W + x];
      const dzdx = (zr - zl) / (2 * res), dzdy = (zd - zu) / (2 * res); // y grows southward
      slope[i] = Math.atan(Math.hypot(dzdx, dzdy)) * 180 / Math.PI;
      // aspect: compass direction the slope faces (downhill), north-up grid
      const a = (Math.atan2(-dzdx, dzdy) * 180 / Math.PI + 360) % 360;
      aspect[i] = slope[i] < 2 ? 255 : Math.round(((a + 22.5) % 360) / 45) % 8;
      // tangent-space normal for a plane whose +y is north: n = (-dz/dx, +dz/dy_south... ) with exaggeration
      let nx = -dzdx * ex, ny = dzdy * ex, nz = 1; const l = Math.hypot(nx, ny, nz); nx /= l; ny /= l; nz /= l;
      const o = ((H - 1 - y) * W + x) * 4; // texture rows bottom-up (uv v=0 = south edge)
      nd[o] = (nx * 0.5 + 0.5) * 255; nd[o + 1] = (ny * 0.5 + 0.5) * 255; nd[o + 2] = (nz * 0.5 + 0.5) * 255; nd[o + 3] = 255;
    }
    this.normalTex = new THREE.DataTexture(nd, W, H); this.normalTex.needsUpdate = true;
    this.normalTex.wrapS = this.normalTex.wrapT = THREE.ClampToEdgeWrapping; this.normalTex.generateMipmaps = true;
    this.normalTex.minFilter = THREE.LinearMipmapLinearFilter; this.normalTex.magFilter = THREE.LinearFilter;
    this.slope = slope; this.aspect = aspect;
  }

  /** Rasterise the selected appellation (lon/lat GeoJSON) onto the texture grid: dimming and outline follow it. */
  setMember(geom) {
    const cw = this.img.naturalWidth, ch = this.img.naturalHeight;
    const c = Object.assign(document.createElement('canvas'), { width: cw, height: ch });
    const g = c.getContext('2d', { willReadFrequently: true });
    const utm = makeUTM(this.meta.crs), [x0, y0, x1, y1] = this.meta.bounds_utm;
    g.fillStyle = '#fff'; g.beginPath();
    const polys = geom.type === 'Polygon' ? [geom.coordinates] : geom.coordinates;
    for (const p of polys) for (const ring of p) ring.forEach((pt, i) => {
      const [E, N] = utm(pt[0], pt[1]); const px = (E - x0) / (x1 - x0) * cw, py = (y1 - N) / (y1 - y0) * ch;
      i ? g.lineTo(px, py) : g.moveTo(px, py);
    });
    g.fill('evenodd');
    this._mask = g.getImageData(0, 0, cw, ch).data;
  }

  /** Compose the colour texture for the current layers (imagery + overlays + outside-dimming + outline). */
  compose(layers) {
    const cw = this.img.naturalWidth, ch = this.img.naturalHeight;
    const c = this.canvas || (this.canvas = Object.assign(document.createElement('canvas'), { width: cw, height: ch }));
    const g = c.getContext('2d', { willReadFrequently: true });
    g.globalAlpha = 1; g.drawImage(this.img, 0, 0);
    if (layers.soil) { g.globalAlpha = 0.68; g.drawImage(this.soilImg, 0, 0, cw, ch); g.globalAlpha = 1; }
    const out = g.getImageData(0, 0, cw, ch), d = out.data;
    const mk = this._mask || new Uint8ClampedArray(cw * ch * 4).fill(255);
    const vy = this.vyImg ? (this._vy || (this._vy = pixels(this.vyImg, cw, ch).data)) : null;
    const sx = this.W / cw, sy = this.H / ch;
    const ramp = s => { let i = 0; while (i < SLOPE_STOPS.length - 1 && s > SLOPE_STOPS[i + 1][0]) i++;
      const [a, ca] = SLOPE_STOPS[i], [b, cb] = SLOPE_STOPS[Math.min(i + 1, SLOPE_STOPS.length - 1)]; const t = b > a ? Math.min(1, (s - a) / (b - a)) : 0;
      return ca.map((v, k) => v + (cb[k] - v) * t); };
    for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) {
      const k = (y * cw + x) * 4;
      const inside = mk[k] > 127;
      if ((layers.slope || layers.aspect) && this.slope) {
        const gi = Math.min(this.H - 1, (y * sy) | 0) * this.W + Math.min(this.W - 1, (x * sx) | 0);
        let col = null;
        if (layers.slope) col = ramp(this.slope[gi]);
        else { const a = this.aspect[gi]; col = a === 255 ? [200, 200, 200] : ASPECT_COLS[ASPECTS[a]]; }
        d[k] = d[k] * 0.35 + col[0] * 0.65; d[k + 1] = d[k + 1] * 0.35 + col[1] * 0.65; d[k + 2] = d[k + 2] * 0.35 + col[2] * 0.65;
      }
      if (layers.vineyards && vy && vy[k] > 127) { d[k] = d[k] * 0.5 + 197 * 0.5; d[k + 1] = d[k + 1] * 0.5 + 139 * 0.5; d[k + 2] = d[k + 2] * 0.5 + 224 * 0.5; }
      if (!inside) { d[k] *= 0.5; d[k + 1] *= 0.52; d[k + 2] *= 0.56; }
      else {
        const e = (xx, yy) => mk[(Math.min(ch - 1, Math.max(0, yy)) * cw + Math.min(cw - 1, Math.max(0, xx))) * 4] <= 127;
        if (e(x + 2, y) || e(x - 2, y) || e(x, y + 2) || e(x, y - 2)) { d[k] = 242; d[k + 1] = 200; d[k + 2] = 98; }
      }
    }
    g.putImageData(out, 0, 0);
    if (!this.colorTex) { this.colorTex = new THREE.CanvasTexture(c); this.colorTex.colorSpace = THREE.SRGBColorSpace; }
    this.colorTex.needsUpdate = true;
  }

  buildMesh(segments) {
    const { W, H, meta } = this, res = meta.grid.res_m, ex = meta.exaggeration;
    const sx = Math.min(segments, W - 1), sy = Math.round(sx * (H - 1) / (W - 1));
    const geo = new THREE.PlaneGeometry(W * res, H * res, sx, sy);
    const pos = geo.attributes.position;
    for (let j = 0; j <= sy; j++) for (let i = 0; i <= sx; i++)
      pos.setZ(j * (sx + 1) + i, this.height(i * (W - 1) / sx, j * (H - 1) / sy) * ex);
    // Flat geometric normals: all shading comes from the full-resolution normal map (no double-counted slope).
    const nrm = geo.attributes.normal; for (let i = 0; i < nrm.count; i++) nrm.setXYZ(i, 0, 0, 1);
    const mat = new THREE.MeshStandardMaterial({ map: this.colorTex, normalMap: this.normalTex, normalScale: new THREE.Vector2(1, 1),
      roughness: 1, metalness: 0 });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.rotation.x = -Math.PI / 2;
    this.mesh = mesh;
    return mesh;
  }

  /** UTM (tile CRS) -> scene coordinates (plane centred at origin, x east, z south, y up). */
  toScene(E, N, lift = 6) {
    const [x0, y0, x1, y1] = this.meta.bounds_utm, res = this.meta.grid.res_m;
    const gx = (E - x0) / res, gy = (y1 - N) / res;
    const X = E - (x0 + x1) / 2, Z = -(N - (y0 + y1) / 2);
    return new THREE.Vector3(X, (this.height(gx, gy) + lift) * this.meta.exaggeration, Z);
  }

  /** Draped outline for a GeoJSON geometry (lon/lat), e.g. child appellations. */
  outline(geom, color) {
    const utm = makeUTM(this.meta.crs), arr = [];
    const polys = geom.type === 'Polygon' ? [geom.coordinates] : geom.coordinates;
    for (const p of polys) for (const ring of p) {
      for (let i = 0; i < ring.length - 1; i++) {
        const a = this.toScene(...utm(...ring[i])), b = this.toScene(...utm(...ring[i + 1]));
        arr.push(a.x, a.y, a.z, b.x, b.y, b.z);
      }
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(arr, 3));
    return new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.95 }));
  }

  dispose() {
    this.mesh?.geometry.dispose(); this.mesh?.material.dispose();
    this.colorTex?.dispose(); this.normalTex?.dispose();
    this.mesh = this.colorTex = this.normalTex = null; this.canvas = null; this._vy = null;
  }
}

/** LRU keeping at most `max` tiles resident (CPU arrays + GPU textures). */
export class TileLRU {
  constructor(max = 3) { this.max = max; this.map = new Map(); }
  async get(id) {
    if (this.map.has(id)) { const t = this.map.get(id); this.map.delete(id); this.map.set(id, t); return t; }
    const t = await TerrainTile.load(id);
    this.map.set(id, t);
    while (this.map.size > this.max) { const [k, old] = this.map.entries().next().value; old.dispose(); this.map.delete(k); }
    return t;
  }
  dropGPU() { for (const t of this.map.values()) t.dispose(); }
}
